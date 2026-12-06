"""Deterministic planning and date classification; not a search or truth oracle."""
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urlsplit

UTC = timezone.utc
WINDOWS = (1, 7, 30, 90, 365)
KINDS = {"news", "release", "security", "compatibility", "current", "research", "routine"}

def timestamp(value):
    if not isinstance(value, str) or not value or len(value) > 64:
        raise ValueError("Expected ISO-8601 timestamp with timezone")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timezone required")
    return result.astimezone(UTC)

def classify(record, now, days=7):
    """Classify reported dates only; never certify a source or its content."""
    if not isinstance(record, dict) or not isinstance(now, datetime) or now.tzinfo is None:
        raise ValueError("Expected record and timezone-aware clock")
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError("Window must be 1..365 days")
    now = now.astimezone(UTC)
    fields = ("event_at", "published_at", "updated_at", "checked_at")
    dates = {key: timestamp(record[key]) for key in fields if record.get(key) is not None}
    basis = dates.get("event_at") or dates.get("published_at")
    reasons = []
    if any(value > now for value in dates.values()):
        reasons.append("FUTURE_DATE")
    if "updated_at" in dates and "published_at" in dates and dates["updated_at"] < dates["published_at"]:
        reasons.append("UPDATE_BEFORE_PUBLICATION")
    if "checked_at" in dates and any(value > dates["checked_at"] for key, value in dates.items() if key != "checked_at"):
        reasons.append("SOURCE_DATE_AFTER_RETRIEVAL")
    # Announcements about future events are not proof that the event occurred.
    if basis is None:
        reasons.append("MISSING_EVENT_AND_PUBLICATION_DATE")
    if "checked_at" not in dates:
        reasons.append("MISSING_RETRIEVAL_DATE")
    age = (now - basis).total_seconds() / 86400 if basis else None
    freshness = "UNKNOWN" if reasons else ("RECENT" if age <= days else "HISTORICAL")
    cached = dates.get("checked_at")
    return {"status": "METADATA_ONLY", "freshness": freshness,
            "basis": "event_at" if "event_at" in dates else "published_at" if basis else None,
            "age_days": round(age, 6) if age is not None else None,
            "revalidate": bool(reasons or cached is None or now - cached > timedelta(days=1)),
            "reasons": reasons, "as_of": now.isoformat(), "window_days": days}

def plan(data, now):
    """Accept task-derived public queries in any language; do not execute them."""
    if not isinstance(data, dict) or not isinstance(now, datetime) or now.tzinfo is None:
        raise ValueError("Expected plan object and timezone-aware clock")
    kind = data.get("kind")
    if kind not in KINDS:
        raise ValueError("Unknown research kind")
    explicit = data.get("explicit_research", False)
    if type(explicit) is not bool:
        raise ValueError("explicit_research must be boolean")
    required = explicit or kind != "routine"
    queries = data.get("queries", [])
    if not isinstance(queries, list) or len(queries) > 12 or (required and not queries):
        raise ValueError("Supply 1..12 task-derived public queries for research")
    rows = []
    seen = set()
    for row in queries:
        if not isinstance(row, dict):
            raise ValueError("Invalid query")
        language, query = row.get("language"), row.get("query")
        if not isinstance(language, str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", language):
            raise ValueError("Expected language tag")
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 300 or any(ord(c) < 32 for c in query):
            raise ValueError("Invalid public query")
        key = (language.lower(), query.strip())
        if key not in seen:
            seen.add(key)
            rows.append({"language": language, "query": query.strip()})
    windows = [1, 7, 30] if kind == "news" else [7, 30, 90] if kind in {"release", "security", "current"} else [30, 90]
    clock = now.astimezone(UTC)
    return {"status": "PLAN_ONLY", "required": required, "kind": kind,
            "as_of": clock.isoformat(), "queries": rows if required else [],
            "windows": [{"days": d, "since": (clock - timedelta(days=d)).isoformat()} for d in windows] if required else [],
            "scope": "open_world", "provider": None,
            "note": "Use authorized live host tools. Queries must be public; no search, translation or verification executed."}

def source_metadata(record, now, days=7):
    if not isinstance(record, dict):
        raise ValueError("Expected source record")
    url = record.get("url")
    if not isinstance(url, str) or len(url) > 2048 or any(c.isspace() or ord(c) < 32 for c in url) or "\\" in url:
        raise ValueError("Invalid source URL")
    p = urlsplit(url)
    if p.scheme not in ("https", "http") or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError("Expected public HTTP(S) source reference")
    for field in ("publisher", "language", "claim", "locator"):
        if not isinstance(record.get(field), str) or not record[field].strip() or len(record[field]) > 4000:
            raise ValueError("Missing or invalid " + field)
    # No network access; URL and caller-provided metadata are not attestations.
    return {"source": {k: record[k] for k in ("url", "publisher", "language", "claim", "locator", "event_at", "published_at", "updated_at", "checked_at", "version") if k in record},
            **classify(record, now, days)}
