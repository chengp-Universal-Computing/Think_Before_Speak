import unittest

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.experiments import exp_0018 as e18
from research.experiments import exp_0019 as e19


def task():
    return wo.load_tasks(e18.TASKS)[0]


def row(arm, rep, text):
    form, budget = e19.ARMS[arm]
    return {"key": f"{arm}.r{rep}", "task": task()["id"], "arm": arm, "form": form, "budget": budget,
            "sender": "haiku", "repeat": rep, "text": text, "error": None, "input_tokens": 1,
            "output_tokens": 1, "cost_usd": 0.001}


class Exp0019Test(unittest.TestCase):
    def test_jobs(self):
        jobs = e19.sender_jobs(task())
        self.assertEqual(len(jobs), 36)
        self.assertEqual(len({j["key"] for j in jobs}), 36)
        self.assertEqual({(j["arm"], j["budget"]) for j in jobs}, {("nl150", 150), ("tbs150", 150), ("nl208", 208)})
        nl208 = next(j for j in jobs if j["arm"] == "nl208")["prompt"]
        self.assertIn("at most 208 words", nl208)
        self.assertEqual(nl208, bs.sender_prompt(task(), "nl", 208))

    def test_perm_p(self):
        self.assertEqual(e19.perm_p([30.0] * 12, [30.0] * 12), 1.0)
        self.assertLess(e19.perm_p([33.0] * 12, [30.0] * 12), 0.001)
        self.assertGreater(e19.perm_p([30.0] * 12, [33.0] * 12), 0.99)
        self.assertEqual(e19.perm_p([1.0, 2.0], [0.0, 1.0]), e19.perm_p([1.0, 2.0], [0.0, 1.0]))  # seeded
        self.assertEqual(e19.perm_p([], [1.0]), 1.0)

    def test_analyze_excludes_invalid_packets_from_content(self):
        ref = task()["reference_artifact"]
        rows = ([row("nl150", r, "short note with nothing") for r in range(3)]
                + [row("tbs150", r, "not json") for r in range(2)] + [row("tbs150", 2, "not json either")]
                + [row("nl208", r, ref) for r in range(3)])
        res = e19.analyze(task(), rows)
        self.assertEqual(res["arms"]["tbs150"]["valid"], 0)
        self.assertEqual(len(res["arms"]["tbs150"]["invalid"]), 3)
        self.assertEqual(res["arms"]["nl208"]["carried"]["mean"], 37)
        self.assertEqual(res["arms"]["nl150"]["carried"]["mean"], 0)
        self.assertFalse(res["rule1_replication"]["pass"])
        self.assertTrue(res["decision"].startswith("direction does not replicate"))
        self.assertLess(res["reported_nl208_vs_nl150"]["p"], 0.2)


if __name__ == "__main__":
    unittest.main()
