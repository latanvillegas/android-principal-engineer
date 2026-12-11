import hashlib
import runpy
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
verify = runpy.run_path(str(ROOT / ".github/security/check_report.py"))["verify"]


class SastExceptionTests(unittest.TestCase):
    def test_only_original_finding_and_source_are_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "sample.py"
            source.write_text("import subprocess\n")
            finding = {"filename": str(source), "test_id": "B404", "line_number": 1, "col_offset": 0}
            report = {"errors": [], "results": [finding]}
            manifest = {str(source): {
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "findings": [{"rule": "B404", "scanner": "bandit", "line": 1, "column": 0,
                              "reason": "Reviewed standard library import."}],
            }}
            verify("bandit", report, 1, manifest)
            for changed, code in [
                (dict(report, errors=["partial scan"]), 1),
                (report, 2),
                (dict(report, results=[finding, finding]), 1),
                (dict(report, results=[dict(finding, test_id="B603")]), 1),
            ]:
                with self.assertRaises(ValueError):
                    verify("bandit", changed, code, manifest)
            source.write_text("import subprocess\n# edited\n")
            with self.assertRaises(ValueError):
                verify("bandit", report, 1, manifest)
