import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from engines.adaptive_execution import checkpoint,context_plan,scope_identity
from engines.claim_resolution import resolve
import eval_sessions

def spec():
    scope={"profile":"PRODUCTION","project":"fixture","revision":"a","environment":None,"permissions":[],"constraints":["no emulator"],"acceptance":"repair"}
    dims={"tokens":10,"seconds":10,"cost":0,"attempts":1}
    return {"scope":scope,"budget":{k:{"limit":v,"used":0} for k,v in dims.items()},
            "tasks":[{"id":"inspect","reads":["README.md"],"writes":[],"depends_on":[],"acceptance":"read",
                      "operation":"read_only","capabilities":["reader"],"estimate":dims}],
            "capabilities":[{"id":"reader","status":"OBSERVED","authorized":True,"evidence":"fixture"}]}

class AdaptiveTests(unittest.TestCase):
    def test_ready_and_budget(self):
        data=spec()
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"READY_CANDIDATE")
        data["budget"]["tokens"]["used"]=1
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"BUDGET_EXHAUSTED")
    def test_scope_change(self):
        data=spec(); data["prior_scope_sha256"]=scope_identity(data["scope"])
        data["scope"]["permissions"]=["write"]
        with self.assertRaises(ValueError): checkpoint(data)
    def test_uncertain_no_retry(self):
        data=spec(); data["records"]=[{"id":"inspect","state":"UNCERTAIN","evidence_sha256":"a"*64}]
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"RECONCILE_ONLY")
    def test_missing_permissions_and_capability(self):
        data=spec(); data["capabilities"][0]["authorized"]=False
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"CAPABILITY_REQUIRED")
        data["tasks"][0]["operation"]="publish"
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"AUTHORIZATION_REQUIRED")
    def test_failure_requires_diagnosis(self):
        data=spec(); row={"id":"inspect","state":"FAIL","evidence_sha256":"a"*64}
        data["records"]=[row]
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"REVIEW_FAILURE")
        row.update(retry_safe=True,root_cause="fixture diagnosis")
        self.assertEqual(checkpoint(data)["actions"]["inspect"],"RETRY_CANDIDATE")
    def test_required_context_retained(self):
        a={"id":"policy","required":True,"tokens":12,"priority":0,"locator":"policy.md"}
        b={"id":"extra","required":False,"tokens":1,"priority":99,"locator":"extra.md"}
        self.assertEqual(context_plan([a,b],10)["status"],"REQUIRED_CONTEXT_EXCEEDS_BUDGET")
        self.assertEqual(context_plan([a,b],12)["selected"],[a])

class ClaimTests(unittest.TestCase):
    def test_conflict_and_syndication(self):
        now=datetime(2026,12,6,tzinfo=timezone.utc)
        a={"id":"a","subject":"api","scope":"v1","value":"yes","origin_group":"same","authority":"PRIMARY",
           "url":"https://example.org/a","publisher":"fixture","language":"en","claim":"fixture","locator":"p1",
           "published_at":"2026-12-05T00:00:00Z","checked_at":"2026-12-06T00:00:00Z"}
        b=dict(a,id="b",url="https://example.org/b",authority="SECONDARY")
        self.assertEqual(resolve([a,b],now)["groups"][0]["status"],"SINGLE_ORIGIN")
        b.update(origin_group="other",value="no")
        self.assertEqual(resolve([a,b],now)["groups"][0]["status"],"CONFLICT_REVIEW")

class EvalPlanTests(unittest.TestCase):
    def test_paired_same_prompt(self):
        r=eval_sessions.schedule("a"*40,["temporal"],5,123)
        self.assertEqual(r["status"],"PLAN_ONLY")
        self.assertEqual(len(r["requests"]),10)
        for rep in range(1,6):
            pair=[x for x in r["requests"] if x["repetition"]==rep]
            self.assertEqual({x["condition"] for x in pair},{"baseline","skill"})
            self.assertEqual(pair[0]["prompt"],pair[1]["prompt"])
            self.assertNotIn("criterion",pair[0])
        self.assertEqual(r,eval_sessions.schedule("a"*40,["temporal"],5,123))
    def test_no_implicit_adapter(self):
        with self.assertRaises(ValueError):
            eval_sessions.schedule("a"*40,["temporal"],1)
