"""Offline tests for the optional code intelligence layer."""
import errno
import json
import os
import shutil
import stat
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

from engines import bounded_capture
from engines import code_intelligence as ci

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix" and os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"),
                     "Secure POSIX source reads required")
class CodeIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def put(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def scan(self, paths, **kwargs):
        return ci.scan(self.root, paths, **kwargs)

    def test_ast_incremental_same_size_mtime_and_delete(self):
        a = self.put("a.py", "def one():\n    pass\n")
        self.put("b.py", "from a import one\none()\n")
        paths = ["a.py", "b.py"]
        first = self.scan(paths)
        self.assertEqual(first["parsed"], 2)
        self.assertTrue(any(e["target"] == "a.py" for e in first["edges"]))
        second = self.scan(paths, previous=first["state"])
        self.assertEqual(second["reused"], 2)
        before = a.stat()
        a.write_text("def two():\n    pass\n")
        os.utime(a, ns=(before.st_atime_ns, before.st_mtime_ns))
        third = self.scan(paths, previous=second["state"])
        self.assertEqual((third["parsed"], third["reused"]), (1, 1))
        self.assertFalse(third["edges"])
        self.assertEqual(third["edges"], self.scan(paths)["edges"])
        a.unlink()
        fourth = self.scan(paths, previous=third["state"])
        self.assertNotIn("a.py", fourth["state"]["files"])
        self.assertEqual(fourth["status"], "PARTIAL")

    def test_android_resource_links_and_qualifiers(self):
        self.put("app/src/main/java/Main.kt", 'class Main { fun show() { setContentView(R.layout.home) } }\n// R.layout.fake\nval text = "R.layout.fake"')
        self.put("app/src/main/res/layout/home.xml", '<TextView xmlns:android="http://schemas.android.com/apk/res/android" android:text="@string/title"/>')
        self.put("app/src/main/res/values/strings.xml", '<resources><string name="title">Home</string></resources>')
        self.put("app/src/main/res/values-es/strings.xml", '<resources><string name="title">Inicio</string></resources>')
        result = self.scan(["app/src/main/java/Main.kt", "app/src/main/res/layout/home.xml",
                            "app/src/main/res/values/strings.xml", "app/src/main/res/values-es/strings.xml"])
        self.assertEqual(result["status"], "SCOPED")
        edges = result["edges"]
        self.assertTrue(any(x["symbol"] == "R.layout.home" for x in edges))
        self.assertEqual(sum(x["symbol"] == "R.string.title" for x in edges), 2)
        self.assertFalse(any(x["symbol"] == "R.layout.fake" for x in edges))
        self.assertTrue(all(x["confidence"] == "heuristic" for x in edges))
        impact = ci.impact(result, "app/src/main/res/values/strings.xml", depth=2)
        self.assertIn("app/src/main/java/Main.kt", impact["paths"])

    def test_ambiguous_names_do_not_create_edges(self):
        self.put("a.py", "def work(): pass")
        self.put("b.py", "def work(): pass")
        self.put("c.py", "work()")
        result = self.scan(["a.py", "b.py", "c.py"])
        self.assertFalse(result["edges"])
        self.assertTrue(any(x["symbol"] == "work" for x in result["unresolved"]))

    def test_security_and_partial_budget(self):
        self.put("ok.py", "def good(): pass")
        self.put("secrets/private.py", "def leaked(): pass")
        self.put("bad.xml", '<!DOCTYPE x [<!ENTITY x SYSTEM "file:///etc/passwd">]><x>&x;</x>')
        (self.root / "link.py").symlink_to(self.root / "ok.py")
        report = self.scan(["ok.py", "secrets/private.py", "../escape.py", "bad.xml", "link.py"])
        self.assertEqual(report["status"], "PARTIAL")
        self.assertEqual(set(report["state"]["files"]), {"ok.py"})
        result = self.scan(["ok.py"], limits=ci.Limits(file_bytes=5))
        self.assertEqual(result["status"], "PARTIAL")
        self.assertFalse(result["state"]["files"])

    def test_cache_scope_and_schema(self):
        self.put("a.py", "def one(): pass")
        first = self.scan(["a.py"])
        with tempfile.TemporaryDirectory() as other:
            Path(other, "a.py").write_text("def one(): pass")
            result = ci.scan(other, ["a.py"], previous=first["state"])
            self.assertEqual(result["reused"], 0)
        first["state"]["schema"] = -1
        self.assertEqual(self.scan(["a.py"], previous=first["state"])["reused"], 0)

    def test_line_dedup_requires_matching_fingerprint(self):
        self.assertEqual(ci.unseen_ranges([(1, 10)], [(3, 5), (7, 12)], "a"*64, "a"*64), [(1, 2), (6, 6)])
        self.assertEqual(ci.unseen_ranges([(1, 10)], [(3, 5)], "a"*64, "b"*64), [(1, 10)])

    @unittest.skipUnless(shutil.which("git"), "Existing Git required")
    def test_git_worktree_and_head_scope(self):
        self.put("a.py", "def one(): pass")
        git_path = shutil.which("git")
        self.assertIsNotNone(git_path)
        executable = str(Path(git_path).absolute())

        def git(*args):
            return bounded_capture.capture_bytes(
                [executable, "-C", str(self.root), *args],
                max_bytes=128 * 1024, timeout=15,
            ).decode("utf-8").strip()
        git("init")
        git("add", "a.py")
        git("-c", "user.name=ACI fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "test fixture")
        first = self.scan(["a.py"])
        self.assertEqual(first["state"]["scope"]["head"], git("rev-parse", "HEAD"))
        self.assertEqual(self.scan(["a.py"], previous=first["state"])["reused"], 1)
        with tempfile.TemporaryDirectory() as dest:
            other = Path(dest, "worktree")
            git("worktree", "add", "--detach", str(other), "HEAD")
            second = ci.scan(other, ["a.py"], previous=first["state"])
            self.assertEqual(second["reused"], 0)
            git("worktree", "remove", str(other))

    def test_route_and_research_only_registry(self):
        manifest = json.loads((ROOT / "references/multi-skill-manifest.json").read_text())
        self.assertEqual(len(manifest["skills"]), 13)
        self.assertEqual(len({r for e in manifest["skills"] for r in e["roles"]}), 25)
        for row in manifest["skills"]:
            if "references/code-intelligence.md" in row["references"]:
                self.assertIn("scripts/code_intelligence.py", row["tools"])
                self.assertIn("references/adaptive-code-intelligence.md", row["references"])
        sources = json.loads((ROOT / "references/external-capabilities.json").read_text())["sources"]
        for row in sources:
            if row["id"] in {"spannercg", "codegraph"}:
                self.assertEqual(row["kind"], "research")
                self.assertIn("Never install or execute", row["usage"])

    def create_posix_fixture(self, api, tool, *paths):
        """Use real fixtures; only Android capability restrictions may skip."""
        native = getattr(os, api, None)
        if callable(native):
            try:
                native(*paths)
            except OSError as exc:
                restricted = {errno.EACCES, errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP}
                if sys.platform == "android" and exc.errno in restricted:
                    self.skipTest(f"Android cannot create {api} fixture (errno={exc.errno})")
                raise
            return
        executable = shutil.which(tool)
        if executable is None and sys.platform == "android":
            self.skipTest(f"Android has neither {api} nor the {tool} tool")
        self.assertIsNotNone(executable, f"No {api} fixture creator available")
        try:
            bounded_capture.capture_bytes(
                [str(Path(executable).absolute()), *map(str, paths)],
                max_bytes=8192, timeout=5,
            )
        except ValueError as exc:
            # On Android the native binding may be absent and the system tool
            # may also deny creation. Never skip a timeout or capture error.
            if sys.platform == "android" and str(exc) == "External CLI failed; no automatic retry":
                self.skipTest(f"Android {tool} fixture creation unavailable (nonzero exit)")
            raise

    def test_symlink_directory_and_nonregular_source(self):
        self.put("data/a.py", "def one(): pass")
        (self.root / "alias").symlink_to(self.root / "data", target_is_directory=True)
        (self.root / "directory.py").mkdir()
        result = self.scan(["alias/a.py", "directory.py"])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertFalse(result["state"]["files"])

    def test_real_hardlink_rejected(self):
        source = self.put("data/a.py", "def one(): pass")
        linked = self.root / "hardlink.py"
        self.create_posix_fixture("link", "ln", source, linked)
        self.assertEqual(linked.stat().st_nlink, 2)
        self.assertEqual(source.stat().st_ino, linked.stat().st_ino)
        result = self.scan(["data/a.py", "hardlink.py"])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertFalse(result["state"]["files"])

    def test_real_fifo_rejected(self):
        fifo = self.root / "pipe.py"
        self.create_posix_fixture("mkfifo", "mkfifo", fifo)
        self.assertTrue(fifo.is_fifo())
        result = self.scan(["pipe.py"])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertFalse(result["state"]["files"])

    def test_hardlink_metadata_guard(self):
        # This is a simulated fstat result, not a real hardlink. It exercises
        # the production guard even on Android hosts that prohibit fixture creation.
        self.put("regular.py", "def one(): pass")
        metadata = SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_nlink=2, st_size=15)
        with mock.patch.object(ci.os, "fstat", return_value=metadata):
            with self.assertRaisesRegex(ValueError, "Not a bounded regular source file"):
                ci._read(self.root, "regular.py", 1024)

    def test_catalog_and_total_record_budget(self):
        self.put("gradle/libs.versions.toml", '[libraries]\nandroid-core = { module="example:core", version="1" }')
        self.put("app/build.gradle.kts", "dependencies { implementation(libs.android.core) }")
        report = self.scan(["gradle/libs.versions.toml", "app/build.gradle.kts"])
        self.assertTrue(any(x["symbol"] == "libs.android.core" for x in report["edges"]))
        result = self.scan(["gradle/libs.versions.toml", "app/build.gradle.kts"],
                           limits=ci.Limits(total_records=1))
        self.assertEqual(result["status"], "PARTIAL")
        self.assertLessEqual(sum(len(x["rows"]) for x in result["state"]["files"].values()), 1)

    def test_revalidate_rejects_changed_file(self):
        self.put("a.py", "def one(): pass")
        report = self.scan(["a.py"])
        self.put("a.py", "def two(): pass")
        self.assertEqual(ci.verify(self.root, report["state"], ["a.py"])["status"], "STALE")

    def test_revalidate_current_and_unknown(self):
        self.put("a.py", "def one(): pass")
        report = self.scan(["a.py"])
        self.assertEqual(ci.verify(self.root, report["state"], ["a.py"])["status"], "CURRENT_AT_CHECK")
        self.assertEqual(ci.verify(self.root, report["state"], ["missing.py"])["status"], "UNKNOWN")

    def capture_cli(self, argv):
        return bounded_capture.capture_bytes(
            [str(Path(sys.executable).absolute()), str(ROOT / "scripts/code_intelligence.py"), str(self.root), *argv],
            max_bytes=128 * 1024, timeout=15,
        )

    def test_cli_dedup_is_content_aware(self):
        self.put("a.py", "def one(): pass")
        report = self.scan(["a.py"])
        digest = report["state"]["files"]["a.py"]["sha256"]
        args = ["--path", "a.py", "--span-path", "a.py", "--span", "1:10", "--served", "3:5",
                "--served-sha256", digest]
        self.assertEqual(json.loads(self.capture_cli(args))["unseen_ranges"], [[1, 2], [6, 10]])

    def test_cli_fresh_state_only_and_query(self):
        self.put("a.py", "def one(): pass")
        with tempfile.TemporaryDirectory() as cache:
            state = Path(cache, "state.json")
            args = ["--path", "a.py", "--query", "one"]
            result = json.loads(self.capture_cli(args + ["--save-state", str(state)]))
            self.assertEqual(result["matches"][0]["symbol"], "one")
            self.assertTrue(state.is_file())
            saved = state.read_bytes()
            result = json.loads(self.capture_cli(args + ["--previous", str(state)]))
            self.assertEqual(result["reused"], 1)
            with self.assertRaisesRegex(ValueError, "^External CLI failed; no automatic retry$"):
                self.capture_cli(args + ["--save-state", str(state)])
            self.assertEqual(state.read_bytes(), saved)
            blocked = self.root / "state.json"
            with self.assertRaisesRegex(ValueError, "^External CLI failed; no automatic retry$"):
                self.capture_cli(args + ["--save-state", str(blocked)])
            self.assertFalse(blocked.exists())


if __name__ == "__main__":
    unittest.main()
