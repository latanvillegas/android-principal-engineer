#!/usr/bin/env python3
"""Require a real Gradle scan URL in trusted build output; never publish or fetch."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re

def inspect(log, commit, run_id):
    if not re.fullmatch(r"[a-f0-9]{40}",commit) or not re.fullmatch(r"[0-9]+",run_id):
        raise ValueError("Exact CI identity required")
    if len(log)>16_000_000:
        raise ValueError("Scan log exceeds evidence limit")
    urls=set(re.findall(r"https://scans\.gradle\.com/s/[a-z0-9]+(?=\s|$)",log))
    if len(urls)!=1 or not re.search(r"(?m)^BUILD SUCCESSFUL(?: in .*)?\s*$",log):
        raise ValueError("Expected successful Gradle invocation and one scan URL")
    return {"status":"PUBLICATION_REPORTED_BY_GRADLE","commit":commit,"run_id":run_id,
            "scan_url":next(iter(urls)),"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "log_sha256":hashlib.sha256(log.encode()).hexdigest(),
            "note":"Review actual trusted run log and open scan separately; URL text is not independent service verification."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("log",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        with a.log.open("rb") as stream: raw=stream.read(16_000_001)
        result=inspect(raw.decode("utf-8"),os.environ.get("GITHUB_SHA",""),os.environ.get("GITHUB_RUN_ID",""))
        with a.output.open("x",encoding="utf-8") as stream: json.dump(result,stream,indent=2)
        print("Public scan URL reported; review the authorized evidence artifact.")
    except (ValueError,OSError,UnicodeError):
        p.exit(1,"Public Build Scan evidence incomplete; no pass claimed.\n")
if __name__=="__main__":
    main()
