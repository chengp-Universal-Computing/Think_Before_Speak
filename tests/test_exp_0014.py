import unittest

from research.benchmarks import blind_sender as bs
from research.experiments import exp_0014 as e
from tests.test_blind_sender import CONCEPTS, NOTE
from tests.test_work_order import task


class TestExp0014(unittest.TestCase):
    def test_pairs_score_missing_or_invalid_as_zero(self):
        good = bs.check_handoffs([task()], {"W1": {"nl": NOTE, "tbs": {"intent": "x", "concepts": CONCEPTS}}})
        bad = bs.check_handoffs([task()], {"W1": {"nl": NOTE, "tbs": {"intent": "x", "concepts": [{"id": "a"}]}}})
        rows = e.pairs({"opus": good, "haiku": bad}, [task()])
        self.assertEqual([(r["model"], r["nl"], r["tbs_md"], r["required"]) for r in rows],
                         [("opus", 2, 2, 3), ("haiku", 2, 0, 3)])
        self.assertEqual(rows[1]["missing"]["tbs_md"], "no valid handoff")
        self.assertEqual(rows[0]["forbidden_mentioned"]["tbs_md"], ["k2"])

    def test_decide(self):
        def row(nl, tbs, req=10):
            return {"nl": nl, "tbs_md": tbs, "required": req}
        self.assertTrue(e.decide([row(10, 10), row(9, 10)])["decision"].startswith("no-go"))   # 0.95 and 1.0
        self.assertTrue(e.decide([row(10, 8), row(10, 10)])["decision"].startswith("go"))       # diff 2
        self.assertTrue(e.decide([row(8, 9), row(9, 8)])["decision"].startswith("go"))          # mean 0.85 < 0.9
        d = e.decide([row(9, 10), row(9, 9)])
        self.assertEqual((d["mean_share"], d["max_pair_difference"]), ({"nl": 0.9, "tbs_md": 0.95}, 1))
        self.assertTrue(d["decision"].startswith("no-go"))


if __name__ == "__main__":
    unittest.main()
