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
        self.assertEqual(len(result["blockers"]),len(ready.GATES)+len(ready.RUNTIMES))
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


class TechnicalReleaseTests(unittest.TestCase):
    def test_technical_missing_benchmarks_not_a_pass(self):
        report=ready.assess("a"*40,{"candidate_commit":"a"*40},ROOT,mode="technical")
        self.assertEqual(report["status"],"BLOCKED")
        self.assertEqual(len(report["blockers"]),len(ready.GATES))
        self.assertEqual(len(report["comparative_blockers"]),7)
        self.assertEqual(report["comparative_status"],"NOT_RUN")
        self.assertEqual(report["comparative_sessions_recorded"],0)
        self.assertFalse(report["comparative_certified"])
        self.assertFalse(report["promotion_authorized"])

    def test_exact_technical_gates_and_default_certification(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            def ref(name):
                raw=("synthetic test fixture "+name).encode()
                (base/name).write_bytes(raw)
                return {"path":name,"sha256":hashlib.sha256(raw).hexdigest()}
            commit="a"*40
            data={"candidate_commit":commit,"gates":{g:{"status":"PASS","commit":commit,"evidence":ref(g)} for g in ready.GATES}}
            report=ready.assess(commit,data,base,mode="technical")
            self.assertEqual(report["status"],"EVIDENCE_REVIEW_REQUIRED")
            self.assertEqual(report["comparative_status"],"NOT_RUN")
            self.assertFalse(report["promotion_authorized"])
            self.assertEqual(ready.assess(commit,data,base)["status"],"BLOCKED")
            data["gates"]["native_smoke"]["status"]="FAIL"
            self.assertEqual(ready.assess(commit,data,base,mode="technical")["status"],"BLOCKED")

    def test_known_candidate_failure_blocks_technical(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);commit="a"*40
            suite_hash=hashlib.sha256(bench.SUITE.read_bytes()).hexdigest()
            case=bench.load(bench.SUITE)["cases"][0]["id"]
            def ref(name,value):
                raw=json.dumps(value).encode()
                (base/name).write_bytes(raw)
                return {"path":name,"sha256":hashlib.sha256(raw).hexdigest()}
            def manifest(label,sha,outcome):
                trace=ref(label+".trace",{"fixture":label})
                session="fixture-"+label
                grade=ref(label+".grade",{"case":case,"condition":"skill","repetition":1,"outcome":outcome,"trace_sha256":trace["sha256"],"session_id":session,"skill_commit":sha,"suite_sha256":suite_hash,"reviewer":"synthetic fixture"})
                run={"case":case,"condition":"skill","repetition":1,"outcome":outcome,"origin":"ACTUAL_EXTERNAL_RUN","trace":trace,"grade":grade,"session_id":session,"fresh_context":True}
                return ref(label+".json",{"schema_version":1,"model":"fixture","runtime":"fixture","environment":"fixture","grader":"fixture","budget_id":"fixture","skill_commit":sha,"suite_sha256":suite_hash,"runs":[run]})
            data={"candidate_commit":commit,"gates":{g:{"status":"PASS","commit":commit,"evidence":ref(g,{"fixture":g})} for g in ready.GATES},
                  "comparisons":[{"runtime_id":"codex","previous":manifest("previous",ready.BASELINE,"PASS"),"candidate":manifest("candidate",commit,"FAIL")}]}
            report=ready.assess(commit,data,base,mode="technical")
            self.assertEqual(report["status"],"BLOCKED")
            self.assertEqual(report["comparative_status"],"OBSERVED_FAILURE")
            self.assertTrue(any("observed candidate skill failure" in x for x in report["blockers"]))

    def test_historical_scope_only_for_integration(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); repo=base/"repo";repo.mkdir()
            def git(*args):
                return subprocess.run(["git","-C",str(repo),*args],check=True,capture_output=True).stdout.decode().strip()
            git("init");git("config","user.name","Fixture");git("config","user.email","fixture@example.invalid")
            (repo/"README.md").write_text("before")
            (repo/"build.py").write_text("unchanged")
            git("add",".");git("commit","-m","source")
            source=git("rev-parse","HEAD")
            (repo/"README.md").write_text("policy only")
            git("add",".");git("commit","-m","policy")
            candidate=git("rev-parse","HEAD")
            def ref(name,value):
                raw=json.dumps(value).encode()
                (base/name).write_bytes(raw)
                return {"path":name,"sha256":hashlib.sha256(raw).hexdigest()}
            scope={"source_commit":source,"candidate_commit":candidate,"changed_paths":["README.md"],"decision":"INTEGRATION_SCOPE_UNCHANGED","reviewer":"synthetic fixture"}
            data={"candidate_commit":candidate,"scope_review":{"source_commit":source,"evidence":ref("scope",scope)},"gates":{g:{"status":"PASS","commit":source if g in ready.SCOPED_GATES else candidate,"evidence":ref(g,{"fixture":g})} for g in ready.GATES}}
            result=ready.assess(candidate,data,base,mode="technical",repo=repo)
            self.assertEqual(result["status"],"EVIDENCE_REVIEW_REQUIRED")
            self.assertEqual(sum(x["status"]=="HISTORICAL_SCOPE_EVIDENCE" for x in result["technical_gate_details"]),4)
            self.assertEqual(ready.assess(candidate,data,base)["status"],"BLOCKED")
            data["gates"]["python_tests"]["commit"]=source
            self.assertEqual(ready.assess(candidate,data,base,mode="technical",repo=repo)["status"],"BLOCKED")
            self.check_gate_reviews(base,repo,git,source,candidate,ref)
            (repo/"build.py").write_text("changed")
            git("add",".");git("commit","-m","integration changed")
            with self.assertRaises(ValueError):
                ready.git_scope(source,git("rev-parse","HEAD"),repo)
            with self.assertRaises(ValueError):
                ready.git_scope(candidate,source,repo)


    def test_only_named_publication_addition_allowed(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d)
            def git(*args):
                return subprocess.run(["git","-C",str(repo),*args],check=True,capture_output=True).stdout.decode().strip()
            git("init");git("config","user.name","Fixture");git("config","user.email","fixture@example.invalid")
            (repo/"README.md").write_text("source")
            git("add",".");git("commit","-m","source");source=git("rev-parse","HEAD")
            workflow=repo/ready.ONE_TIME_PUBLICATION_PATH
            workflow.parent.mkdir(parents=True);workflow.write_text("synthetic publication-only fixture")
            git("add",".");git("commit","-m","publication")
            self.assertEqual(ready.git_scope(source,git("rev-parse","HEAD"),repo),[ready.ONE_TIME_PUBLICATION_PATH])
            (workflow.parent/"live-validation.yml").write_text("not permitted")
            git("add",".");git("commit","-m","integration change")
            with self.assertRaises(ValueError):ready.git_scope(source,git("rev-parse","HEAD"),repo)

    def check_gate_reviews(self,base,repo,git,source,candidate,ref):
        # Actual Git fixture; hashes and review records are synthetic, never live evidence.
        import copy
        def archive(name,raw):
            (base/name).write_bytes(raw)
            return {"path":name,"sha256":hashlib.sha256(raw).hexdigest()}
        def passing(gate):
            return {"gate":gate,"commit":candidate,"status":"PASS"}
        gates={g:{"status":"PASS","commit":candidate,"evidence":ref("exact-"+g,passing(g))} for g in ready.GATES}
        reviews={}
        records={}
        changes=ready.git_scope(source,candidate,repo,detailed=True)
        self.assertEqual(changes,[{"path":"README.md","before_blob":git("rev-parse",source+":README.md"),
                                   "after_blob":git("rev-parse",candidate+":README.md"),"mode":"100644"}])
        scan={"commit":source,"status":"PUBLICATION_REPORTED_BY_GRADLE","run_id":"1",
              "scan_url":"https://gradle.com/s/fixture","log_sha256":"a"*64}
        scan_ref=ref("scan-record",scan)
        artifact=archive("scan-artifact",b"synthetic scan artifact")
        maven={"commit":source,"scope":"synthetic-maven-scopes","status":"NO_MATCHES_IN_COLLECTED_COMPONENTS",
               "collected_components":1,"queried_components":1,"results":[{"purl":"pkg:maven/example/test@1","advisories":[]}]}
        for gate in sorted(ready.REUSE_GATES | set(ready.HOST_PACKAGES)):
            original={"gate":gate,"commit":source,"status":"PASS"}
            extra={}
            if gate in ("native_smoke","compose_smoke"):
                original.update(result="BUILD SUCCESSFUL",signature_v2=True,signature_v3=True,zipalign_verified=True,
                                branch_release="PASS",branch_debug="PASS",apk_sha256="b"*64)
            elif gate in ("live_providers","gitee_direct"):
                names=("github","gitlab","gitea","forgejo") if gate=="live_providers" else ("gitee",)
                original.update(status="PASS_SELECTED",providers=[{"provider":x,"status":"VERIFIED_SEARCH_AND_SOURCE" if gate=="live_providers" else "VERIFIED_DIRECT_SOURCE"} for x in names])
            elif gate in ("native_sca","compose_sca"):
                original.update(report=maven,sbom_components=1)
            elif gate=="public_build_scan":
                original.update(run_id=1,run_conclusion="success",job_conclusion="success",scan_evidence=scan,
                                artifact_sha256=artifact["sha256"],scan_evidence_sha256=scan_ref["sha256"])
                extra.update(scan_artifact=artifact,scan_record=scan_ref)
            else:
                before=archive(gate+"-old",gate.encode())
                after=archive(gate+"-new",gate.encode())
                original["archive_sha256"]=before["sha256"]
                package=ready.HOST_PACKAGES[gate]
                package_record=passing(package)
                package_record.update(sha256=after["sha256"],crc="PASS")
                gates[package]["evidence"]=ref("exact-"+package,package_record)
                extra.update(source_archive=before,candidate_archive=after,
                             candidate_package_evidence_sha256=gates[package]["evidence"]["sha256"])
            original_ref=ref("historical-"+gate,original)
            gates[gate]={"status":"PASS","commit":source,"evidence":original_ref}
            review=dict(gate=gate,source_commit=source,candidate_commit=candidate,changes=changes,
                        source_evidence_sha256=original_ref["sha256"],reviewer="synthetic fixture",
                        decision="IDENTICAL_HOST_ARCHIVE" if gate in ready.HOST_PACKAGES else "GATE_SCOPE_UNCHANGED",**extra)
            records[gate]=review
            reviews[gate]=ref("review-"+gate,review)
        data={"candidate_commit":candidate,"gates":gates,"historical_gate_reviews":reviews}
        def assess(value):
            return ready.assess(candidate,value,base,mode="technical",repo=repo)
        report=assess(data)
        self.assertEqual(report["status"],"EVIDENCE_REVIEW_REQUIRED")
        self.assertEqual(len(report["technical_gate_details"]),16)
        self.assertFalse(report["promotion_authorized"])
        self.assertFalse(report["comparative_certified"])
        self.assertEqual(sum(x["status"]=="HISTORICAL_SCOPE_EVIDENCE" for x in report["technical_gate_details"]),7)
        self.assertEqual(sum(x["status"]=="HISTORICAL_IDENTICAL_ARCHIVE_EVIDENCE" for x in report["technical_gate_details"]),2)
        self.assertTrue(all(x["evidence_commit"]==source and "review_sha256" in x for x in report["technical_gate_details"] if x["status"].startswith("HISTORICAL")))
        self.assertEqual(ready.assess(candidate,data,base,repo=repo)["status"],"BLOCKED")
        missing=copy.deepcopy(data);del missing["historical_gate_reviews"]["public_build_scan"]
        self.assertEqual(assess(missing)["status"],"BLOCKED")
        for gate in set(ready.GATES)-set(reviews):
            with self.subTest(exact_gate=gate):
                invalid=copy.deepcopy(data);invalid["gates"][gate]["commit"]=source
                if gate in ready.HOST_PACKAGES.values():
                    with self.assertRaises(ValueError):assess(invalid)
                else:
                    self.assertEqual(assess(invalid)["status"],"BLOCKED")
                invalid["historical_gate_reviews"][gate]=reviews["native_smoke"]
                with self.assertRaises(ValueError):assess(invalid)
        for field,value in (("gate","compose_smoke"),("candidate_commit",source),("source_commit",candidate),
                            ("source_evidence_sha256","0"*64),("changes",[]),("reviewer",""),("decision","WAIVE")):
            with self.subTest(review_field=field):
                invalid=copy.deepcopy(data);record=dict(records["native_smoke"],**{field:value})
                invalid["historical_gate_reviews"]["native_smoke"]=ref("invalid-review",record)
                with self.assertRaises(ValueError):assess(invalid)
        invalid=copy.deepcopy(data);invalid["gates"]["native_smoke"]["status"]="FAIL"
        with self.assertRaises(ValueError):assess(invalid)
        invalid=copy.deepcopy(data);invalid["scope_review"]={}
        with self.assertRaises(ValueError):assess(invalid)
        invalid=copy.deepcopy(data);invalid["historical_gate_reviews"]["public_build_scan"]=ref("invalid-scan",dict(records["public_build_scan"],scan_artifact=archive("wrong-scan",b"different")))
        with self.assertRaises(ValueError):assess(invalid)
        for gate in ready.HOST_PACKAGES:
            with self.subTest(host=gate):
                invalid=copy.deepcopy(data)
                invalid["historical_gate_reviews"][gate]=ref("invalid-host",dict(records[gate],candidate_archive=archive("different-host",b"changed bytes")))
                with self.assertRaises(ValueError):assess(invalid)
        invalid=copy.deepcopy(data);invalid["historical_gate_reviews"]["native_smoke"]["sha256"]="0"*64
        with self.assertRaises(ValueError):assess(invalid)
        (repo/"docs").mkdir();(repo/"docs"/"unreviewed.md").write_text("new")
        git("add",".");git("commit","-m","unreviewed addition")
        with self.assertRaises(ValueError):ready.git_scope(source,git("rev-parse","HEAD"),repo,detailed=True)
        git("reset","--hard",candidate)
        git("update-index","--chmod=+x","README.md");git("commit","-m","mode change")
        with self.assertRaises(ValueError):ready.git_scope(source,git("rev-parse","HEAD"),repo,detailed=True)
        git("reset","--hard",candidate)
        (repo/"README.md").unlink();(repo/"README.md").symlink_to("build.py")
        git("add",".");git("commit","-m","symlink")
        with self.assertRaises(ValueError):ready.git_scope(source,git("rev-parse","HEAD"),repo,detailed=True)
        git("reset","--hard",candidate)
        with self.assertRaises(ValueError):ready.git_scope(candidate,source,repo,detailed=True)

    def test_historical_result_rejects_failed_or_misattributed_evidence(self):
        source="a"*40
        for gate in ready.REUSE_GATES | set(ready.HOST_PACKAGES):
            for row in ({"commit":source,"gate":gate,"status":"FAIL"},
                        {"commit":"b"*40,"gate":gate,"status":"PASS"},
                        {"commit":source,"gate":"wrong","status":"PASS"}):
                with self.subTest(gate=gate,row=row),self.assertRaises(ValueError):
                    ready.verify_historical_result(gate,source,row)
