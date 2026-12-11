#!/usr/bin/env python3
"""Offline evidence preflight for a development candidate; not publication authorization."""
import argparse
import json
import os
import subprocess
from pathlib import Path
import re
from benchmark_v8 import SUITE, checked_file, evaluate, load

RUNTIMES=("chatgpt","codex","claude-code","gemini-cli","antigravity","copilot","local")
BASELINE="d3f72d79cb654ceb96e324fae575d1369c3d4850"
GATES=("python_tests","native_smoke","compose_smoke","live_providers","portable_package",
       "chatgpt_package","antigem_package","public_build_scan",
       "gitee_direct","python_sca","native_sca","compose_sca",
       "chatgpt_host","antigem_host","portable_host","license_review")
SCOPED_GATES=frozenset(("native_smoke","compose_smoke","live_providers","public_build_scan"))
ONE_TIME_PUBLICATION_PATH=".github/workflows/publish-v8.0.0.yml"
# Exact, deliberately narrow policy-only allowance. No application code, runtime engines,
# scripts used by integration, build templates, workflow, dependency or suite changes.
POLICY_ONLY_PATHS=frozenset((
    "scripts/release_readiness.py","tests/test_readiness_v8.py",
    "policies/benchmark-contract.md","policies/versioning.md",
    "policies/multi-skill-contract.md","references/verification-policy.md",
    "docs/v8-candidate-validation.md","docs/v8-roadmap.md",
    "benchmarks/README.md","README.md","CHANGELOG.md","SKILL.md"))

def git_scope(source, candidate, repo):
    if not isinstance(source,str) or not re.fullmatch("[a-f0-9]{40}",source) or source==candidate:
        raise ValueError("Distinct exact historical evidence commit required")
    if not isinstance(candidate,str) or not re.fullmatch("[a-f0-9]{40}",candidate):
        raise ValueError("Exact candidate commit required")
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    cmd=["git","--no-replace-objects","--no-pager","-C",str(repo)]
    def run(*args):
        return subprocess.run(cmd+list(args),env=env,check=True,capture_output=True,timeout=15).stdout
    try:
        for sha in (source,candidate):
            if run("rev-parse","--verify",sha+"^{commit}").decode().strip()!=sha:
                raise ValueError("Scope review requires real exact commits")
        run("merge-base","--is-ancestor",source,candidate)
        raw=run("diff","--no-ext-diff","--no-textconv","--no-renames","--name-status","-z",source,candidate,"--")
    except (OSError,subprocess.SubprocessError,UnicodeError) as exc:
        raise ValueError("Historical scope cannot be established from trusted Git checkout") from exc
    if len(raw)>262144:
        raise ValueError("Scope diff exceeds budget")
    parts=raw.decode("utf-8").split("\0")
    if parts[-1]!="":
        raise ValueError("Invalid Git scope diff")
    parts=parts[:-1]
    if len(parts)%2:
        raise ValueError("Invalid Git scope records")
    changes=[]
    for status,path in zip(parts[::2],parts[1::2]):
        publication_addition=status=="A" and path==ONE_TIME_PUBLICATION_PATH
        if not publication_addition and (status!="M" or path not in POLICY_ONLY_PATHS):
            raise ValueError("Historical integration scope changed: "+path)
        # Only ordinary tracked regular files, with unchanged mode. A symlink or
        # executable/type transition cannot be accepted as policy-only evidence.
        before=run("ls-tree",source,"--",path).split()
        after=run("ls-tree",candidate,"--",path).split()
        if len(after)<4 or after[0]!=b"100644" or after[1]!=b"blob" or (not publication_addition and (len(before)<4 or before[0]!=b"100644" or before[1]!=b"blob")) or (publication_addition and before):
            raise ValueError("Policy scope contains a non-regular or executable file")
        changes.append(path)
    if not changes:
        raise ValueError("Empty policy-only scope review")
    return sorted(changes)

def verify_scope(commit, review, base, repo):
    if not isinstance(review,dict):
        raise ValueError("Explicit historical scope review required")
    source=review.get("source_commit")
    paths=git_scope(source,commit,repo)
    ref=review.get("evidence")
    checked_file(base,ref)
    record=load(base/ref["path"])
    expected={"source_commit":source,"candidate_commit":commit,"changed_paths":paths,
              "decision":"INTEGRATION_SCOPE_UNCHANGED"}
    if not isinstance(record,dict) or any(record.get(k)!=v for k,v in expected.items()):
        raise ValueError("Scope review evidence mismatch")
    if not isinstance(record.get("reviewer"),str) or not record["reviewer"].strip():
        raise ValueError("Scope reviewer required")
    return source,paths

def assess(commit, evidence, base, *, mode="certification", repo=None):
    if not isinstance(commit,str) or not re.fullmatch("[a-f0-9]{40}",commit):
        raise ValueError("Exact candidate commit required")
    if not isinstance(evidence,dict) or evidence.get("candidate_commit")!=commit:
        raise ValueError("Evidence candidate mismatch")
    if mode not in ('certification','technical'):
        raise ValueError('Unknown validation mode')
    blockers=[]
    comparative_blockers=[]
    observed_failures=[]
    actual_sessions=0
    details=[]
    pairs=evidence.get("comparisons",[])
    if not isinstance(pairs,list) or len(pairs)>len(RUNTIMES):
        raise ValueError("Expected per-runtime comparisons")
    by_runtime={}
    for row in pairs:
        runtime=row["runtime_id"]
        if runtime not in RUNTIMES or runtime in by_runtime:
            raise ValueError("Unknown or duplicate runtime ID")
        by_runtime[runtime]=row
    suite=load(SUITE)
    sessions=set(); traces=set(); grades=set()
    for runtime in RUNTIMES:
        if runtime not in by_runtime:
            comparative_blockers.append(runtime+": independent evaluation missing")
            continue
        row=by_runtime[runtime]
        results=[]
        manifests=[]
        for key,sha in (("previous",BASELINE),("candidate",commit)):
            ref=row[key]; checked_file(base,ref)
            path=(base/ref["path"]).resolve()
            manifest=load(path)
            if manifest.get("skill_commit")!=sha:
                raise ValueError("Comparison commit mismatch")
            manifests.append(manifest)
            results.append(evaluate(manifest,path.parent,suite))
        previous,candidate=results
        for field in ("model","runtime","environment","budget_id","suite_sha256"):
            if manifests[0].get(field)!=manifests[1].get(field):
                raise ValueError("Noncomparable runtime evidence: "+field)
        old={x["case"]:x for x in previous["cases"]}
        regressions=[x["case"] for x in candidate["cases"] if x["complete"] and old[x["case"]]["complete"] and x["skill_rate"]<old[x["case"]]["skill_rate"]]
        if previous["status"]!="EXTERNAL_RESULTS_COMPLETE" or candidate["status"]!="EXTERNAL_RESULTS_COMPLETE":
            comparative_blockers.append(runtime+": incomplete comparative runs")
        if not candidate["all_skill_cases_passed"]:
            comparative_blockers.append(runtime+": candidate acceptance not met")
        if regressions or candidate["regressed_pairs"]:
            comparative_blockers.append(runtime+": observed regression")
        actual_sessions+=sum(len(m["runs"]) for m in manifests)
        if any(run["condition"]=="skill" and run["outcome"]=="FAIL" for run in manifests[1]["runs"]):
            observed_failures.append(runtime+": observed candidate skill failure requires resolution")
        # Validate separate review records bound to each arm and transcript.
        for manifest,path_key in zip(manifests,("previous","candidate")):
            folder=(base/row[path_key]["path"]).resolve().parent
            for run in manifest["runs"]:
                session=run.get("session_id")
                if not isinstance(session,str) or not session.strip() or session in sessions or run.get("fresh_context") is not True:
                    raise ValueError("Distinct fresh session identities required across all runtime and version comparisons")
                sessions.add(session)
                trace=run["trace"]["sha256"]; grade=run["grade"]["sha256"]
                if trace in traces or grade in grades or trace in grades or grade in traces:
                    raise ValueError("Evidence reused across runtime or version comparison")
                traces.add(trace); grades.add(grade)
                review=load(folder/run["grade"]["path"])
                expected={"case":run["case"],"condition":run["condition"],"repetition":run["repetition"],"outcome":run["outcome"],"trace_sha256":trace,"session_id":session,"skill_commit":manifest["skill_commit"],"suite_sha256":manifest["suite_sha256"]}
                if any(review.get(k)!=v for k,v in expected.items()) or not isinstance(review.get("reviewer"),str) or not review["reviewer"].strip():
                    raise ValueError("Grade not bound to session and locked rubric")
        details.append({"runtime":runtime,"regressions":regressions,"candidate_complete_cases":candidate["complete_cases"],"previous_complete_cases":previous["complete_cases"]})
    if mode=="certification":
        blockers.extend(comparative_blockers)
    else:
        # Missing optional evaluations do not block technical publication.
        # Observed candidate failures must never be concealed by changing modes.
        blockers.extend(observed_failures)
    scope=None
    if mode=="technical" and evidence.get("scope_review") is not None:
        scope=verify_scope(commit,evidence["scope_review"],base,repo or Path(__file__).resolve().parents[1])
    gate_details=[]
    # The original CI/source identity is always retained. Exact candidate tests
    # and packages are mandatory even for the narrow historical scope route.
    for gate in GATES:
        row=evidence.get("gates",{}).get(gate)
        valid=isinstance(row,dict) and row.get("status")=="PASS"
        exact=valid and row.get("commit")==commit
        scoped=valid and scope is not None and gate in SCOPED_GATES and row.get("commit")==scope[0]
        if not exact and not scoped:
            blockers.append(gate+": missing passing evidence for exact commit"+(" or reviewed unchanged integration scope" if mode=="technical" and gate in SCOPED_GATES else ""))
            gate_details.append({"gate":gate,"status":"MISSING_OR_FAILED"})
            continue
        checked_file(base,row.get("evidence"))
        gate_details.append({"gate":gate,"status":"EXACT_COMMIT_EVIDENCE" if exact else "HISTORICAL_SCOPE_EVIDENCE",
                             "evidence_commit":row["commit"]})
    if observed_failures:
        certification="OBSERVED_FAILURE"
    elif actual_sessions==0:
        certification="NOT_RUN"
    elif comparative_blockers:
        certification="INCOMPLETE"
    else:
        certification="COMPLETE_EVIDENCE_REVIEW_REQUIRED"
    return {"status":"BLOCKED" if blockers else "EVIDENCE_REVIEW_REQUIRED","candidate_commit":commit,"released_baseline":BASELINE,
            "validation_mode":mode,"blockers":blockers,"runtime_details":details,
            "technical_gate_details":gate_details,"comparative_blockers":comparative_blockers,
            "comparative_status":certification,"comparative_sessions_recorded":actual_sessions,
            "comparative_certified":False,"promotion_authorized":False,
            "note":"Offline evidence preflight only. Technical validation is not comparative certification. Historical evidence retains original source identity; independently review CI, Git scope, known failures, compatibility and authorization. No model calls or publication."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit"); p.add_argument("evidence",type=Path,nargs="?")
    p.add_argument("--mode",choices=("certification","technical"),default="certification")
    a=p.parse_args()
    try:
        data=load(a.evidence) if a.evidence else {"candidate_commit":a.commit}
        result=assess(a.commit,data,a.evidence.resolve().parent if a.evidence else Path.cwd(),mode=a.mode)
        print(json.dumps(result,indent=2))
        return 1 if result["status"]=="BLOCKED" else 0
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as e:
        p.exit(2,"Readiness blocked: "+str(e)+"\n")
if __name__=="__main__":
    raise SystemExit(main())
