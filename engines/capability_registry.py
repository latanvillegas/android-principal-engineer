"""Optional external capability registry and bounded, read-only upstream checks.
No skill installation, execution, source copying, credentials or production writes.
"""
import datetime as dt
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from . import skill_discovery as discovery, universal_discovery as universal

ROOT_DOMAINS = frozenset(["architecture","development","performance","testing","security","build-release","data-network","resource-discovery","cross-platform","ui-ux","branding","product"])
KINDS = frozenset(("skill-library", "catalog", "examples", "framework", "service", "tool", "research"))
SHA = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}")
MAX_STATE = 1024 * 1024

def checked_registry(data):
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("sources"), list):
        raise ValueError("Invalid external capability registry")
    sources = data["sources"]
    if not 1 <= len(sources) <= 250:
        raise ValueError("Registry size outside budget")
    ids, origins = set(), set()
    for row in sources:
        if not isinstance(row, dict):
            raise ValueError("Invalid source")
        sid, provider, repo = row.get("id"), row.get("provider"), row.get("repository")
        if (not isinstance(sid, str) or not ID.fullmatch(sid) or sid in ids
                or provider not in ("github", "gitee") or not isinstance(repo, str)
                or not REPO.fullmatch(repo) or any(p in (".", "..") for p in repo.split("/"))):
            raise ValueError("Invalid or duplicate source identity")
        origin = (provider, repo.casefold())
        if origin in origins or row.get("url") != "https://" + provider + ".com/" + repo:
            raise ValueError("Invalid or duplicate canonical source")
        domains = row.get("domains")
        if (row.get("kind") not in KINDS or row.get("trust") != "CANDIDATE_ONLY"
                or not isinstance(domains, list) or not domains
                or any(not isinstance(d, str) or d not in ROOT_DOMAINS for d in domains)
                or len(set(domains)) != len(domains)
                or type(row.get("priority")) is not int or not 1 <= row["priority"] <= 4
                or type(row.get("refresh_days")) is not int or not 1 <= row["refresh_days"] <= 30):
            raise ValueError("Invalid source routing or trust metadata")
        for field in ("keywords", "usage"):
            if not isinstance(row.get(field), str) or not 1 <= len(row[field]) <= 500:
                raise ValueError("Invalid source guidance")
        ids.add(sid)
        origins.add(origin)
    return sources

def plan(data, domain, query="", limit=5):
    sources = checked_registry(data)
    if domain not in ROOT_DOMAINS or type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("Invalid domain or limit")
    if not isinstance(query, str) or len(query) > 120 or any(ord(c) < 32 for c in query):
        raise ValueError("Use bounded generic public keywords")
    words = set(re.findall(r"[^\W_]+", query.casefold(), re.UNICODE))
    candidates = []
    for row in sources:
        if domain not in row["domains"]:
            continue
        tokens = set(re.findall(r"[^\W_]+", (row["keywords"] + " " + row["repository"]).casefold(), re.UNICODE))
        overlap = len(words & tokens)
        if words and not overlap:
            continue
        candidates.append((overlap, row))
    candidates.sort(key=lambda x: (-x[0], x[1]["priority"], x[1]["id"]))
    return {"status": "PLAN_ONLY", "domain": domain, "candidates": [r for _, r in candidates[:limit]],
            "partial": len(candidates) > limit, "open_world": True,
            "note": "Relevance hints only. Use the existing resource/skill discovery and immutable inspection routes; no source approval or automatic execution."}

def parse_time(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError("Invalid timestamp")
    out = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if out.tzinfo is None:
        raise ValueError("Timestamp requires timezone")
    return out.astimezone(dt.timezone.utc)

def checked_state(data, rows, now):
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("observations"), dict):
        raise ValueError("Invalid observation state")
    origins = {r["id"]: r["url"] for r in rows}
    out = {}
    for sid, value in data["observations"].items():
        if sid not in origins:
            continue
        if (not isinstance(value, dict) or value.get("url") != origins[sid]
                or not isinstance(value.get("commit"), str) or not SHA.fullmatch(value["commit"])
                or parse_time(value.get("checked_at")) > now):
            raise ValueError("Invalid upstream observation")
        out[sid] = {"url": value["url"], "commit": value["commit"], "checked_at": value["checked_at"]}
    return out

def refresh(data, state, ids, *, now=None, fetch=None, force=False, limit=5):
    rows = checked_registry(data)
    now = now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(now, dt.datetime) or now.tzinfo is None:
        raise ValueError("Expected timezone-aware clock")
    now = now.astimezone(dt.timezone.utc)
    if type(force) is not bool or type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("Invalid refresh budget")
    if not isinstance(ids, list) or not ids or len(ids) > 250 or any(not isinstance(s, str) for s in ids) or len(set(ids)) != len(ids):
        raise ValueError("Select explicit unique source IDs")
    by_id = {r["id"]: r for r in rows}
    if not set(ids) <= set(by_id):
        raise ValueError("Unknown source ID")
    observations = checked_state(state, rows, now)
    fetch = fetch or universal.fetch_json
    results, attempts, stopped = [], 0, set()
    for sid in ids:
        row, previous = by_id[sid], observations.get(sid)
        entry = {"id": sid, "url": row["url"], "previous_commit": previous["commit"] if previous else None}
        if previous and not force and now - parse_time(previous["checked_at"]) < dt.timedelta(days=row["refresh_days"]):
            entry["status"] = "NOT_DUE"
        elif row["provider"] in stopped:
            entry["status"] = "DEFERRED_PROVIDER_STOP"
        elif attempts >= limit:
            entry["status"] = "DEFERRED_BUDGET"
        else:
            attempts += 1
            try:
                if row["provider"] == "gitee":
                    prefix, meta, commit = universal.gitee_revision(row["repository"], fetch)
                else:
                    prefix, meta = discovery.context("github", row["repository"], fetch)
                    branch = meta.get("default_branch")
                    if not isinstance(branch, str) or not 1 <= len(branch) <= 200:
                        raise ValueError("Missing default branch")
                    result = fetch("github", prefix + "/commits/" + quote(branch, safe=""))
                    commit = discovery.sha(result["sha"])
                entry["commit"] = commit
                entry["status"] = ("BASELINE_REVIEW_REQUIRED" if not previous else
                                   "UNCHANGED_METADATA" if previous["commit"] == commit else
                                   "UPDATE_REVIEW_REQUIRED")
                entry["archived"] = bool(meta.get("archived"))
                observations[sid] = {"url": row["url"], "commit": commit, "checked_at": now.isoformat()}
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
                # No retries, alternate credentials, provider switching or raw error disclosure.
                stopped.add(row['provider'])
                entry["status"] = "BLOCKED_PROVIDER"
        results.append(entry)
    return {"status": "METADATA_ONLY", "attempted_sources": attempts, "results": results,
            "state": {"schema": 1, "observations": observations},
            "note": "Observed default-branch Git identity only, not a release, reviewed skill or approval. Failed observations retain the last known metadata. Inspect changed files, actual licenses and dependencies, run authorized checks, then review any proposed activation separately."}
