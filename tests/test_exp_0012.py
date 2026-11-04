import json
import unittest

from research.experiments import exp_0012 as e

GOLD = {"T1": {"required": ["c1"], "not_required": ["c3", "c4"], "disputed": ["c2"]},
        "T2": {"required": ["c1", "c2"], "not_required": ["c3", "c4"], "disputed": []}}
TASKS = [{"id": tid, "clarifications": [{"id": f"c{i}", "required": i <= 2} for i in range(1, 5)]}
         for tid in ("T1", "T2")]


def row(tid, picked, rep=0):
    return {"task": tid, "arm": "prose", "repeat": rep, "clarify": picked}


class TestExp0012(unittest.TestCase):
    def test_score_counts_disputed_separately(self):
        s = e.score([row("T1", ["c1", "c2", "c3"]), row("T2", ["c2"])], GOLD)
        self.assertEqual((s["required_asks"], s["asked"], s["missed"], s["unneeded"], s["disputed_picks"]),
                         (3, 2, 1, 1, 1))
        self.assertEqual((s["recall"], s["precision"]), (0.6667, 0.6667))
        self.assertEqual(s["picks"], {"T1:c1": 1, "T1:c2": 1, "T1:c3": 1, "T2:c2": 1})

    def test_score_without_required_or_picks(self):
        none = {"T1": {"required": [], "not_required": ["c1"], "disputed": []}}
        s = e.score([row("T1", [])], none)
        self.assertEqual((s["recall"], s["precision"]), (None, None))

    def test_decide(self):
        self.assertTrue(e.decide(GOLD, {"recall": 0.5})["decision"].startswith("go"))
        self.assertTrue(e.decide(GOLD, {"recall": 0.51})["decision"].startswith("no-go"))
        one = {"T1": {"required": ["c1"], "not_required": [], "disputed": []}}
        self.assertTrue(e.decide(one, {"recall": 0.0})["decision"].startswith("no-go"))
        self.assertTrue(e.decide({"T1": {"required": [], "not_required": [], "disputed": []}},
                                 {"recall": None})["decision"].startswith("no-go"))

    def test_analyse_pools_per_model_and_scores_both_golds(self):
        rows = {"EXP-0010/haiku.json": [row("T1", []), row("T2", [])],
                "EXP-0011/haiku.json": [row("T1", ["c1"]), row("T2", [])],
                "EXP-0010/opus.json": [row("T2", ["c1", "c2"])]}
        res = e.analyse(rows, TASKS, GOLD)
        h = res["pooled"]["haiku"]
        self.assertEqual((h["v3b"]["runs"], h["v3b"]["asked"], h["v3b"]["required_asks"]), (4, 1, 6))
        self.assertEqual((h["original"]["asked"], h["original"]["required_asks"]), (1, 8))
        self.assertEqual(res["files"]["EXP-0011/haiku.json"]["condition"], "uncued")
        self.assertEqual(res["pooled"]["opus"]["v3b"]["recall"], 1.0)
        self.assertNotIn("sonnet", res["pooled"])
        self.assertEqual(res["decision"]["decision"], "go: clarification-centred v3")

    def test_saved_files_exist_and_match_their_condition(self):
        for files in e.FILES.values():
            for f, cond in files:
                meta = json.loads((e.EXP / f).read_text(encoding="utf-8"))["meta"]
                self.assertTrue(meta["tasks_file"].endswith(e.TASK_FILES[cond][0].parent.name + "/tasks.json"), f)
                self.assertEqual(meta["arms"], ["prose"])


if __name__ == "__main__":
    unittest.main()
