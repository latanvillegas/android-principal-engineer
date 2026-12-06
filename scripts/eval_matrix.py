#!/usr/bin/env python3
"""Generate a private-ready plan for all paired comparisons, not model execution."""
import argparse
import json
from pathlib import Path
from eval_sessions import schedule
from release_readiness import BASELINE, RUNTIMES

def matrix(commit, repetitions=5, seed=42):
    if commit==BASELINE:
        raise ValueError("Candidate must differ from published baseline")
    previous=schedule(BASELINE,repetitions=repetitions,seed=seed)
    candidate=schedule(commit,repetitions=repetitions,seed=seed)
    runs=[]
    for runtime in RUNTIMES:
        for label,plan in (("previous",previous),("candidate",candidate)):
            for request in plan["requests"]:
                runs.append({"runtime_id":runtime,"version_arm":label,"request":request})
    return {"status":"PLAN_ONLY","candidate_commit":commit,"baseline_commit":BASELINE,
            "suite_sha256":candidate["suite_sha256"],"repetitions":repetitions,
            "total_sessions":len(runs),"actual_sessions":0,"requests":runs}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit");p.add_argument("--output",required=True,type=Path)
    p.add_argument("--repetitions",type=int,default=5);p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    try:
        plan=matrix(a.commit,a.repetitions,a.seed)
        with a.output.open("x",encoding="utf-8") as stream:json.dump(plan,stream,ensure_ascii=False)
        print("PLAN_ONLY: "+str(plan["total_sessions"])+" independent requested sessions; actual sessions: 0")
    except (ValueError,OSError,TypeError):
        p.exit(2,"Evaluation matrix blocked.\n")
if __name__=="__main__":
    main()
