import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

from engines import capability_registry as c

ROOT = Path(__file__).resolve().parents[1]
NOW = dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc)
A, B = "a" * 40, "b" * 40

class ExternalCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "references/external-capabilities.json").read_text())
        self.empty = {"schema": 1, "observations": {}}

    def fetch(self, sha):
        def f(provider, path):
            self.assertEqual(provider, "github")
            if "/commits/" in path:
                return {"sha": sha}
            return {"visibility": "public", "private": False, "full_name": path.removeprefix("repos/"), "default_branch": "main"}
        return f

    def test_registry_and_no_new_discoverable_skill(self):
        sources = c.checked_registry(self.data)
        self.assertEqual(len(sources), 45)
        self.assertEqual(len(list((ROOT / "skills").glob("*/SKILL.md"))), 13)
        self.assertEqual(len(list((ROOT / "agents").glob("*.md"))), 25)
        for key in ("android-official", "skillspector", "insightpro", "ruoyi", "harmony", "uiux-pro", "jeecg", "gamedev"):
            self.assertIn(key, {r["id"] for r in sources})

    def test_routing_open_world_and_no_network(self):
        with patch.object(c.discovery, "public_json", side_effect=AssertionError("network")):
            self.assertEqual(c.plan(self.data, "development", "compose")["candidates"][0]["id"], "android-official")
            self.assertEqual(c.plan(self.data, "security", "exfiltration")["candidates"][0]["id"], "skillspector")
            self.assertEqual(c.plan(self.data, "development", "unregisteredtechnology")["candidates"], [])
            self.assertTrue(c.plan(self.data, "development")["open_world"])

    def test_code_intelligence_candidates_are_optional_and_routed(self):
        with patch.object(c.discovery, "public_json", side_effect=AssertionError("network")):
            for domain in ("architecture", "development", "testing", "security", "performance", "resource-discovery", "cross-platform", "data-network", "build-release"):
                result = c.plan(self.data, domain, "code graph scip")
                candidates = {row["id"]: row for row in result["candidates"]}
                self.assertEqual(result["status"], "PLAN_ONLY")
                for key in ("spannercg", "codegraph"):
                    self.assertEqual(candidates[key]["trust"], "CANDIDATE_ONLY")
            for domain in ("ui-ux", "branding", "product"):
                rows = c.plan(self.data, domain, "code graph scip")["candidates"]
                self.assertFalse({"spannercg", "codegraph"} & {row["id"] for row in rows})

    def test_code_intelligence_contract_is_shared_without_a_new_skill(self):
        ref = "references/code-intelligence.md"
        manifest = json.loads((ROOT / "references/multi-skill-manifest.json").read_text())
        self.assertEqual({e["domain"] for e in manifest["skills"] if ref in e["references"]},
            {"orchestration", "architecture", "development", "testing", "security",
             "performance", "resource-discovery", "cross-platform", "data-network", "build-release"})
        self.assertTrue((ROOT / ref).is_file())
        for path in ("SKILL.md", "policies/multi-skill-contract.md"):
            self.assertIn(ref, (ROOT / path).read_text())

    def test_baseline_due_update_and_no_promotion(self):
        first = c.refresh(self.data, self.empty, ["android-official"], now=NOW, fetch=self.fetch(A))
        self.assertEqual(first["results"][0]["status"], "BASELINE_REVIEW_REQUIRED")
        cached = c.refresh(self.data, first["state"], ["android-official"], now=NOW, fetch=lambda *_: self.fail("unexpected network"))
        self.assertEqual(cached["results"][0]["status"], "NOT_DUE")
        changed = c.refresh(self.data, first["state"], ["android-official"], now=NOW+dt.timedelta(days=1), fetch=self.fetch(B))
        self.assertEqual(changed["results"][0]["status"], "UPDATE_REVIEW_REQUIRED")
        self.assertEqual(changed["results"][0]["previous_commit"], A)
        same = c.refresh(self.data, changed["state"], ["android-official"], now=NOW+dt.timedelta(days=2), fetch=self.fetch(B))
        self.assertEqual(same["results"][0]["status"], "UNCHANGED_METADATA")

    def test_blocked_provider_retains_previous_and_stops(self):
        first = c.refresh(self.data, self.empty, ["android-official"], now=NOW, fetch=self.fetch(A))
        def fail(provider, path):
            if provider == "github":
                raise URLError("fixture")
            if "/commits/" in path:
                return {"sha": B}
            return {"full_name": path.removeprefix("repos/"), "private": False,
                    "public": True, "default_branch": "master"}
        report = c.refresh(self.data, first["state"], ["android-official", "ecc", "harmony"], now=NOW+dt.timedelta(days=1), fetch=fail)
        self.assertEqual([x["status"] for x in report["results"]], ["BLOCKED_PROVIDER", "DEFERRED_PROVIDER_STOP", "BASELINE_REVIEW_REQUIRED"])
        self.assertEqual(report["state"]["observations"]["android-official"], first["state"]["observations"]["android-official"])
        self.assertEqual(report["state"]["observations"]["harmony"]["commit"], B)
        self.assertEqual(report["attempted_sources"], 2)

    def test_budget_and_untrusted_registry(self):
        result = c.refresh(self.data, self.empty, ["ecc", "addy"], now=NOW, fetch=self.fetch(A), limit=1)
        self.assertEqual(result["results"][1]["status"], "DEFERRED_BUDGET")
        bad = copy.deepcopy(self.data)
        bad["sources"][0]["url"] = "https://example.com/other"
        with self.assertRaises(ValueError):
            c.checked_registry(bad)
        bad = copy.deepcopy(self.data)
        bad["sources"].append(bad["sources"][0])
        with self.assertRaises(ValueError):
            c.checked_registry(bad)

    def test_future_or_mismatched_cache_is_rejected(self):
        first = c.refresh(self.data, self.empty, ["android-official"], now=NOW, fetch=self.fetch(A))
        with self.assertRaises(ValueError):
            c.refresh(self.data, first["state"], ["android-official"], now=NOW-dt.timedelta(seconds=1), fetch=self.fetch(A))
        first["state"]["observations"]["android-official"]["url"] = "https://example.com"
        with self.assertRaises(ValueError):
            c.refresh(self.data, first["state"], ["android-official"], now=NOW, fetch=self.fetch(A))

if __name__ == "__main__":
    unittest.main()
