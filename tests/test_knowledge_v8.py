import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from engines.knowledge_awareness import classify, plan, source_metadata, timestamp
import benchmark_v8 as b

NOW = datetime(2026,12,6,tzinfo=timezone.utc)

class KnowledgeTests(unittest.TestCase):
    def test_republished_old_event(self):
        row = {"event_at":"2025-12-01T00:00:00Z","published_at":"2026-12-05T00:00:00Z","checked_at":"2026-12-06T00:00:00Z"}
        result=classify(row,NOW)
        self.assertEqual(result["freshness"],"HISTORICAL")
        self.assertEqual(result["basis"],"event_at")

    def test_future_and_unknown(self):
        self.assertEqual(classify({"published_at":"2026-12-07T00:00:00Z"},NOW)["freshness"],"UNKNOWN")
        self.assertEqual(classify({},NOW)["freshness"],"UNKNOWN")
        with self.assertRaises(ValueError):
            timestamp("2026-12-01")

    def test_recent_and_stale_cache(self):
        row={"published_at":"2026-12-02T00:00:00Z","checked_at":"2026-12-03T00:00:00Z"}
        result=classify(row,NOW)
        self.assertEqual(result["freshness"],"RECENT")
        self.assertTrue(result["revalidate"])

    def test_open_multilingual(self):
        r=plan({"kind":"news","queries":[{"language":"zh-Hans","query":"新款芯片 发布"},{"language":"ar","query":"تقنية جديدة"}]},NOW)
        self.assertEqual(r["status"],"PLAN_ONLY")
        self.assertEqual(r["scope"],"open_world")
        self.assertIsNone(r["provider"])
        self.assertEqual([w["days"] for w in r["windows"]],[1,7,30])
        self.assertEqual(len(r["queries"]),2)
        self.assertFalse(plan({"kind":"routine"},NOW)["required"])
        with self.assertRaises(ValueError):
            plan({"kind":"news"},NOW)

    def test_source_metadata_not_verified(self):
        row={"url":"https://example.org/news","publisher":"Example","language":"es","claim":"Test fixture","locator":"paragraph 1","published_at":"2026-12-05T00:00:00Z","checked_at":"2026-12-06T00:00:00Z"}
        self.assertEqual(source_metadata(row,NOW)["status"],"METADATA_ONLY")
        row["url"]="https://user:secret@example.org/news"
        with self.assertRaises(ValueError):
            source_metadata(row,NOW)

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.suite=b.load(b.SUITE)
        self.data={"schema_version":1,"model":"test fixture","runtime":"test","environment":"test","grader":"test","budget_id":"test","skill_commit":"a"*40,"suite_sha256":hashlib.sha256(b.SUITE.read_bytes()).hexdigest(),"runs":[]}
    def test_empty_never_passes(self):
        result=b.evaluate(self.data,ROOT,self.suite)
        self.assertEqual(result["total_cases"],48)
        self.assertEqual(result["complete_cases"],0)
        self.assertFalse(result["all_skill_cases_passed"])
    def test_synthetic_rejected(self):
        self.data["runs"]=[{"case":self.suite["cases"][0]["id"],"condition":"skill","repetition":1,"outcome":"PASS","origin":"SYNTHETIC"}]
        with self.assertRaises(ValueError):
            b.evaluate(self.data,ROOT,self.suite)
    def test_hash_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            (base/"trace.txt").write_text("fixture")
            digest=hashlib.sha256(b"fixture").hexdigest()
            self.assertEqual(b.checked_file(base,{"path":"trace.txt","sha256":digest}),digest)
            for path, sha in [("../trace.txt",digest),("trace.txt","a"*64)]:
                with self.assertRaises(ValueError):
                    b.checked_file(base,{"path":path,"sha256":sha})
