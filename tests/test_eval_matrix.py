from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from eval_matrix import matrix
from release_readiness import BASELINE

class MatrixTests(unittest.TestCase):
    def test_full_plan_is_not_execution(self):
        plan=matrix("a"*40)
        self.assertEqual(plan["status"],"PLAN_ONLY")
        self.assertEqual(plan["actual_sessions"],0)
        self.assertEqual(plan["total_sessions"],56*5*2*2*7)
        rows=plan["requests"]
        keys={(x["runtime_id"],x["version_arm"],x["request"]["id"]) for x in rows}
        self.assertEqual(len(keys),len(rows))
        self.assertEqual({x["request"]["skill_commit"] for x in rows},{BASELINE,"a"*40})
        self.assertTrue(all(x["request"]["fresh_context_required"] for x in rows))
