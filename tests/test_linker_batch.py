"""The linker batch scorer (research/review/linker_batch.py), on synthetic batches only."""

import json
import tempfile
import unittest
from pathlib import Path

from research import review
from research.review import linker_batch as lb
from tbs import linker as v1


def ws(*ids):
    return [{"id": i, "name": i.replace("-", " ").title(), "definition": "means " + i} for i in ids]


def link_everything(text, concepts):
    """A fake candidate: one linked entry over the whole text, naming the first concept."""
    concepts = list(concepts)
    key = (tuple(concepts[0].get("scope", [])), concepts[0]["id"])
    return [v1.Entry("linked", text, (key,), 0, 0, 0, len(text))]


def raising(text, concepts):
    raise RuntimeError("boom")


SPEC_OK = {"id": "S1", "part": "spec", "workspace": ws("retry-limit", "incident-review"),
           "message": "Use the retry limit as agreed.",
           "require": [{"kind": "linked", "text": "retry limit", "candidates": ["retry-limit"]}],
           "forbid": [{"concept": "incident-review"}]}
MEANING = {"id": "M1", "part": "meaning", "workspace": ws("retry-limit", "incident-review"),
           "message": "Use the retry limit, and the backoff cap from the incident review.",
           "mentions": [{"text": "the retry limit", "defined": True, "concept": "retry-limit"},
                        {"text": "the backoff cap from the incident review", "defined": False}]}


def write(items):
    d = tempfile.mkdtemp()
    p = Path(d) / "batch.json"
    p.write_text(json.dumps({"schema": "tbs.review-batch/0.1", "review": "REV-TEST", "items": items}),
                 encoding="utf-8")
    return p


class FormatTest(unittest.TestCase):
    def test_valid_items(self):
        self.assertEqual(lb.format_problem(SPEC_OK), "")
        self.assertEqual(lb.format_problem(MEANING), "")

    def test_invalid_items(self):
        bad = [
            "x",
            dict(SPEC_OK, part="other"),
            dict(SPEC_OK, message=" "),
            dict(SPEC_OK, require=[], forbid=[]),
            dict(SPEC_OK, require=[{"kind": "linked", "text": "retry limit", "candidates": ["nope"]}]),
            dict(SPEC_OK, forbid=[{"concept": "nope"}]),
            dict(MEANING, mentions=[{"text": "not in it", "defined": False}]),
            dict(MEANING, mentions=[{"text": "the retry limit", "defined": True, "concept": "nope"}]),
            dict(MEANING, mentions=[{"text": "the retry limit", "defined": False, "concept": "retry-limit"}]),
        ]
        for item in bad:
            self.assertNotEqual(lb.format_problem(item), "", item)


class ScoreTest(unittest.TestCase):
    def test_control_against_itself_passes(self):
        res = lb.score(write([SPEC_OK, MEANING]), "tbs.linker:link")
        self.assertEqual(res["outcome"], "passed", res["summary"])
        self.assertEqual(res["summary"]["meaning_items"], 1)
        p = res["summary"]["pooled_meaning"]
        self.assertEqual(p["candidate"], p["control"])

    def test_a_miss_and_a_leak_fail(self):
        miss = dict(SPEC_OK, id="S2", require=[{"kind": "unresolved", "text": "the retry limit", "candidates": []}])
        leak = dict(SPEC_OK, id="S3", message="See the incident review.", require=[])
        rows = [lb.score_item(miss, v1.link), lb.score_item(leak, v1.link)]
        s = lb.summarise(rows)
        self.assertEqual(s["contract_violations"], ["S2"])
        self.assertEqual(s["false_readings"], ["S3"])

    def test_more_wrong_links_than_the_control_fail_pooled(self):
        row = lb.score_item(MEANING, link_everything)
        self.assertGreater(row["candidate"]["wrong_links"], row["control"]["wrong_links"])
        s = lb.summarise([row])
        self.assertEqual(s["false_readings"], ["M1"])

    def test_a_pooled_tie_passes_although_one_item_is_worse(self):
        worse = lb.score_item(MEANING, v1.link)
        better = lb.score_item(dict(MEANING, id="M2"), v1.link)
        worse["candidate"] = dict(worse["control"], wrong_links=worse["control"]["wrong_links"] + 1)
        better["candidate"] = dict(better["control"], wrong_links=better["control"]["wrong_links"] - 1)
        s = lb.summarise([worse, better])
        self.assertEqual(s["false_readings"], [])
        self.assertEqual(s["contract_violations"], [])

    def test_fewer_correct_links_fail(self):
        row = lb.score_item(MEANING, v1.link)
        row["candidate"] = dict(row["control"], linked_correct=row["control"]["linked_correct"] - 1)
        self.assertEqual(lb.summarise([row])["contract_violations"], ["M1"])

    def test_a_raising_candidate_is_a_fault(self):
        res = lb.score(write([SPEC_OK, MEANING]), "tests.test_linker_batch:raising")
        self.assertEqual(res["outcome"], "failed")
        self.assertEqual(res["summary"]["faults"], ["S1", "M1"])

    def test_invalid_items_are_reported_not_scored(self):
        res = lb.score(write([SPEC_OK, "x", dict(MEANING, part="other")]), "tbs.linker:link")
        self.assertEqual(res["summary"]["valid"], 1)
        self.assertEqual(res["outcome"], "passed")

    def test_the_result_follows_the_review_module_rule(self):
        res = lb.score(write([SPEC_OK, MEANING]), "tests.test_linker_batch:link_everything")
        self.assertEqual(res["schema"], review.RESULT_SCHEMA)
        keys = ("false_readings", "contract_violations", "faults")
        self.assertEqual(res["outcome"], "failed" if any(res["summary"][k] for k in keys) else "passed")
        self.assertEqual(res["control"]["file"], "tbs/linker.py")


if __name__ == "__main__":
    unittest.main()
