#!/usr/bin/env python3
"""Plan authorized research or classify supplied source dates; no network calls."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.knowledge_awareness import plan, source_metadata, timestamp
from engines.claim_resolution import resolve

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "classify", "resolve"))
    parser.add_argument("input", type=Path)
    parser.add_argument("--as-of", help="Explicit timezone-aware clock for replay; default current UTC")
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    try:
        with args.input.open("rb") as stream:
            raw = stream.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Input exceeds limit")
        data = json.loads(raw)
        now = timestamp(args.as_of) if args.as_of else datetime.now(timezone.utc)
        result = plan(data, now) if args.command == "plan" else resolve(data, now, args.days) if args.command == "resolve" else source_metadata(data, now, args.days)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        parser.exit(2, "Knowledge operation blocked: " + str(exc) + "\n")

if __name__ == "__main__":
    raise SystemExit(main())
