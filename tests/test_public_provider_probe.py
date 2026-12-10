"""Deterministic coverage of direct public provider routing (no network)."""
import base64
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_live_resources as probe


class PublicProviderProbeTests(unittest.TestCase):
    def test_gitee_direct_source_and_hash(self):
        raw = b"# Documentation\n"
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False).hexdigest()
        commit, tree = "a" * 40, "b" * 40
        calls = []

        def fetch(provider, route):
            self.assertEqual(provider, "gitee")
            calls.append(route)
            if "/commits/" in route:
                return {"sha": commit}
            if "/git/trees/" in route:
                return {"sha": tree, "truncated": False, "tree": [
                    {"path": "README.md", "type": "blob", "mode": "100644", "sha": blob}
                ]}
            if "/contents/" in route:
                self.assertIn("ref=" + commit, route)
                return {"path": "README.md", "type": "file", "sha": blob,
                        "size": len(raw), "encoding": "base64",
                        "content": base64.b64encode(raw).decode()}
            self.assertEqual(route, "repos/jeecg/JeecgBoot")
            return {"full_name": "jeecg/JeecgBoot", "private": False, "public": True, "default_branch": "main"}

        with patch.object(probe.u, "fetch_json", side_effect=fetch):
            result = probe.verify("gitee")
        self.assertEqual(result["status"], "VERIFIED_DIRECT_SOURCE")
        self.assertEqual(result["checks"]["search"]["status"], "NOT_RUN")
        self.assertEqual(result["checks"]["content"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["checks"]["transport"]["mode"], "ANONYMOUS_PUBLIC_HTTP")
        self.assertEqual(len(calls), 4)
        self.assertFalse(any("search" in route for route in calls))

    def test_rate_limit_stops_without_retry_or_fallback(self):
        error = HTTPError("https://gitee.com/api/v5/repos/jeecg/JeecgBoot",
                          429, "rate limit", {"Retry-After": "60"}, None)
        with patch.object(probe.u, "fetch_json", side_effect=error) as fetch:
            result = probe.verify("gitee")
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["failure"]["category"], "RATE_LIMIT")
        self.assertEqual(result["failure"]["retry-after"], 60)
        self.assertEqual(result["failure"]["action"], "STOP_NO_RETRY")
        fetch.assert_called_once_with("gitee", "repos/jeecg/JeecgBoot")

    def test_public_timeout_is_explicit_and_not_retried(self):
        with patch.object(probe.u, "build_opener") as build:
            build.return_value.open.side_effect = TimeoutError()
            result = probe.verify("gitee")
        self.assertEqual(result["failure"]["category"], "NETWORK_TIMEOUT")
        self.assertEqual(result["failure"]["action"], "STOP_NO_RETRY")
        self.assertEqual(result["checks"]["transport"]["timeout_seconds"], 15)
        build.return_value.open.assert_called_once()
        self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 15)

    def test_removed_provider_cannot_be_probed(self):
        self.assertNotIn("codeberg", probe.PROBES)
        with patch.object(probe.u, "fetch_json") as fetch:
            with self.assertRaises(KeyError):
                probe.verify("codeberg")
            fetch.assert_not_called()

    def test_github_auth_scope_and_no_fallback(self):
        from github_readonly_probe import validate_route
        from urllib.parse import urlencode
        query = "search/repositories?" + urlencode({"q":"chrisbanes is:public archived:false","per_page":5,"sort":"updated","order":"desc"})
        self.assertEqual(validate_route("github", query), query)
        for provider, route in [("gitee", query), ("github", "repos/private/repo"), ("github", "repos/chrisbanes/skills/contents/../secret"), ("github", "https://evil.example/"), ("github", query + "&q=private")]:
            with self.subTest(route=route), self.assertRaises(ValueError):
                validate_route(provider, route)
        token = "unit-test-fixture-token"
        error = HTTPError("https://api.github.com/search/repositories", 403, "limit", {"X-RateLimit-Remaining":"0"}, None)
        with patch.object(probe.github_auth, "fetch_json", side_effect=error) as fetch, patch.object(probe.u,"fetch_json") as anonymous:
            row = probe.verify("github",github_token=token)
            fetch.assert_called_once()
            anonymous.assert_not_called()
        self.assertEqual(row["failure"]["category"], "RATE_LIMIT")
        self.assertEqual(row["checks"]["transport"]["mode"], "AUTHENTICATED_PUBLIC_GITHUB")
        self.assertNotIn(token, str(row))
        with patch.object(probe.u,"fetch_json") as anonymous:
            row = probe.verify("gitee",github_token=token)
            self.assertEqual(row["status"],"UNVERIFIED")
            anonymous.assert_not_called()

    def test_github_auth_request_fixed_host_and_get(self):
        import github_readonly_probe as g
        with patch.object(g,"build_opener") as build:
            response=build.return_value.open.return_value.__enter__.return_value
            response.geturl.return_value="https://api.github.com/repos/chrisbanes/skills"
            response.read.return_value=b'{"private":false}'
            self.assertEqual(g.fetch_json("github",g.REPO,"unit-test-fixture-token"),{"private":False})
            req=build.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,"https://api.github.com/repos/chrisbanes/skills")
            self.assertEqual(req.get_method(),"GET")
            self.assertEqual(req.get_header("Authorization"),"Bearer unit-test-fixture-token")
