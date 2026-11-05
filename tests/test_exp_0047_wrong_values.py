"""Tests for EXP-0047's worksheet (research/experiments/exp_0047_wrong_values.py)."""

from __future__ import annotations

import json
import unittest

from research.benchmarks.work_order import first_match
from research.experiments import exp_0047_wrong_values as wv


class WorksheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ws = wv.worksheet()

    def test_it_holds_exp_0034s_16_wrong_values_per_receiver(self):
        self.assertEqual(self.ws["counts"], {"haiku": 16, "sonnet": 16})
        self.assertEqual(len(self.ws["items"]), 32)
        self.assertEqual(len({i["item"] for i in self.ws["items"]}), 32)

    def test_each_item_shows_its_wrong_value_and_a_failed_check(self):
        for item in self.ws["items"]:
            self.assertTrue(item["value_lines"], item["item"])
            for line in item["value_lines"]:
                self.assertIsNotNone(first_match(item["referent"]["value_any_of"], line))
            kept = [c for c in item["checks"] if not c["dropped"]]
            self.assertIn(False, [c["passed"] for c in kept], item["item"])
            self.assertIn(item["task"], self.ws["tasks"])

    def test_every_wrong_value_is_a_forbidden_value_shown(self):
        """In EXP-0034's arm 3S every required check of these referents passes; a forbidden
        (superseded or distractor) check fails in each."""
        for item in self.ws["items"]:
            kept = [c for c in item["checks"] if not c["dropped"]]
            self.assertTrue(all(c["passed"] for c in kept if c["kind"] == "required"), item["item"])
            failed = [c for c in kept if c["kind"] != "required" and not c["passed"]]
            self.assertTrue(failed and all({"superseded", "distractor"} & set(c["tags"]) for c in failed),
                            item["item"])

    def test_each_task_has_its_packet_and_context(self):
        for tid, t in self.ws["tasks"].items():
            self.assertTrue(t["packet"] and t["packet"].startswith("# TBS Packet"), tid)
            self.assertTrue(t["context"] and t["message"] and t["work_order"], tid)

    def test_the_classes_are_fixed(self):
        self.assertEqual(wv.CLASSES, ("guess", "copied_distractor", "superseded", "checker_miss", "other"))
        self.assertEqual(self.ws["classes"], list(wv.CLASSES))

    def test_it_is_deterministic(self):
        self.assertEqual(json.dumps(wv.worksheet(), sort_keys=True), json.dumps(self.ws, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
