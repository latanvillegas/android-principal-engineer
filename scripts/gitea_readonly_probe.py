#!/usr/bin/env python3
"""Explicit, bounded Gitea read-only diagnostic transport; not a general API client."""
import json
import re
from urllib.parse import parse_qsl, unquote, urlsplit
from urllib.request import Request, ProxyHandler, build_opener
from engines.skill_discovery import NoRedirect, MAX_BYTES

BASE = "https://gitea.com/api/v1/"
REPO = "repos/gitea/tea"

def validate_token(token):
    if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9._~-]{16,512}",token):
        raise ValueError("Missing or invalid authorized Gitea read-only token")
    return token

def validate_route(provider, route):
    if provider!="gitea" or not isinstance(route,str) or len(route)>4096:
        raise ValueError("Authenticated diagnostic limited to Gitea")
    parsed=urlsplit(route)
    path=unquote(parsed.path)
    if (parsed.scheme or parsed.netloc or parsed.fragment or path.startswith("/")
            or "\\" in path or "//" in path or any(c.isspace() or ord(c)<32 for c in path)
            or any(part in (".","..") for part in path.split("/"))
            or unquote(path)!=path):
        raise ValueError("Invalid fixed diagnostic route")
    if not (path=="repos/search" or path==REPO or
            any(path.startswith(REPO+suffix) for suffix in ("/git/commits/","/git/trees/","/contents/"))):
        raise ValueError("Gitea diagnostic route outside pinned public repository")
    allowed={"repos/search":{"q","limit","page","private","is_private","archived","mode","sort","order"},
             REPO:set()}
    if path.startswith(REPO+"/git/commits/"): keys={"stat","verification","files"}
    elif path.startswith(REPO+"/git/trees/"): keys={"recursive","page","per_page"}
    elif path.startswith(REPO+"/contents/"): keys={"ref"}
    else: keys=allowed.get(path,set())
    params=parse_qsl(parsed.query,keep_blank_values=True,strict_parsing=True,max_num_fields=12)
    values=dict(params)
    if len(values)!=len(params) or not set(values)<=keys:
        raise ValueError("Unexpected Gitea diagnostic query")
    if path=="repos/search" and (values.get("q")!="tea" or values.get("private")!="false"
                                  or values.get("is_private")!="false"):
        raise ValueError("Authenticated search must be the fixed public probe")
    return route

def fetch_json(provider, route, token):
    validate_token(token)
    validate_route(provider,route)
    request=Request(BASE+route,headers={"Accept":"application/json",
        "User-Agent":"android-principal-engineer-readonly-diagnostic",
        "Authorization":"token "+token},method="GET")
    # Deliberately direct TLS, no inherited HTTP proxy, no cookie jar, no redirects.
    with build_opener(ProxyHandler({}),NoRedirect()).open(request,timeout=15) as response:
        if response.geturl()!=request.full_url:
            raise ValueError("Unexpected Gitea response URL")
        raw=response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("Response exceeds byte budget")
    return json.loads(raw)
