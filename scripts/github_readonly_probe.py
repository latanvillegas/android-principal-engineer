"""Explicit GitHub Actions read-only diagnostic; fixed public routes, no credential fallback."""
import json
import re
from urllib.parse import parse_qsl, unquote, urlsplit
from urllib.request import Request, ProxyHandler, build_opener
from engines.skill_discovery import NoRedirect, MAX_BYTES, sha
from engines.resource_paths import path_value

BASE = "https://api.github.com/"
REPO = "repos/chrisbanes/skills"

def validate_token(token):
    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9._~-]{16,512}", token):
        raise ValueError("Missing or invalid GitHub Actions read-only token")
    return token

def validate_route(provider, route):
    if provider != "github" or not isinstance(route, str) or len(route) > 4096:
        raise ValueError("Authenticated diagnostic limited to GitHub")
    parsed = urlsplit(route)
    path = unquote(parsed.path)
    if (parsed.scheme or parsed.netloc or parsed.fragment or path.startswith("/")
            or "\\" in path or "//" in path or unquote(path) != path
            or any(c.isspace() or ord(c) < 32 for c in path)
            or any(part in (".", "..") for part in path.split("/"))):
        raise ValueError("Invalid fixed diagnostic route")
    params = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True, max_num_fields=8)
    values = dict(params)
    if len(values) != len(params):
        raise ValueError("Duplicate diagnostic query parameter")
    if path == "search/repositories":
        if values != {"q": "chrisbanes is:public archived:false", "per_page": "5", "sort": "updated", "order": "desc"}:
            raise ValueError("Only fixed public repository search is allowed")
    elif path == REPO:
        if values:
            raise ValueError("Unexpected repository query")
    elif path.startswith(REPO + "/commits/"):
        branch = path[len(REPO + "/commits/"):]
        if values or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}(?:/[A-Za-z0-9_.-]{1,200})*", branch):
            raise ValueError("Invalid diagnostic branch")
    elif path.startswith(REPO + "/git/trees/"):
        sha(path[len(REPO + "/git/trees/"):])
        if values != {"recursive": "1"}:
            raise ValueError("Unexpected tree query")
    elif path.startswith(REPO + "/contents/"):
        path_value(path[len(REPO + "/contents/"):])
        if set(values) != {"ref"}:
            raise ValueError("Immutable content reference required")
        sha(values["ref"])
    else:
        raise ValueError("Diagnostic route outside fixed public repository")
    return route

def fetch_json(provider, route, token):
    validate_token(token)
    validate_route(provider, route)
    request = Request(BASE + route, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "android-principal-engineer-readonly-diagnostic",
        "Authorization": "Bearer " + token}, method="GET")
    # No inherited proxy, redirects, cookies or alternate hosts.
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=15) as response:
        if response.geturl() != request.full_url:
            raise ValueError("Unexpected GitHub response URL")
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Response exceeds byte budget")
    return json.loads(raw)
