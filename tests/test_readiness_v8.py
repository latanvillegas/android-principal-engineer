import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import patch
from email.message import Message

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts")]
import verify_live_resources as live
import benchmark_v8 as bench
import release_readiness as ready

class DiagnosticsTests(unittest.TestCase):
    def test_rate_limit_only_safe_headers(self):
        headers=Message()
        headers["Retry-After"]="60"
        headers["X-RateLimit-Remaining"]="0"
        headers["Authorization"]="secret"
        result=live.failure(HTTPError("https://example.org",403,"blocked",headers,io.BytesIO(b"secret")))
        self.assertEqual(result["category"],"RATE_LIMIT")
        self.assertEqual(result["retry-after"],60)
        self.assertNotIn("secret",str(result))
        self.assertEqual(result["action"],"STOP_NO_RETRY")
    def test_blocked_provider_stops(self):
        with patch.object(live.u,"fetch_json",side_effect=HTTPError("https://example.org",429,"limited",None,None)) as request:
            row=live.verify("gitea")
        self.assertEqual(request.call_count,1)
        self.assertEqual(row["status"],"UNVERIFIED")
        self.assertEqual(row["failure"]["category"],"RATE_LIMIT")

class ReadinessTests(unittest.TestCase):
    def test_no_evidence_never_ready(self):
        result=ready.assess("a"*40,{"candidate_commit":"a"*40},ROOT)
        self.assertEqual(result["status"],"BLOCKED")
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(len(result["blockers"]),15)
    def test_wrong_commit_rejected(self):
        with self.assertRaises(ValueError):
            ready.assess("a"*40,{"candidate_commit":"b"*40},ROOT)
    def test_reused_grade_rejected(self):
        suite=bench.load(bench.SUITE)
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            def file(name):
                (base/name).write_text(name)
                return {"path":name,"sha256":hashlib.sha256(name.encode()).hexdigest()}
            grade=file("grade")
            rows=[{"case":suite["cases"][0]["id"],"condition":arm,"repetition":1,"outcome":"PASS","origin":"ACTUAL_EXTERNAL_RUN","trace":file(arm),"grade":grade} for arm in ("baseline","skill")]
            data={"schema_version":1,"model":"fixture","runtime":"fixture","environment":"fixture","grader":"fixture","budget_id":"fixture","skill_commit":"a"*40,"suite_sha256":hashlib.sha256(bench.SUITE.read_bytes()).hexdigest(),"runs":rows}
            with self.assertRaises(ValueError):
                bench.evaluate(data,base,suite)

class ScanEvidenceTests(unittest.TestCase):
    def test_parser_fixture_not_live_evidence(self):
        from verify_scan_evidence import inspect
        r=inspect("BUILD SUCCESSFUL in 1s\nhttps://scans.gradle.com/s/fixture\n","a"*40,"1")
        self.assertEqual(r["status"],"PUBLICATION_REPORTED_BY_GRADLE")
        for log in ("BUILD SUCCESSFUL in 1s\n", "BUILD FAILED\nhttps://scans.gradle.com/s/fixture\n",
                    "BUILD SUCCESSFUL in 1s\nhttps://example.org/s/fixture\n"):
            with self.assertRaises(ValueError):
                inspect(log,"a"*40,"1")
