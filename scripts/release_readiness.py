#!/usr/bin/env python3
"""Offline evidence preflight for a development candidate; not publication authorization."""
import argparse
import json
from pathlib import Path
import re
from benchmark_v8 import SUITE, checked_file, evaluate, load

RUNTIMES=("chatgpt","codex","claude-code","gemini-cli","antigravity","copilot","local")
BASELINE="074439edc326296a09cc2cf4e6cf116cd4df3f28"

def assess(commit, evidence, base):
    if not isinstance(commit,str) or not re.fullmatch("[a-f0-9]{40}",commit):
        raise ValueError("Exact candidate commit required")
    if not isinstance(evidence,dict) or evidence.get("candidate_commit")!=commit:
        raise ValueError("Evidence candidate mismatch")
    blockers=[]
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
            blockers.append(runtime+": independent evaluation missing")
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
            blockers.append(runtime+": incomplete comparative runs")
        if not candidate["all_skill_cases_passed"]:
            blockers.append(runtime+": candidate acceptance not met")
        if regressions or candidate["regressed_pairs"]:
            blockers.append(runtime+": observed regression")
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
    # CI claims must be corroborated independently from the actual host run.
    for gate in ("python_tests","native_smoke","compose_smoke","live_providers","portable_package","chatgpt_package","antigem_package","public_build_scan"):
        row=evidence.get("gates",{}).get(gate)
        if not isinstance(row,dict) or row.get("status")!="PASS" or row.get("commit")!=commit:
            blockers.append(gate+": missing passing evidence for exact commit")
            continue
        checked_file(base,row.get("evidence"))
    return {"status":"BLOCKED" if blockers else "EVIDENCE_REVIEW_REQUIRED","candidate_commit":commit,"released_baseline":BASELINE,
            "blockers":blockers,"runtime_details":details,"promotion_authorized":False,
            "note":"Offline checks of supplied records, not proof of execution, independent grading, CI authenticity or permission to publish. Review actual CI and branch refs separately."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit"); p.add_argument("evidence",type=Path,nargs="?")
    a=p.parse_args()
    try:
        data=load(a.evidence) if a.evidence else {"candidate_commit":a.commit}
        result=assess(a.commit,data,a.evidence.resolve().parent if a.evidence else Path.cwd())
        print(json.dumps(result,indent=2))
        return 1 if result["status"]=="BLOCKED" else 0
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as e:
        p.exit(2,"Readiness blocked: "+str(e)+"\n")
if __name__=="__main__":
    raise SystemExit(main())
