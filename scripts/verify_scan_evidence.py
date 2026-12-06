#!/usr/bin/env python3
"""Require a Gradle scan URL in trusted single-build output; never publish or fetch."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re

MAX_BYTES = 16_000_000
SCAN_URL = re.compile(r"https://(?:gradle\.com|scans\.gradle\.com)/s/[a-z0-9]{1,128}")
GITHUB_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z ")
SGR = re.compile(r"\x1b\[[0-9;]*m")
SUCCESS = re.compile(r"BUILD SUCCESSFUL(?: in .+)?")
FAILURE = re.compile(r"BUILD FAILED(?: in .+)?")

def inspect(log, commit, run_id, *, github_step_log=False):
    if not re.fullmatch(r"[a-f0-9]{40}",commit) or not re.fullmatch(r"[0-9]+",run_id):
        raise ValueError("Exact CI identity required")
    raw = log.encode("utf-8")
    if len(raw)>MAX_BYTES:
        raise ValueError("Scan log exceeds evidence limit")
    # A saved GitHub step excerpt has timestamp prefixes; do not treat an
    # arbitrary multi-step workflow transcript as a single build invocation.
    lines = []
    for line in log.splitlines():
        if github_step_log:
            line = GITHUB_TIMESTAMP.sub("",line,count=1)
        lines.append(SGR.sub("",line).strip())
    urls = {line for line in lines if SCAN_URL.fullmatch(line)}
    if (len(urls)!=1 or sum(bool(SUCCESS.fullmatch(line)) for line in lines)!=1
            or any(FAILURE.fullmatch(line) for line in lines)):
        raise ValueError("Expected one successful Gradle invocation and one unambiguous official scan URL")
    return {"status":"PUBLICATION_REPORTED_BY_GRADLE","commit":commit,"run_id":run_id,
            "scan_url":next(iter(urls)),"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "log_sha256":hashlib.sha256(raw).hexdigest(),
            "log_format":"GITHUB_SINGLE_STEP_EXCERPT" if github_step_log else "GRADLE_OUTPUT",
            "note":"Hash identifies supplied log bytes only. Review trusted source run and service separately; no independent service or new-commit build verification."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("log",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--github-step-log",action="store_true",
                   help="Replay a trusted excerpt of one existing GitHub build step, never a combined job log")
    a=p.parse_args()
    try:
        with a.log.open("rb") as stream: raw=stream.read(MAX_BYTES+1)
        result=inspect(raw.decode("utf-8"),os.environ.get("GITHUB_SHA",""),os.environ.get("GITHUB_RUN_ID",""),
                       github_step_log=a.github_step_log)
        with a.output.open("x",encoding="utf-8") as stream: json.dump(result,stream,indent=2)
        print("Public scan URL reported; review the authorized evidence artifact.")
    except (ValueError,OSError,UnicodeError):
        p.exit(1,"Public Build Scan evidence incomplete; no pass claimed.\n")
if __name__=="__main__":
    main()
