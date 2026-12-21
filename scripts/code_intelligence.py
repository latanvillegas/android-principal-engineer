#!/usr/bin/env python3
"""Offline adaptive code intelligence for explicitly selected source files."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engines import code_intelligence as ci

MAX_STATE = 8 * 1024 * 1024


def state_path(value, source_root):
    path = Path(value).expanduser().absolute()
    parent = path.parent.resolve(strict=True)
    if path.parent != parent or path.is_symlink() or not parent.is_dir():
        raise ValueError("Use a real private cache directory")
    if any(path.is_relative_to(root) for root in (source_root, ROOT.resolve())):
        raise ValueError("Cache must remain outside source and skill trees")
    if os.name != "posix" or parent.stat().st_uid != os.getuid() or parent.stat().st_mode & 0o077:
        raise ValueError("Cache directory must be private to the current user (0700)")
    return path


def load_state(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Expected trusted private regular state (0600)")
    return json.loads(ci._read(path.parent, path.name, MAX_STATE))


def save_state(path, state):
    raw = json.dumps(state, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_STATE:
        raise ValueError("State exceeds storage budget")
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    created = False
    try:
        out = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                      0o600, dir_fd=fd)
        created = True
        with os.fdopen(out, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        if created:
            os.unlink(path.name, dir_fd=fd)
        raise
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--path", action="append", required=True, help="Explicit relative source path; repeat")
    parser.add_argument("--query", help="Bounded symbol substring")
    parser.add_argument("--impact", help="Reverse file relationships from selected path")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--previous", type=Path, help="Trusted local state from a prior invocation")
    parser.add_argument("--save-state", type=Path, help="Create new private state outside source and skill")
    parser.add_argument("--max-files", type=int, default=128)
    parser.add_argument("--max-file-bytes", type=int, default=256*1024)
    parser.add_argument("--max-total-bytes", type=int, default=8*1024*1024)
    parser.add_argument("--max-records", type=int, default=256)
    parser.add_argument("--max-total-records", type=int, default=4096)
    parser.add_argument("--max-edges", type=int, default=2048)
    parser.add_argument("--seconds", type=int, default=5)
    parser.add_argument("--verify-answer", action="store_true", help="Rehash all contributing files before returning")
    parser.add_argument("--span-path", help="Selected source for content-aware line span dedup")
    parser.add_argument("--span", action="append", default=[], help="Requested inclusive START:END range")
    parser.add_argument("--served", action="append", default=[], help="Prior inclusive START:END range")
    parser.add_argument("--served-sha256", help="Full SHA256 of previously served source")
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        scope = ci._scope(root)
        if scope["worktree"] and Path(scope["worktree"]) != root:
            raise ValueError("Select the Git worktree root, not a subdirectory")
        previous = load_state(state_path(args.previous, root)) if args.previous else None
        target = state_path(args.save_state, root) if args.save_state else None
        if target and target.exists():
            raise FileExistsError("Choose a fresh state filename")
        if args.query is not None and (not args.query.strip() or len(args.query) > 120 or any(ord(c) < 32 for c in args.query)):
            raise ValueError("Invalid query")
        limits = ci.Limits(files=args.max_files, file_bytes=args.max_file_bytes,
                           total_bytes=args.max_total_bytes, records=args.max_records,
                           total_records=args.max_total_records, edges=args.max_edges, seconds=args.seconds)
        report = ci.scan(root, args.path, previous=previous, limits=limits)
        state = report.pop("state")
        if args.verify_answer and state["files"]:
            verified = ci.verify(root, state, list(state["files"]), limits=limits)
            report["freshness"] = verified
            if verified["status"] != "CURRENT_AT_CHECK":
                report["status"] = "STALE" if verified["status"] == "STALE" else "PARTIAL"
                report["edges"], report["unresolved"] = [], []
                state["files"] = {}
        if args.span_path or args.span or args.served or args.served_sha256:
            if not args.span_path or not args.span or args.span_path not in state["files"]:
                raise ValueError("Select a scanned file and explicit requested spans")
            def ranges(items):
                return [tuple(int(v) for v in item.split(":")) for item in items]
            verified = ci.verify(root, state, [args.span_path], limits=limits)
            current = state["files"][args.span_path]["sha256"] if verified["status"] == "CURRENT_AT_CHECK" else None
            report["unseen_ranges"] = ci.unseen_ranges(ranges(args.span), ranges(args.served), current, args.served_sha256)
            report["span_freshness"] = verified["status"]
        if args.impact:
            report["impact"] = ci.impact({**report, "state": state}, args.impact, depth=args.depth)
        if args.query is not None:
            matches = []
            query = args.query.casefold()
            for path, entry in state["files"].items():
                for row in entry["rows"]:
                    if query in row["symbol"].casefold() and len(matches) < 51:
                        matches.append({"path": path, **row})
            report["matches"] = matches[:50]
            report["matches_truncated"] = len(matches) > 50
        report["scope"] = state["scope"]
        report["files"] = [{"path": path, "sha256": entry["sha256"]} for path, entry in state["files"].items()]
        report["note"] = "Explicit scope only. Verify critical relationships in current source; absence is not proof."
        if target and report["status"] != "STALE":
            save_state(target, state)
            report["state_saved"] = True
        print(json.dumps(report, ensure_ascii=True, separators=(",", ":")))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.exit(1, "Code intelligence blocked: " + type(exc).__name__ + "\n")


if __name__ == "__main__":
    main()
