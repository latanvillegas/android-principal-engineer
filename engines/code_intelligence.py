"""Scoped, offline code intelligence. Relationships are advisory, not compiler resolution."""
import ast
from collections import defaultdict, deque
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import time

from . import bounded_capture, resource_paths, safe_xml

SCHEMA = 1
SUPPORTED = {".py", ".kt", ".kts", ".java", ".xml", ".gradle", ".toml", ".smali"}
SYMBOL = re.compile(r"[\w$]+(?:[.:-][\w$]+)*", re.UNICODE)
RESOURCE = re.compile(r"(?<![\w.])R\.(\w+)\.(\w+)")
XML_RESOURCE = re.compile(r"(?<![\w])@(\+?)([\w]+)/([\w.]+)")
MASK = re.compile(r'//[^\n]*|/\*[\s\S]*?(?:\*/|$)|"""[\s\S]*?(?:"""|$)|"(?:\\.|[^"\\\n])*(?:"|$|\n)|\'(?:\\.|[^\'\\\n])*(?:\'|$|\n)')
DECL = re.compile(r"\b(?:class|interface|object|enum|record|fun|typealias)\s+([\w$]+)")
JAVA_METHOD = re.compile(r"(?m)^\s*(?:(?:public|private|protected|static|final|synchronized|abstract|native)\s+)*(?:[\w$.<>\[\]]+)\s+([\w$]+)\s*\([^;{}\n]*\)\s*(?:\{|throws\b)")
CALL = re.compile(r"\b([\w$]+)\s*\(")
CALL_KEYWORDS = {"if", "for", "while", "when", "switch", "catch", "return", "throw", "super", "this", "synchronized"}
CATALOG = re.compile(r"\blibs(?:\.[\w]+)+")
HASH = re.compile(r"[a-f0-9]{64}")


@dataclass(frozen=True)
class Limits:
    files: int = 128
    file_bytes: int = 256 * 1024
    total_bytes: int = 8 * 1024 * 1024
    records: int = 256
    total_records: int = 4096
    edges: int = 2048
    seconds: int = 5

    def __post_init__(self):
        for name, ceiling in (("files", 512), ("file_bytes", 1024*1024),
                              ("total_bytes", 32*1024*1024), ("records", 512),
                              ("total_records", 8192), ("edges", 8192), ("seconds", 30)):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= ceiling:
                raise ValueError("Invalid code intelligence budget: " + name)


def _path(path):
    if not isinstance(path, str):
        raise ValueError("Expected a relative source path")
    suffix = PurePosixPath(path).suffix.lower()
    # Smali is only admitted here; keep the generic resource-discovery policy unchanged.
    resource_paths.path_value(path[:-6] + ".java" if suffix == ".smali" else path)
    if suffix not in SUPPORTED or any(
        p.lower().startswith((".env", ".ssh", ".gnupg")) or
        re.search(r"(^|[._-])(secret|credentials|password|keystore|private[-_]?key)([._-]|$)", p.lower())
        for p in PurePosixPath(path).parts
    ):
        raise ValueError("Unsupported or sensitive source path")
    return path


def _read(root, path, limit):
    """Read a regular file without following a symlink (POSIX descriptor walk)."""
    parts = PurePosixPath(path).parts
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd:
        raise ValueError("Safe descriptor-relative reads unavailable; use authorized host search")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root, directory_flags)
    try:
        for part in parts[:-1]:
            new = os.open(part, directory_flags, dir_fd=fd)
            os.close(fd)
            fd = new
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        source = os.open(parts[-1], flags, dir_fd=fd)
        try:
            before = os.fstat(source)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
                raise ValueError("Not a bounded regular source file")
            with os.fdopen(source, "rb", closefd=False) as handle:
                raw = handle.read(limit + 1)
            after = os.fstat(source)
            if len(raw) > limit or (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns
            ):
                raise ValueError("Source changed during read or exceeds budget")
            return raw
        finally:
            os.close(source)
    finally:
        os.close(fd)


def _scope(root):
    """Root/worktree identity; Git is optional, no checkout or index update."""
    git = shutil.which("git")
    info = {"root": str(root), "head": None, "worktree": None}
    if git and os.name == "posix":
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_OPTIONAL_LOCKS"] = "0"
        try:
            result = bounded_capture.capture_bytes(
                [git, "rev-parse", "--show-toplevel", "HEAD"], cwd=root, env=env,
                max_bytes=8192, timeout=2).decode("utf-8").splitlines()
            if len(result) == 2 and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", result[1]):
                info.update(worktree=str(Path(result[0]).resolve()), head=result[1])
        except (OSError, ValueError, UnicodeError):
            pass
    return info


def _extract(path, raw, limit):
    suffix = PurePosixPath(path).suffix.lower()
    rows, seen = [], set()
    truncated = False

    def add(kind, symbol, line, origin):
        nonlocal truncated
        if not isinstance(symbol, str) or not 0 < len(symbol) <= 200 or not SYMBOL.fullmatch(symbol):
            return
        key = (kind, symbol, line, origin)
        if key in seen:
            return
        if len(rows) >= limit:
            truncated = True
            return
        seen.add(key)
        rows.append({"kind": kind, "symbol": symbol, "line": line, "origin": origin})

    if suffix == ".py":
        tree = ast.parse(raw.decode("utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                add("definition", node.name, node.lineno, "python-ast")
            elif isinstance(node, ast.Call):
                name = node.func
                if isinstance(name, (ast.Name, ast.Attribute)):
                    add("reference", name.id if isinstance(name, ast.Name) else name.attr,
                        node.lineno, "python-ast")
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    add("reference", alias.name, node.lineno, "python-ast")
    elif suffix == ".xml":
        tree = safe_xml.parse_xml(raw)
        parts = PurePosixPath(path).parts
        if "res" in parts and len(parts) >= 3 and parts[-3] == "res":
            resource_type = parts[-2].split("-")[0]
            if resource_type == "values":
                for elem in tree:
                    kind = elem.get("type") if elem.tag == "item" else elem.tag
                    if kind and elem.get("name"):
                        add("definition", "R." + kind + "." + elem.get("name"), None, "android-xml")
            else:
                add("definition", "R." + resource_type + "." + PurePosixPath(path).stem, None, "android-xml")
        android_name = "{http://schemas.android.com/apk/res/android}name"
        for elem in tree.iter():
            if elem.tag in {"activity", "activity-alias", "application", "service", "receiver", "provider", "fragment"}:
                name = elem.get(android_name)
                if name:
                    add("reference", name.split(".")[-1], None, "android-xml")
            for value in (*elem.attrib.values(), elem.text or "", elem.tail or ""):
                for match in XML_RESOURCE.finditer(value):
                    plus, resource_type, name = match.groups()
                    add("definition" if plus and resource_type == "id" else "reference",
                        "R." + resource_type + "." + name, None, "android-xml")
    elif suffix == ".toml":
        if PurePosixPath(path).name != "libs.versions.toml":
            raise ValueError("Only the Gradle version-catalog convention is supported")
        import tomllib
        catalog = tomllib.loads(raw.decode("utf-8"))
        for section in ("libraries", "plugins", "versions", "bundles"):
            entries = catalog.get(section, {})
            if not isinstance(entries, dict):
                raise ValueError("Invalid version catalog section")
            for alias in entries:
                prefix = "libs." if section == "libraries" else "libs." + section + "."
                add("definition", prefix + re.sub(r"[-_]", ".", alias), None, "gradle-catalog")
    else:
        text = raw.decode("utf-8")
        masked = MASK.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)
        for line, content in enumerate(masked.splitlines(), 1):
            definitions = set()
            for pattern in (DECL, JAVA_METHOD):
                for m in pattern.finditer(content):
                    definitions.add(m.group(1))
                    add("definition", m.group(1), line, "lexical")
            if suffix == ".smali":
                for m in re.finditer(r"(?:\.method\s+[^\n]*?\s+|->)([\w$]+)\(", content):
                    add("definition" if content.lstrip().startswith(".method") else "reference",
                        m.group(1), line, "lexical")
            else:
                for m in CALL.finditer(content):
                    name = m.group(1)
                    if name not in definitions and name not in CALL_KEYWORDS:
                        add("reference", name, line, "lexical")
                for m in RESOURCE.finditer(content):
                    add("reference", m.group(), line, "lexical")
                for m in CATALOG.finditer(content):
                    add("reference", m.group(), line, "lexical")
    return rows, truncated


def _cached(entry, digest, limit):
    if not isinstance(entry, dict) or set(entry) != {"sha256", "rows", "truncated"} or entry["sha256"] != digest:
        return False
    rows = entry["rows"]
    if type(entry["truncated"]) is not bool or not isinstance(rows, list) or len(rows) > limit:
        return False
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"kind", "symbol", "line", "origin"}:
            return False
        if (row["kind"] not in ("definition", "reference") or
            row["origin"] not in ("python-ast", "android-xml", "gradle-catalog", "lexical") or
            not isinstance(row["symbol"], str) or len(row["symbol"]) > 200 or not SYMBOL.fullmatch(row["symbol"]) or
            (row["line"] is not None and (type(row["line"]) is not int or not 1 <= row["line"] <= 1024*1024))):
            return False
    return True


def _resource_root(path):
    parts = PurePosixPath(path).parts
    if "res" in parts:
        return parts[:parts.index("res")]
    for name in ("java", "kotlin", "smali"):
        if name in parts:
            return parts[:parts.index(name)]
    return ()


def scan(root, paths, *, previous=None, limits=None):
    """Scan explicit paths only; reuse trusted prior metadata after byte hashing."""
    limits = limits or Limits()
    if not isinstance(limits, Limits):
        raise ValueError("Expected Limits")
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected source root directory")
    if not isinstance(paths, (list, tuple)) or not paths or len(paths) > limits.files or any(not isinstance(p, str) or len(p) > 500 for p in paths):
        raise ValueError("Provide a bounded, explicit source path list")
    scope = _scope(root)
    state = {"schema": SCHEMA, "scope": scope, "record_limit": limits.records, "files": {}}
    old = {}
    if (isinstance(previous, dict) and previous.get("schema") == SCHEMA and
        previous.get("scope") == scope and previous.get("record_limit") == limits.records and
        isinstance(previous.get("files"), dict)):
        old = previous["files"]
    deadline = time.monotonic() + limits.seconds
    issues, parsed, reused, total, record_count = [], 0, 0, 0, 0
    for path in dict.fromkeys(paths):
        if time.monotonic() >= deadline or total >= limits.total_bytes or record_count >= limits.total_records:
            issues.append({"path": path, "reason": "budget"})
            continue
        try:
            _path(path)
            raw = _read(root, path, min(limits.file_bytes, limits.total_bytes - total))
            total += len(raw)
            digest = hashlib.sha256(raw).hexdigest()
            entry = old.get(path)
            if _cached(entry, digest, limits.records):
                reused += 1
            else:
                rows, truncated = _extract(path, raw, limits.records)
                entry = {"sha256": digest, "rows": rows, "truncated": truncated}
                parsed += 1
            if time.monotonic() >= deadline:
                issues.append({"path": path, "reason": "budget"})
                continue
            if record_count + len(entry["rows"]) > limits.total_records:
                issues.append({"path": path, "reason": "total_record_budget"})
                continue
            state["files"][path] = entry
            record_count += len(entry["rows"])
            if entry["truncated"]:
                issues.append({"path": path, "reason": "record_budget"})
        except (OSError, ValueError, SyntaxError, UnicodeError, RecursionError, ImportError):
            issues.append({"path": path, "reason": "unavailable_or_unsupported"})
    definitions = defaultdict(list)
    for path, entry in state["files"].items():
        for row in entry["rows"]:
            if row["kind"] == "definition":
                definitions[row["symbol"]].append(path)
    edges, unresolved, seen = [], [], set()
    exhausted = False
    for path, entry in state["files"].items():
        for row in entry["rows"]:
            if row["kind"] != "reference":
                continue
            if time.monotonic() >= deadline or len(edges) + len(unresolved) >= limits.edges:
                exhausted = True
                break
            symbol = row["symbol"]
            candidates = set(definitions[symbol])
            if symbol.startswith("R."):
                groups = {_resource_root(p) for p in candidates}
                own = _resource_root(path)
                if own in groups:
                    candidates = {p for p in candidates if _resource_root(p) == own}
                elif len(groups) > 1:
                    candidates = set()
                valid = bool(candidates)
            else:
                valid = len(definitions[symbol]) == 1
            targets = sorted(candidates - {path}) if valid else []
            if not targets:
                if not valid:
                    unresolved.append({"path": path, "symbol": symbol, "line": row["line"]})
                continue
            for target in targets:
                key = (path, target, symbol, row["line"])
                if key in seen:
                    continue
                if len(edges) + len(unresolved) >= limits.edges:
                    exhausted = True
                    break
                seen.add(key)
                edges.append({"source": path, "target": target, "symbol": symbol,
                              "line": row["line"], "origin": row["origin"], "confidence": "heuristic"})
        if exhausted:
            break
    if exhausted:
        issues.append({"path": None, "reason": "relationship_budget"})
    if _scope(root) != scope:
        # Never emit a reusable graph across an observed checkout change.
        return {"status": "STALE", "state": {**state, "files": {}}, "edges": [], "unresolved": [],
                "issues": [{"path": None, "reason": "scope_changed"}], "parsed": parsed,
                "reused": reused, "bytes_read": total}
    return {"status": "PARTIAL" if issues else "SCOPED", "state": state, "edges": edges,
            "unresolved": unresolved, "issues": issues, "parsed": parsed, "reused": reused, "bytes_read": total}


def verify(root, state, paths, *, limits=None):
    """Recheck explicit contributing files, never trust scope or hash alone."""
    limits = limits or Limits()
    root = Path(root).resolve(strict=True)
    if not isinstance(paths, (list, tuple)) or not paths or len(paths) > limits.files:
        raise ValueError("Expected bounded verification paths")
    scope = _scope(root)
    if state.get("schema") != SCHEMA or scope != state.get("scope"):
        return {"status": "STALE", "stale": [], "unchecked": list(paths), "bytes_read": 0}
    deadline = time.monotonic() + limits.seconds
    stale, unchecked, total = [], [], 0
    for path in dict.fromkeys(paths):
        entry = state.get("files", {}).get(path)
        if not entry or time.monotonic() >= deadline or total >= limits.total_bytes:
            unchecked.append(path)
            continue
        try:
            raw = _read(root, _path(path), min(limits.file_bytes, limits.total_bytes-total))
            total += len(raw)
            if hashlib.sha256(raw).hexdigest() != entry.get("sha256"):
                stale.append(path)
            elif time.monotonic() >= deadline:
                unchecked.append(path)
        except FileNotFoundError:
            stale.append(path)
        except (OSError, ValueError):
            unchecked.append(path)
    if _scope(root) != scope:
        return {"status": "STALE", "stale": stale, "unchecked": list(paths), "bytes_read": total}
    return {"status": "STALE" if stale else "UNKNOWN" if unchecked else "CURRENT_AT_CHECK",
            "stale": stale, "unchecked": unchecked, "bytes_read": total}


def impact(report, path, *, depth=2, max_paths=64):
    if type(depth) is not int or not 0 <= depth <= 8 or type(max_paths) is not int or not 1 <= max_paths <= 512:
        raise ValueError("Invalid impact budget")
    if path not in report["state"]["files"]:
        raise ValueError("Impact seed not in current scope")
    reverse = defaultdict(set)
    for edge in report["edges"]:
        reverse[edge["target"]].add(edge["source"])
    seen, queue = {path}, deque([(path, 0)])
    output, truncated = [], False
    while queue:
        target, distance = queue.popleft()
        if distance >= depth:
            truncated |= bool(reverse[target] - seen)
            continue
        for source in sorted(reverse[target] - seen):
            if len(output) >= max_paths:
                truncated = True
                break
            seen.add(source)
            output.append(source)
            queue.append((source, distance + 1))
    return {"paths": output, "truncated": truncated or report["status"] != "SCOPED", "confidence": "heuristic"}


def unseen_ranges(requested, served, current_hash, served_hash):
    """Subtract only spans verified against the same full file fingerprint."""
    def checked(ranges):
        if not isinstance(ranges, (list, tuple)) or len(ranges) > 512:
            raise ValueError("Invalid range budget")
        out = []
        for start, end in ranges:
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= 10_000_000:
                raise ValueError("Invalid line range")
            if out and start <= out[-1][1]:
                raise ValueError("Ranges must be sorted and disjoint")
            out.append((start, end))
        return out
    requested, served = checked(requested), checked(served)
    if not isinstance(current_hash, str) or not HASH.fullmatch(current_hash) or current_hash != served_hash:
        return requested
    output = []
    for start, end in requested:
        for first, last in served:
            if first > end:
                break
            if last < start:
                continue
            if first > start:
                output.append((start, first - 1))
            start = max(start, last + 1)
        if start <= end:
            output.append((start, end))
    return output
