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
    def test_codeberg_direct_source_and_hash(self):
        raw = b"# Documentation\n"
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        commit, tree = "a" * 40, "b" * 40
        calls = []

        def fetch(provider, route):
            self.assertEqual(provider, "codeberg")
            calls.append(route)
            if "/git/commits/" in route:
                return {"sha": commit, "commit": {"tree": {"sha": tree}}}
            if "/git/trees/" in route:
                return {"sha": tree, "truncated": False, "tree": [
                    {"path": "README.md", "type": "blob", "mode": "100644", "sha": blob}
                ]}
            if "/contents/" in route:
                self.assertIn("ref=" + commit, route)
                return {"path": "README.md", "type": "file", "sha": blob,
                        "size": len(raw), "encoding": "base64",
                        "content": base64.b64encode(raw).decode()}
            self.assertEqual(route, "repos/Codeberg/Documentation")
            return {"full_name": "Codeberg/Documentation", "private": False, "default_branch": "main"}

        with patch.object(probe.u, "fetch_json", side_effect=fetch):
            result = probe.verify("codeberg")
        self.assertEqual(result["status"], "VERIFIED_DIRECT_SOURCE")
        self.assertEqual(result["checks"]["search"]["status"], "NOT_RUN")
        self.assertEqual(result["checks"]["content"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["checks"]["transport"]["mode"], "ANONYMOUS_PUBLIC_HTTP")
        self.assertEqual(len(calls), 4)
        self.assertFalse(any("search" in route for route in calls))

    def test_rate_limit_stops_without_retry_or_fallback(self):
        error = HTTPError("https://codeberg.org/api/v1/repos/Codeberg/Documentation",
                          429, "rate limit", {"Retry-After": "60"}, None)
        with patch.object(probe.u, "fetch_json", side_effect=error) as fetch:
            result = probe.verify("codeberg")
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["failure"]["category"], "RATE_LIMIT")
        self.assertEqual(result["failure"]["retry-after"], 60)
        self.assertEqual(result["failure"]["action"], "STOP_NO_RETRY")
        fetch.assert_called_once_with("codeberg", "repos/Codeberg/Documentation")
