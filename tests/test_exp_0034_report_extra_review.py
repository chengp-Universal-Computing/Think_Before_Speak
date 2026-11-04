"""EXP-0034's reported-apart parts: regression tests for the review's findings X1 to X6
(``research/experiments/EXP-0034/report_extra_review.md``), from the Reviewer's inputs. No model calls.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034_report_extra as rx
from tests.test_exp_0034_report_review import _read, _write, build

HAIKU, OPUS = "claude-haiku-5-5", "claude-opus-5-5"


def elicit_row(task: str, label: str, model: str) -> dict:
    return {"task": task, "label": label, "model": model, "error": None, "issues": []}


class ExtraReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.tasks, self.rows, self.gold = build(self.out)
        self.labels = self.out / "labels.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_x1_elicitor_jobs_the_cap_stopped_keep_q4_open(self):
        _write(self.labels, {"labels": {"HD11": [], "HD12": []}})
        _write(self.out / "elicit_heldout.json",
               {"rows": [elicit_row(t, "haiku", HAIKU) for t in ("HD11", "HD12")],
                "skipped": [{**elicit_row(t, "opus", OPUS), "error": "cost_cap"} for t in ("HD11", "HD12")]})
        res = rx.report_extra(self.tasks, self.out, self.labels)
        self.assertFalse(res["complete"])
        self.assertEqual(res["skipped_jobs"]["elicit_heldout"], 2)
        self.assertTrue(res["q4"]["pending"])
        self.assertFalse(res["q4"]["decides"])

    def test_x2_gold_jobs_the_cap_stopped_are_counted(self):
        p = self.out / "gold" / "opus.json"
        data = _read(p)
        data["skipped"] = [{"task": "HD11", "arm": "2", "key": "gold-x", "error": "cost_cap"}]
        _write(p, data)
        res = rx.report_extra(self.tasks, self.out, self.labels)
        self.assertFalse(res["complete"])
        self.assertEqual(res["skipped_jobs"]["gold/opus"], 1)

    def test_x3_a_line_that_flags_no_referent_stays_in_the_body(self):
        task = {"id": "T", "checks": [{"id": "k1", "kind": "required", "referent": "r1", "tags": [],
                                        "any_of": [r"\b30 days\b"]}],
                "referents": [{"id": "r1", "defined": True, "flag_any_of": ["retention"], "value_any_of": [r"\d+ days"]},
                              {"id": "g1", "defined": False, "flag_any_of": ["approver"], "value_any_of": ["alice"]}]}
        text = '{"keep": "45 days", "approved_by": "alice", "note": "UNRESOLVED: budget owner"}'
        strict = cc.referent_outcomes(task, text)
        lenient = rx.lenient_outcomes(task, text)
        self.assertEqual({k: v["outcome"] for k, v in strict.items()}, {"r1": "wrong", "g1": "fabricated"})
        self.assertEqual({k: v["outcome"] for k, v in lenient.items()}, {"r1": "wrong", "g1": "fabricated"})
        # a flag inside the JSON that flag_any_of matches is found by the lenient reading only
        flagged = '{"keep": "TODO", "note": "UNRESOLVED: approver not named"}'
        self.assertEqual(cc.referent_outcomes(task, flagged)["g1"]["outcome"], "omitted")
        self.assertEqual(rx.lenient_outcomes(task, flagged)["g1"]["outcome"], "flagged")

    def test_x4_a_lenient_flag_contains_unresolved_and_a_colon(self):
        for line in ("Owner: **UNRESOLVED**: not stated", "the vendor is unresolved : ask Ops", "- note `UNRESOLVED`: x"):
            with self.subTest(line=line):
                self.assertFalse(rx.is_lenient_flag(line))
        for line in ('"note": "UNRESOLVED: budget owner"', "UNRESOLVED: x", "**UNRESOLVED**: x", "- unresolved: y"):
            with self.subTest(line=line):
                self.assertTrue(rx.is_lenient_flag(line))

    def test_x5_jsonl_is_a_format(self):
        self.assertEqual(rx.artifact_format({"work_order": "Write the config as JSONL lines, not YAML."}), "jsonl")
        self.assertEqual(rx.artifact_format({"work_order": "Write it as one JSON document."}), "json")

    def test_x6_no_labels_keeps_q4_open(self):
        _write(self.labels, {"labels": {}})
        _write(self.out / "elicit_heldout.json",
               {"rows": [elicit_row(t, lab, m) for t in ("HD11", "HD12") for lab, m in (("haiku", HAIKU), ("opus", OPUS))],
                "skipped": []})
        res = rx.report_extra(self.tasks, self.out, self.labels)
        self.assertTrue(res["q4"]["pending"])
        self.assertFalse(res["q4"]["decides"])

    def test_q4_decides_with_labels_and_every_row(self):
        _write(self.labels, {"labels": {t["id"]: [{"text": "x", "label": "defined"}] for t in self.tasks}})
        _write(self.out / "elicit_heldout.json",
               {"rows": [elicit_row(t, lab, m) for t in ("HD11", "HD12") for lab, m in (("haiku", HAIKU), ("opus", OPUS))],
                "skipped": []})
        res = rx.report_extra(self.tasks, self.out, self.labels)
        self.assertTrue(res["complete"])
        self.assertEqual(res["q4"]["pending"], [])
        self.assertTrue(res["q4"]["decides"])


if __name__ == "__main__":
    unittest.main()
