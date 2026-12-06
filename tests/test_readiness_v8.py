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


    def test_both_official_hosts(self):
        from verify_scan_evidence import inspect
        for host in ("gradle.com","scans.gradle.com"):
            with self.subTest(host=host):
                url=f"https://{host}/s/fixture123"
                r=inspect("BUILD SUCCESSFUL in 1s\n"+url+"\n", "a"*40,"1")
                self.assertEqual(r["scan_url"],url)
                self.assertEqual(r["log_format"],"GRADLE_OUTPUT")

    def test_reject_spoofed_and_ambiguous_urls(self):
        from verify_scan_evidence import inspect
        for url in ("http://gradle.com/s/fixture","https://gradle.com.evil.example/s/fixture",
                    "https://evil.example/https://gradle.com/s/fixture",
                    "https://gradle.com@evil.example/s/fixture",
                    "https://gradle.com:443/s/fixture","https://gradle.com/s/fixture?x=1",
                    "https://gradle.com/s/fixture/extra","https://gradle.com/s/fixture#fragment",
                    "echo https://gradle.com/s/fixture",
                    "https://gradle.com/s/one\nhttps://scans.gradle.com/s/two"):
            with self.subTest(url=url),self.assertRaises(ValueError):
                inspect("BUILD SUCCESSFUL in 1s\n"+url+"\n","a"*40,"1")

    def test_single_invocation_and_timestamped_replay(self):
        from verify_scan_evidence import inspect
        log=("2026-12-06T16:02:21.3450416Z BUILD SUCCESSFUL in 1m 16s\n"
             "2026-12-06T16:02:21.4365590Z Publishing Build Scan to Develocity...\n"
             "2026-12-06T16:02:21.8369229Z https://gradle.com/s/fixture123\n")
        with self.assertRaises(ValueError):
            inspect(log,"a"*40,"1")
        r=inspect(log,"a"*40,"1",github_step_log=True)
        self.assertEqual(r["scan_url"],"https://gradle.com/s/fixture123")
        self.assertEqual(r["log_format"],"GITHUB_SINGLE_STEP_EXCERPT")
        self.assertEqual(r["log_sha256"],hashlib.sha256(log.encode()).hexdigest())
        for tail in ("BUILD FAILED in 1s\n","BUILD SUCCESSFUL in 2s\n"):
            with self.assertRaises(ValueError):
                inspect("BUILD SUCCESSFUL in 1s\nhttps://gradle.com/s/fixture\n"+tail,"a"*40,"1")

    def test_duplicate_identical_url_and_ansi(self):
        from verify_scan_evidence import inspect
        log="\x1b[32mBUILD SUCCESSFUL in 1s\x1b[0m\nhttps://gradle.com/s/fixture\nhttps://gradle.com/s/fixture\n"
        self.assertEqual(inspect(log,"a"*40,"1")["scan_url"],"https://gradle.com/s/fixture")


class AuthenticatedGiteaTests(unittest.TestCase):
    def test_authentication_is_explicit_and_no_fallback(self):
        with patch.object(live.u,"fetch_json") as anonymous,patch.object(live.authenticated,"fetch_json",side_effect=HTTPError("https://gitea.com/api/v1/repos/search",429,"limited",None,None)) as auth:
            row=live.verify("gitea",gitea_token="fictional-token-123456")
            self.assertEqual(row["status"],"UNVERIFIED")
            self.assertEqual(row["checks"]["transport"]["mode"],"AUTHENTICATED_PUBLIC_GITEA")
            self.assertEqual(auth.call_count,1)
            anonymous.assert_not_called()
            self.assertNotIn("fictional-token-123456",str(row))
        with patch.object(live.authenticated,"fetch_json") as auth,patch.object(live.u,"fetch_json") as anonymous:
            self.assertEqual(live.verify("gitea",gitea_token="")["status"],"UNVERIFIED")
            self.assertEqual(live.verify("github",gitea_token="fictional-token-123456")["status"],"UNVERIFIED")
            auth.assert_not_called();anonymous.assert_not_called()

    def test_fixed_routes_and_header_only(self):
        from gitea_readonly_probe import fetch_json,validate_route
        from unittest.mock import MagicMock
        route="repos/search?q=tea&private=false&is_private=false"
        response=MagicMock()
        response.geturl.return_value="https://gitea.com/api/v1/"+route
        response.read.return_value=b'{"ok":true,"data":[]}'
        opener=MagicMock();opener.open.return_value.__enter__.return_value=response
        with patch("gitea_readonly_probe.build_opener",return_value=opener):
            self.assertEqual(fetch_json("gitea",route,"fictional-token-123456")["ok"],True)
        request=opener.open.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"),"token fictional-token-123456")
        self.assertEqual(request.get_method(),"GET")
        self.assertNotIn("fictional",request.full_url)
        for bad in ("https://evil.example/","repos/other/private","repos/gitea/tea/../private",
                    "repos/gitea/tea/contents/%2e%2e/private","repos/search?q=secret&private=false&is_private=false",
                    "repos/search?q=tea&private=true&is_private=false","repos/gitea/tea?token=leak"):
            with self.subTest(route=bad),self.assertRaises(ValueError):
                validate_route("gitea",bad)
        with self.assertRaises(ValueError): validate_route("forgejo",route)
