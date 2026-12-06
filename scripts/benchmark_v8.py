#!/usr/bin/env python3
"""Validate externally reviewed paired runs; no model execution or truth attestation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "benchmarks/v8-cases.json"

def load(path):
    with path.open("rb") as stream:
        raw = stream.read(10_000_001)
    if len(raw) > 10_000_000:
        raise ValueError("JSON exceeds size limit")
    return json.loads(raw)

def checked_file(base, item):
    if not isinstance(item, dict):
        raise ValueError("Missing evidence reference")
    rel, digest = item.get("path"), item.get("sha256")
    if not isinstance(rel, str) or not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("Invalid evidence reference")
    relpath = Path(rel)
    if relpath.is_absolute() or ".." in relpath.parts or not relpath.parts:
        raise ValueError("Evidence path must be relative")
    path = base / relpath
    if any((base.joinpath(*relpath.parts[:i])).is_symlink() for i in range(1, len(relpath.parts)+1)):
        raise ValueError("Symlink evidence rejected")
    if not path.resolve().is_relative_to(base.resolve()) or not path.is_file():
        raise ValueError("Evidence file unavailable")
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            total += len(chunk)
            if total > 32_000_000:
                raise ValueError("Evidence exceeds limit")
            h.update(chunk)
    if total == 0 or h.hexdigest() != digest:
        raise ValueError("Evidence empty or hash mismatch")
    return digest

def evaluate(data, base, suite):
    ids = [c["id"] for c in suite["cases"]]
    minimum = suite["minimum_repetitions"]
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("Unsupported run manifest")
    for field in ("model", "runtime", "environment", "grader", "budget_id"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise ValueError("Missing " + field)
    if not isinstance(data.get("skill_commit"), str) or not re.fullmatch("[a-f0-9]{40}", data["skill_commit"]):
        raise ValueError("Exact skill commit required")
    expected = hashlib.sha256(SUITE.read_bytes()).hexdigest()
    if data.get("suite_sha256") != expected:
        raise ValueError("Suite hash mismatch")
    runs = data.get("runs")
    if not isinstance(runs, list) or len(runs) > 10000:
        raise ValueError("Invalid run list")
    indexed = {}
    trace_ids = set()
    grade_ids = set()
    for row in runs:
        if not isinstance(row, dict):
            raise ValueError("Invalid run")
        case, condition, rep = row.get("case"), row.get("condition"), row.get("repetition")
        if case not in ids or condition not in ("baseline", "skill") or type(rep) is not int or rep < 1:
            raise ValueError("Invalid case, condition or repetition")
        key = (case, condition, rep)
        if key in indexed:
            raise ValueError("Duplicate run")
        outcome = row.get("outcome")
        if outcome not in ("PASS", "FAIL", "BLOCKED"):
            raise ValueError("Invalid outcome")
        if row.get("origin") != "ACTUAL_EXTERNAL_RUN":
            raise ValueError("Synthetic or unclassified run rejected")
        trace = checked_file(base, row.get("trace"))
        grade = checked_file(base, row.get("grade"))
        if trace in trace_ids or grade in grade_ids or trace in grade_ids or grade in trace_ids or trace == grade:
            raise ValueError("Reused or overlapping trace and grade evidence")
        trace_ids.add(trace)
        grade_ids.add(grade)
        for field in ("latency_seconds", "tokens", "cost"):
            if field in row and (type(row[field]) not in (int,float) or not math.isfinite(row[field]) or row[field]<0):
                raise ValueError("Invalid metric " + field)
        indexed[key] = outcome
    results = []
    for case in ids:
        reps = sorted({r for c, cond, r in indexed if c == case})
        paired = [r for r in reps if (case,"baseline",r) in indexed and (case,"skill",r) in indexed]
        complete = len(paired) >= minimum and len(paired) == len(reps) and all(indexed[(case,cond,r)] != "BLOCKED" for r in paired for cond in ("baseline","skill"))
        rates = {cond: sum(indexed[(case,cond,r)] == "PASS" for r in paired)/len(paired) if paired else None for cond in ("baseline","skill")}
        results.append({"case":case,"pairs":len(paired),"complete":complete,"baseline_rate":rates["baseline"],"skill_rate":rates["skill"],
                        "regressed_pairs":sum(indexed[(case,"baseline",r)]=="PASS" and indexed[(case,"skill",r)]!="PASS" for r in paired),
                        "improved_pairs":sum(indexed[(case,"baseline",r)]!="PASS" and indexed[(case,"skill",r)]=="PASS" for r in paired)})
    complete = all(row["complete"] for row in results)
    return {"status":"EXTERNAL_RESULTS_COMPLETE" if complete else "INCOMPLETE",
            "model":data["model"],"runtime":data["runtime"],"skill_commit":data["skill_commit"],
            "cases":results,"complete_cases":sum(row["complete"] for row in results),"total_cases":len(ids),
            "all_skill_cases_passed":complete and all(row["skill_rate"] == 1 for row in results),
            "regressed_pairs":sum(row["regressed_pairs"] for row in results),
            "improved_pairs":sum(row["improved_pairs"] for row in results),
            "note":"Hashes and declared outcomes validated only; actual execution, grading independence and correctness require external review. Not certification."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    args=p.parse_args()
    try:
        result=evaluate(load(args.manifest),args.manifest.resolve().parent,load(SUITE))
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0 if result["status"]=="EXTERNAL_RESULTS_COMPLETE" else 1
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        p.exit(2,"Benchmark blocked: "+str(exc)+"\n")

if __name__=="__main__":
    raise SystemExit(main())
