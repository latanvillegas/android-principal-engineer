#!/usr/bin/env python3
"""Task-scoped registry routing and explicit upstream metadata refresh."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engines import capability_registry as capabilities

def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > capabilities.MAX_STATE:
        raise ValueError("Expected a bounded regular JSON file")
    return json.loads(path.read_text(encoding="utf-8"))

def refresh_state(path, registry, ids, force, limit):
    path = path.expanduser().absolute()
    if path.is_symlink() or path.resolve().is_relative_to(ROOT.resolve()) or not path.parent.is_dir():
        raise ValueError("Use an explicit trusted state path outside the skill directory")
    if path.exists() and not path.is_file():
        raise ValueError("State must be a regular file")
    lock = path.with_name(path.name + ".lock")
    lock.mkdir()  # Exclusive reservation; investigate a stale lock, never remove another process's lock.
    stage = None
    try:
        state = read(path) if path.exists() else {"schema": 1, "observations": {}}
        report = capabilities.refresh(registry, state, ids, force=force, limit=limit)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            stage = Path(handle.name)
            json.dump(report.pop("state"), handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(stage, path)
        return report
    finally:
        if stage is not None:
            stage.unlink(missing_ok=True)
        lock.rmdir()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    plan = commands.add_parser("plan")
    plan.add_argument("domain", choices=sorted(capabilities.ROOT_DOMAINS))
    plan.add_argument("--query", default="")
    plan.add_argument("--limit", type=int, default=5)
    refresh = commands.add_parser("refresh")
    refresh.add_argument("--state", type=Path, required=True)
    refresh.add_argument("--source", action="append", required=True)
    refresh.add_argument("--limit", type=int, default=5)
    refresh.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        registry = read(ROOT / "references/external-capabilities.json")
        if args.command == "list":
            result = {"status": "CANDIDATES_ONLY", "sources": capabilities.checked_registry(registry)}
        elif args.command == "plan":
            result = capabilities.plan(registry, args.domain, args.query, args.limit)
        else:
            result = refresh_state(args.state, registry, args.source, args.force, args.limit)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, "Capability operation blocked: " + type(exc).__name__ + "\n")

if __name__ == "__main__":
    main()
