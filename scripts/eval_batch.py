#!/usr/bin/env python3
"""Execute a bounded, explicitly authorized subset of an exact evaluation matrix.

Operator provides a reviewed executable adapter and separate fresh sessions.
No automatic login, installation, billing, grade, or provider choice.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time
from eval_matrix import matrix
from eval_sessions import collect, private_directory, exclusive_file, MAX_TRACE_BYTES
from release_readiness import BASELINE, RUNTIMES

def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def run_batch(commit,runtime,version_arm,adapter,adapter_sha,destination,max_sessions,timeout,wall_seconds,seed=42):
    if os.name!="posix":
        raise ValueError("Bounded batch capture requires a POSIX host; use reviewed isolated adapter on other hosts")
    if runtime not in RUNTIMES or version_arm not in ("previous","candidate"):
        raise ValueError("Unknown runtime/version arm")
    if not adapter.is_absolute() or not adapter.is_file() or adapter.is_symlink() or not os.access(adapter,os.X_OK):
        raise ValueError("Reviewed absolute executable adapter required")
    if not re.fullmatch(r"[a-f0-9]{64}",adapter_sha):
        raise ValueError("Reviewed adapter SHA-256 required")
    if type(max_sessions) is not int or not 1<=max_sessions<=100 or type(timeout) is not int or not 1<=timeout<=1800 or type(wall_seconds) is not int or not 1<=wall_seconds<=86400:
        raise ValueError("Explicit bounded session, per-session timeout and wall budget required")
    private_directory(destination)
    plan=matrix(commit,seed=seed)
    requests=[row["request"] for row in plan["requests"] if row["runtime_id"]==runtime and row["version_arm"]==version_arm]
    # A version/runtime-specific directory prevents overwriting another arm's evidence.
    folder=destination/runtime/version_arm/(BASELINE if version_arm=="previous" else commit)
    for ancestor in (destination/runtime,destination/runtime/version_arm,folder):
        ancestor.mkdir(mode=0o700,exist_ok=True)
        private_directory(ancestor)
    started=time.monotonic()
    identity={'runtime_id':runtime,'version_arm':version_arm,'candidate_commit':commit,'suite_sha256':plan['suite_sha256'],'adapter_sha256':adapter_sha,'seed':seed,'timeout':timeout}
    state=folder/'batch-identity.json'
    # Check the adapter itself before binding any new batch. No session is launched on mismatch.
    adapter_matches=file_sha(adapter)==adapter_sha
    if adapter_matches:
        if state.is_symlink(): raise ValueError('Unsafe batch identity')
        if state.exists():
            if not state.is_file() or state.stat().st_size>8192 or json.loads(state.read_text(encoding='utf-8'))!=identity:
                raise ValueError('Batch identity changed; retain previous evidence separately')
        else:
            if any(folder.iterdir()): raise ValueError('Cannot bind existing untracked evidence')
            with exclusive_file(state) as stream: json.dump(identity,stream,sort_keys=True)
    results=[]
    existing=0
    stop_reason=None
    for req in requests:
        if not adapter_matches:
            stop_reason='ADAPTER_CHANGED'; break
        if len(results)>=max_sessions:
            stop_reason="SESSION_BUDGET"; break
        remaining=int(wall_seconds-(time.monotonic()-started))
        if remaining<1:
            stop_reason="WALL_BUDGET"; break
        trace=folder/(req["id"]+".trace")
        meta=folder/(req["id"]+".json")
        # Never count prior traces as fresh sessions or silently rerun blocked work.
        if trace.exists() or trace.is_symlink() or meta.exists() or meta.is_symlink():
            if not trace.is_file() or trace.is_symlink() or not meta.is_file() or meta.is_symlink():
                stop_reason="INCOMPLETE_EXISTING_EVIDENCE"; break
            try:
                if not 0<trace.stat().st_size<=MAX_TRACE_BYTES or meta.stat().st_size>65536:
                    stop_reason='INVALID_EXISTING_EVIDENCE'; break
                record=json.loads(meta.read_text(encoding="utf-8"))
                if record.get("request")!=req or record.get("status")!="TRACE_CAPTURED_UNGRADED":
                    stop_reason="BLOCKED_EXISTING_EVIDENCE"; break
                digest=file_sha(trace)
                if record.get("trace",{}).get("sha256")!=digest:
                    stop_reason="CHANGED_EXISTING_EVIDENCE"; break
            except (OSError,ValueError,TypeError):
                stop_reason="INVALID_EXISTING_EVIDENCE"; break
            existing+=1
            continue
        # Verify exact adapter bytes immediately before each authorized invocation.
        if file_sha(adapter)!=adapter_sha:
            stop_reason="ADAPTER_CHANGED"; break
        try:
            result=collect(req,adapter,folder,min(timeout,remaining),expected_adapter_sha=adapter_sha)
        except (ValueError,OSError):
            stop_reason="ADAPTER_OR_COLLECTION_REJECTED"; break
        results.append({"id":req["id"],"status":result["status"],"capture_failure":result.get("capture_failure")})
        if result["status"]!="TRACE_CAPTURED_UNGRADED":
            stop_reason="CAPTURE_BLOCKED"; break
    status="BLOCKED" if stop_reason not in (None,"SESSION_BUDGET","WALL_BUDGET") else "COLLECTION_ONLY"
    return {"status":status,"runtime_id":runtime,"version_arm":version_arm,
            "candidate_commit":commit,"suite_sha256":plan["suite_sha256"],
            "adapter_sha256":adapter_sha,"planned_sessions":len(requests),
            "new_capture_attempts":len(results),"existing_ungraded_captures":existing,
            "new_ungraded_captures":sum(x["status"]=="TRACE_CAPTURED_UNGRADED" for x in results),
            "stop_reason":stop_reason,"results":results,
            "note":"Not a score or proof of model identity. Independently verify actual fresh sessions, permissions and rubric. Wall/session limits are not provider cost or token budgets."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit");p.add_argument("runtime",choices=RUNTIMES);p.add_argument("version_arm",choices=("previous","candidate"))
    p.add_argument("--adapter",required=True,type=Path);p.add_argument("--adapter-sha256",required=True)
    p.add_argument("--destination",required=True,type=Path);p.add_argument("--max-sessions",required=True,type=int)
    p.add_argument("--timeout",type=int,default=300);p.add_argument("--wall-seconds",required=True,type=int)
    p.add_argument("--seed",type=int,default=42);p.add_argument("--authorized-adapter",required=True,action="store_true")
    a=p.parse_args()
    try:
        result=run_batch(a.commit,a.runtime,a.version_arm,a.adapter,a.adapter_sha256,a.destination,a.max_sessions,a.timeout,a.wall_seconds,a.seed)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return int(result["status"]=="BLOCKED")
    except (ValueError,TypeError,OSError,KeyError):
        p.exit(2,"Evaluation batch blocked; inspect private evidence and reviewed adapter configuration.\n")
if __name__=="__main__":
    raise SystemExit(main())
