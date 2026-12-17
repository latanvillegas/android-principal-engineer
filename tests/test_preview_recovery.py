import copy
import sys
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import preview_recovery as recovery


class PreviewRecoveryTests(unittest.TestCase):
    sha = "a" * 40
    repo = {"full_name": recovery.REPO, "id": 123}

    def fixture(self):
        return {
            "run": {"id": 42, "head_sha": self.sha, "head_branch": "dev", "path": recovery.WORKFLOW,
                    "event": "workflow_dispatch", "status": "completed", "conclusion": "failure",
                    "repository": self.repo.copy(), "head_repository": self.repo.copy()},
            "jobs": {"total_count": 3, "jobs": [{"name": "build", "conclusion": "success"},
                    {"name": "sign-preview", "conclusion": "failure"},
                    {"name": "cleanup-preview", "conclusion": "skipped"}]},
            "artifacts": {"total_count": 1, "artifacts": [{"id": 77, "name": "preview-signing-input",
                          "expired": False, "size_in_bytes": 120, "digest": "sha256:" + "b"*64,
                          "workflow_run": {"id": 42, "head_sha": self.sha, "head_branch": "dev",
                                           "repository_id": 123, "head_repository_id": 123}}]}
        }

    def validate_fixture(self, data, sha=None, run_id="42"):
        def get(path):
            self.assertTrue(path.startswith(f"repos/{recovery.REPO}/actions/runs/42"))
            if "/jobs?" in path:
                return data["jobs"]
            if "/artifacts?" in path:
                return data["artifacts"]
            return data["run"]
        return recovery.validate(run_id, self.sha if sha is None else sha, get)

    def test_exact_retained_input(self):
        self.assertEqual(self.validate_fixture(self.fixture()), (77, "sha256:" + "b"*64))

    def test_reject_unsafe_sources(self):
        for key, value in [("head_sha", "c"*40), ("head_branch", "main"),
                           ("path", ".github/workflows/android-release.yml"), ("status", "in_progress"),
                           ("conclusion", "success"), ("head_repository", {"full_name": "other/repo", "id": 9})]:
            with self.subTest(key=key):
                data = self.fixture()
                data["run"][key] = value
                with self.assertRaises(ValueError):
                    self.validate_fixture(data)

    def test_reject_failed_build_and_untrusted_artifacts(self):
        data = self.fixture()
        data["jobs"]["jobs"][0]["conclusion"] = "failure"
        with self.assertRaises(ValueError):
            self.validate_fixture(data)
        for key, value in [("expired", True), ("name", "app-branch-test-apk"), ("digest", ""),
                           ("workflow_run", {"id": 43}), ("size_in_bytes", 0)]:
            with self.subTest(key=key):
                data = self.fixture()
                data["artifacts"]["artifacts"][0][key] = value
                with self.assertRaises(ValueError):
                    self.validate_fixture(data)
        data = self.fixture()
        data["artifacts"]["artifacts"].append(copy.deepcopy(data["artifacts"]["artifacts"][0]))
        data["artifacts"]["total_count"] = 2
        with self.assertRaises(ValueError):
            self.validate_fixture(data)

    def test_reject_invalid_inputs_without_api_calls(self):
        for run, sha in [("", self.sha), ("42;bad", self.sha), ("42", "")]:
            with self.assertRaises(ValueError):
                recovery.validate(run, sha, lambda path: self.fail("API call before validation"))

    def test_checkout_precedes_artifact_download_and_download_outside_checkout(self):
        for rel in (recovery.WORKFLOW, "templates/native-kotlin/.github/workflows/android-branch-test.yml"):
            with self.subTest(workflow=rel):
                workflow = yaml.safe_load((ROOT / rel).read_text())
                steps = workflow["jobs"]["sign-preview"]["steps"]
                checkout = next(i for i, step in enumerate(steps) if step.get("uses", "").startswith("actions/checkout@"))
                downloads = [(i, step) for i, step in enumerate(steps) if step.get("uses", "").startswith("actions/download-artifact@")]
                self.assertTrue(downloads)
                for i, step in downloads:
                    self.assertLess(checkout, i)
                    self.assertEqual(step["with"]["path"], "${{ runner.temp }}/ape-preview-input")
                signer = next(step for step in steps if "preview_apk.py" in step.get("run", ""))
                self.assertIn('$RUNNER_TEMP/ape-preview-input/app-release.apk', signer["run"])

    def test_recovery_excludes_compilation_and_current_run_cleanup(self):
        workflow = yaml.safe_load((ROOT / recovery.WORKFLOW).read_text())
        fields = workflow[True]["workflow_dispatch"]["inputs"]
        self.assertEqual(set(fields), {"recovery_run_id", "recovery_source_sha"})
        for name in ("build", "cleanup-preview"):
            condition = workflow["jobs"][name]["if"]
            self.assertIn("inputs.recovery_run_id == ''", condition)
            self.assertIn("inputs.recovery_source_sha == ''", condition)
        sign = workflow["jobs"]["sign-preview"]
        self.assertEqual(sign["permissions"], {"contents": "read", "actions": "read"})
        self.assertIn("needs.build.result == 'skipped'", sign["if"])
        steps = sign["steps"]
        check = next(i for i,s in enumerate(steps) if s.get("id") == "recover")
        cross = next(i for i,s in enumerate(steps) if "run-id" in s.get("with", {}))
        self.assertLess(check,cross)
        self.assertEqual(steps[cross]["with"]["artifact-ids"], "${{ steps.recover.outputs.artifact_id }}")
        self.assertEqual(steps[cross]["with"]["digest-mismatch"], "error")
        self.assertFalse(any("gradle" in s.get("run", "") for s in steps))
        self.assertNotIn("secrets.", str(sign))


if __name__ == "__main__":
    unittest.main()
