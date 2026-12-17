import sys
import hashlib
import io
import zipfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import reuse_preview


class PreviewReuseTests(unittest.TestCase):
    def test_exact_run_and_active_duplicate(self):
        commit = 'a' * 40
        run = dict(head_sha=commit, head_branch='dev', head_repository={'full_name': 'org/app'},
                   path=reuse_preview.WORKFLOW, event='workflow_dispatch', status='in_progress',
                   display_title=f'Branch test release APK · dev · {commit}', id=2)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'app-release.apk'
            for change, expected in [({}, 'WAIT'), ({'head_branch': 'feature'}, 'BUILD_CANDIDATE'),
                                     ({'display_title': 'debug'}, 'BUILD_CANDIDATE'),
                                     ({'head_repository': {'full_name': 'fork/app'}}, 'BUILD_CANDIDATE')]:
                data = {'total_count': 1, 'workflow_runs': [dict(run, **change)]}
                with patch.object(reuse_preview.engine, 'gh_api', return_value=data):
                    result = reuse_preview.reuse('org/app', commit, 'org.app.preview', folder, output)
                self.assertEqual(result['decision'], expected)
                self.assertFalse(output.exists())

    def test_signing_evidence_is_independent_and_unambiguous(self):
        marker = "APE_EPHEMERAL_PREVIEW_VERIFIED " + "a"*64 + " " + "b"*64 + "\n"
        def get_log(text):
            def api(route, **kwargs):
                self.assertEqual(route, "repos/org/app/actions/jobs/17/logs")
                return kwargs["output"].write(text.encode())
            return api
        for text in ("2026-12-17T12:00:00.123Z "+marker, marker):
            with patch.object(reuse_preview.engine, "gh_api", side_effect=get_log(text)):
                self.assertEqual(reuse_preview.signing_evidence("org/app", {"id":17}), ("a"*64, "b"*64))
        for text in ("no evidence", marker*2):
            with patch.object(reuse_preview.engine, "gh_api", side_effect=get_log(text)), self.assertRaises(ValueError):
                reuse_preview.signing_evidence("org/app", {"id":17})

    def test_reuse_verified_artifact_and_reject_mismatched_independent_digest(self):
        commit = "a"*40
        cert = "b"*64
        content = b"fixture APK bytes (not an Android build)"
        apk_hash = hashlib.sha256(content).hexdigest()
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            archive.writestr("app-release.apk", content)
        raw = stream.getvalue()
        run = {"id": 2, "status": "completed", "conclusion": "success", "run_attempt": 1}
        jobs = {"total_count": 2, "jobs": [{"id": 17, "name": "sign-preview", "conclusion": "success"}, {"id": 18, "name": "cleanup-preview", "conclusion": "success"}]}
        artifacts = {"total_count": 1, "artifacts": [{"id": 19, "name": "app-branch-test-apk", "expired": False, "size_in_bytes": len(raw), "digest": "sha256:"+hashlib.sha256(raw).hexdigest()}]}
        def api(route, **kwargs):
            if route.endswith("/jobs?per_page=100"):
                return jobs
            if route.endswith("/artifacts?per_page=100"):
                return artifacts
            if route.endswith("/zip"):
                return kwargs["output"].write(raw)
            self.fail(route)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"app-release.apk"
            with patch.object(reuse_preview, "lookup", return_value=iter([run])), patch.object(reuse_preview.engine, "gh_api", side_effect=api), patch.object(reuse_preview, "signing_evidence", return_value=(cert, apk_hash)), patch.object(reuse_preview.engine, "verify_existing", return_value={"sha256": apk_hash}) as verify:
                self.assertEqual(reuse_preview.reuse("org/app", commit, "org.app.preview", folder, output)["decision"], "REUSED")
                self.assertEqual(output.read_bytes(), content)
                self.assertEqual(verify.call_args.args[3], cert)
            output.unlink()
            with patch.object(reuse_preview, "lookup", return_value=iter([run])), patch.object(reuse_preview.engine, "gh_api", side_effect=api), patch.object(reuse_preview, "signing_evidence", return_value=(cert, "c"*64)), patch.object(reuse_preview.engine, "verify_existing", return_value={"sha256": apk_hash}), self.assertRaises(ValueError):
                reuse_preview.reuse("org/app", commit, "org.app.preview", folder, output)
            self.assertFalse(output.exists())
