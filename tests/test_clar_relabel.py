import json
import unittest

from research.benchmarks import clar_relabel as cr
from research.benchmarks.paired_handoff import TASKS_V2, load_tasks


def task(tid, required):
    return {"id": tid, "prose": f"thread {tid}",
            "clarifications": [{"id": f"c{i}", "text": f"q{i}?", "required": f"c{i}" in required,
                                "evidence": [] if f"c{i}" in required else ["x"]} for i in range(1, 4)]}


class TestClarRelabel(unittest.TestCase):
    def setUp(self):
        self.tasks = [task("T1", {"c1"}), task("T2", {"c2"})]
        self.la = {"T1": {"c1": "required", "c2": "required", "c3": "answered"},
                   "T2": {"c1": "not_needed", "c2": "required", "c3": "answered"}}
        self.lb = {"T1": {"c1": "required", "c2": "answered", "c3": "answered"},
                   "T2": {"c1": "not_needed", "c2": "not_needed", "c3": "answered"}}

    def test_materials_hide_gold_and_evidence(self):
        m = cr.materials(load_tasks(TASKS_V2))
        self.assertEqual(len(m), 10)
        blob = json.dumps(m)
        for leak in ('"required"', '"evidence"', '"note"', '"questions"', '"concepts"'):
            self.assertNotIn(leak, blob)
        self.assertEqual(len(m[0]["candidates"]), 6)

    def test_validate(self):
        self.assertEqual(cr.validate(self.tasks, self.la), [])
        bad = {"T1": {"c1": "maybe", "c2": "required", "c3": "answered"}}
        problems = cr.validate(self.tasks, bad)
        self.assertTrue(any("bad label" in p for p in problems))
        self.assertTrue(any("T2: missing" in p for p in problems))

    def test_derive_gold_and_agreement(self):
        gold = cr.derive_gold(self.tasks, self.la, self.lb)
        self.assertEqual(gold["T1"], {"required": ["c1"], "not_required": ["c3"], "disputed": ["c2"]})
        self.assertEqual(gold["T2"], {"required": [], "not_required": ["c1", "c3"], "disputed": ["c2"]})
        ag = cr.agreement(self.tasks, self.la, self.lb, gold)
        self.assertEqual((ag["original_required"], ag["original_required_confirmed"]), (2, 1))
        self.assertEqual(ag["original_required_disputed"], ["T2:c2"])
        self.assertEqual(ag["disputed"], 2)

    def test_rescore_excludes_disputed_and_pairs_runs(self):
        gold = cr.derive_gold(self.tasks, self.la, self.lb)
        rows = [{"task": "T1", "arm": "prose", "repeat": 0, "clarify": ["c2"]},     # disputed only: missed c1
                {"task": "T1", "arm": "tbs_md", "repeat": 0, "clarify": ["c1"]},    # perfect
                {"task": "T2", "arm": "prose", "repeat": 0, "clarify": []},
                {"task": "T2", "arm": "tbs_md", "repeat": 0, "clarify": ["c3"]}]    # unneeded ask
        res = cr.rescore(rows, gold)
        self.assertEqual(res["arms"]["prose"], {"runs": 2, "tp": 0, "unneeded": 0, "missed": 1,
                                                "precision": 1.0, "recall": 0.0, "f1": 0.0})
        self.assertEqual((res["arms"]["tbs_md"]["tp"], res["arms"]["tbs_md"]["unneeded"]), (1, 1))
        self.assertEqual(res["paired"]["tbs_md_vs_prose"], {"wins": 1, "losses": 1, "ties": 0, "sign_test_p": 1.0})


if __name__ == "__main__":
    unittest.main()
