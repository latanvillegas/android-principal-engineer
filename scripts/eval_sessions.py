#!/usr/bin/env python3
"""Prepare isolated paired evaluation requests and collect real external adapter traces.

An operator supplies a reviewed absolute executable adapter. No shell, default
provider, API key creation, paid dispatch, grading, installation or sandbox is implied.
"""
import argparse
import hashlib
import json
import os
import selectors
import signal
import stat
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

MAX_TRACE_BYTES=32_000_000

def private_directory(destination):
    if not destination.is_dir() or destination.is_symlink():
        raise ValueError("Existing private destination required")
    if os.name=="posix":
        info=destination.stat()
        if info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)&0o077:
            raise ValueError("Evidence directory must be owned by operator with private permissions")

def exclusive_file(path, binary=False):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    return os.fdopen(fd,"wb" if binary else "w",**({} if binary else {"encoding":"utf-8"}))

def capture_posix(adapter, payload, work, out, timeout, max_bytes=MAX_TRACE_BYTES):
    """Bound output as it arrives; terminate child process group on timeout/overflow."""
    deadline=time.monotonic()+timeout
    process=None
    code=None
    reason=None
    try:
        process=subprocess.Popen([str(adapter)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL,cwd=work,start_new_session=True)
        # The locked scenario request is small; never let an arbitrary prompt fill stdin.
        if len(payload)>4096: raise ValueError("Locked evaluation request exceeds pipe budget")
        process.stdin.write(payload)
        process.stdin.close()
        written=0
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout,selectors.EVENT_READ)
            while True:
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    reason="TIMEOUT"; break
                if not selector.select(remaining):
                    reason="TIMEOUT"; break
                data=os.read(process.stdout.fileno(),min(65536,max_bytes-written+1))
                if not data:
                    try: code=process.wait(timeout=max(0.001,deadline-time.monotonic()))
                    except subprocess.TimeoutExpired: reason="TIMEOUT"
                    break
                if written+len(data)>max_bytes:
                    out.write(data[:max_bytes-written])
                    reason="TRACE_LIMIT"
                    break
                out.write(data); written+=len(data)
    except (OSError,ValueError):
        reason="ADAPTER_IO_FAILURE"
    finally:
        if process is not None:
            # Even after a normal parent exit, a same-group descendant may remain.
            # This is not containment of an adapter that deliberately escapes its group.
            try: os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            except OSError: reason=reason or "CLEANUP_FAILED"
            try: process.wait(timeout=2)
            except subprocess.TimeoutExpired: reason=reason or "CLEANUP_FAILED"
            for stream in (process.stdin,process.stdout):
                if stream is not None:
                    try: stream.close()
                    except OSError: pass
    return code,reason

def collect(request, adapter, destination, timeout):
    if not adapter.is_absolute() or not adapter.is_file() or adapter.is_symlink():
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
    private_directory(destination)
    trace=destination/(request["id"]+".trace")
    metadata=destination/(request["id"]+".json")
    if trace.exists() or trace.is_symlink() or metadata.exists() or metadata.is_symlink():
        raise ValueError("Refusing to overwrite evidence")
    start=time.monotonic()
    # Adapter is a trusted operator tool, not an isolation boundary. It must create
    # a fresh actual model session and return its real transcript on stdout.
    # A separate temporary working directory prevents accidental relative-path reuse.
    reason=None
    with tempfile.TemporaryDirectory(prefix="ape-eval-") as work, exclusive_file(trace,binary=True) as out:
        payload=json.dumps(request,ensure_ascii=False).encode()
        if os.name=='posix':
            code,reason=capture_posix(adapter,payload,work,out,timeout)
        else:
            # Preserve legacy portability; non-POSIX containment requires an operator sandbox.
            try:
                run=subprocess.run([str(adapter)],input=payload,stdout=out,stderr=subprocess.DEVNULL,cwd=work,timeout=timeout,check=False)
                code=run.returncode
            except (OSError,subprocess.TimeoutExpired):
                code=None;reason='ADAPTER_FAILED_OR_TIMEOUT'
    size=trace.stat().st_size
    result={"status":"TRACE_CAPTURED_UNGRADED" if reason is None and code==0 and 0<size<=MAX_TRACE_BYTES else "BLOCKED",
            "request":request,"adapter_exit":code,"capture_failure":reason,"capture_mode":"POSIX_BOUNDED_PROCESS_GROUP" if os.name=="posix" else "LEGACY_DIRECT_CHILD_TIMEOUT","latency_seconds":time.monotonic()-start,
            "note":"Adapter output captured; independent reviewer must verify actual session identity, isolation, tool calls and rubric. Never a PASS by itself."}
    if 0<size<=MAX_TRACE_BYTES and reason!='TRACE_LIMIT':
        h=hashlib.sha256(trace.read_bytes()).hexdigest()
        result["trace"]={"path":trace.name,"sha256":h}
        checked_file(destination,result["trace"])
    with exclusive_file(metadata) as f:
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
