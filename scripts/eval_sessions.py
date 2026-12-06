#!/usr/bin/env python3
"""Prepare isolated paired evaluation requests and collect real external adapter traces.

An operator supplies a reviewed absolute executable adapter. No shell, default
provider, API key creation, paid dispatch, grading, installation or sandbox is implied.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
import time
from benchmark_v8 import SUITE, load, checked_file

def schedule(commit, cases=None, repetitions=5, seed=0):
    if not isinstance(commit,str) or not re.fullmatch("[a-f0-9]{40}",commit):
        raise ValueError("Exact commit required")
    suite=load(SUITE)
    allowed={c["id"]:c for c in suite["cases"]}
    chosen=list(allowed) if cases is None else cases
    if not chosen or len(set(chosen))!=len(chosen) or not set(chosen)<=set(allowed):
        raise ValueError("Unknown or duplicate case")
    if type(repetitions) is not int or not suite["minimum_repetitions"]<=repetitions<=100:
        raise ValueError("At least five repetitions required")
    rng=random.Random(seed); requests=[]
    for key in chosen:
        for rep in range(1,repetitions+1):
            arms=["baseline","skill"]; rng.shuffle(arms)
            for arm in arms:
                requests.append({"id":f"{key}-{rep}-{arm}","case":key,"condition":arm,"repetition":rep,
                                 "prompt":allowed[key]["scenario"],"skill_commit":commit,"fresh_context_required":True})
    return {"status":"PLAN_ONLY","suite_sha256":hashlib.sha256(SUITE.read_bytes()).hexdigest(),"skill_commit":commit,
            "seed":seed,"requests":requests,"note":"Same task in both arms; provision separate clean sessions and matching permissions. Rubric not sent to evaluated model."}

def collect(request, adapter, destination, timeout):
    if not adapter.is_absolute() or not adapter.is_file():
        raise ValueError("Reviewed absolute adapter executable required")
    if type(timeout) is not int or not 1<=timeout<=1800:
        raise ValueError("Timeout must be 1..1800 seconds")
    if request.get("condition") not in ("baseline","skill") or request.get("fresh_context_required") is not True:
        raise ValueError("Invalid session request")
    if not isinstance(request.get("id"),str) or not re.fullmatch("[A-Za-z0-9_-]{1,150}",request["id"]):
        raise ValueError("Invalid request ID")
    # Verify the request against the pinned suite; reject arbitrary prompts or conditions.
    planned=schedule(request["skill_commit"],[request["case"]],max(5,request["repetition"]))
    if request not in planned["requests"]:
        raise ValueError("Request does not match locked scenario")
    if not destination.is_dir() or destination.is_symlink():
        raise ValueError("Existing private destination required")
    trace=destination/(request["id"]+".trace")
    metadata=destination/(request["id"]+".json")
    if trace.exists() or metadata.exists():
        raise ValueError("Refusing to overwrite evidence")
    start=time.monotonic()
    # Adapter is a trusted operator tool, not an isolation boundary. It must create
    # a fresh actual model session and return its real transcript on stdout.
    # A separate temporary working directory prevents accidental relative-path reuse.
    with tempfile.TemporaryDirectory(prefix="ape-eval-") as work, trace.open("xb") as out:
        try:
            run=subprocess.run([str(adapter)],input=json.dumps(request,ensure_ascii=False).encode(),
                               stdout=out,stderr=subprocess.DEVNULL,cwd=work,timeout=timeout,check=False)
            code=run.returncode
        except (OSError,subprocess.TimeoutExpired):
            code=None
    size=trace.stat().st_size
    result={"status":"TRACE_CAPTURED_UNGRADED" if code==0 and 0<size<=32_000_000 else "BLOCKED",
            "request":request,"adapter_exit":code,"latency_seconds":time.monotonic()-start,
            "note":"Adapter output captured; independent reviewer must verify actual session identity, isolation, tool calls and rubric. Never a PASS by itself."}
    if 0<size<=32_000_000:
        h=hashlib.sha256(trace.read_bytes()).hexdigest()
        result["trace"]={"path":trace.name,"sha256":h}
        checked_file(destination,result["trace"])
    with metadata.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("plan"); q.add_argument("commit"); q.add_argument("--case",action="append"); q.add_argument("--repetitions",type=int,default=5); q.add_argument("--seed",type=int,default=0)
    q=sub.add_parser("collect"); q.add_argument("request",type=Path); q.add_argument("adapter",type=Path); q.add_argument("destination",type=Path); q.add_argument("--timeout",type=int,default=300); q.add_argument("--authorized-adapter",action="store_true",required=True)
    a=p.parse_args()
    try:
        result=schedule(a.commit,a.case,a.repetitions,a.seed) if a.command=="plan" else collect(load(a.request),a.adapter,a.destination,a.timeout)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 1 if result["status"]=="BLOCKED" else 0
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as e:
        p.exit(2,"Evaluation operation blocked: "+str(e)+"\n")
if __name__=="__main__":
    raise SystemExit(main())
