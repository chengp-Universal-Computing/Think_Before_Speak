"""Tests for research.review.render_batch, the REV-0005 batch scorer (runner session 46). The
items here are the Developer's own toy items, not the held-back batch."""

from __future__ import annotations

import json
import tempfile
import time
import unittest
from pathlib import Path

from research import review
from research.review import render_batch as rb

ALPHA = {"id": "a", "name": "Alpha", "kind": "rule", "definition": "Alpha caps retries at 3.",
         "aliases": ["the cap"], "relations": [{"type": "depends_on", "target": "b", "note": "since May"}]}
BETA = {"id": "b", "name": "Beta", "definition": "Beta is the queue."}


def item(**kw) -> dict:
    base = {"id": "T1", "workspace": [ALPHA, BETA], "message": "Ship alpha", "primaries": ["a"],
            "keep": [{"text": "Alpha caps retries at 3.", "under": "### Alpha"},
                     {"text": "Beta is the queue.", "under": "### Beta"}],
            "drop": ["the cap", "since May", "Ship alpha"]}
    return {**base, **kw}


def write_batch(items: list[dict]) -> Path:
    d = Path(tempfile.mkdtemp())
    p = d / "batch.json"
    p.write_text(json.dumps({"schema": "tbs.review-batch/0.1", "review": "REV-TEST", "items": items}), encoding="utf-8")
    return p


def slow(doc, packages=None):
    time.sleep(1.05)
    return ""


def boom(doc, packages=None):
    raise RuntimeError("no")


class Blocks(unittest.TestCase):
    def test_blocks_end_at_the_next_heading_line(self):
        text = "## Concepts\n### A\nx\n- y\n### B\nz\n## Left out\n- w\n"
        self.assertEqual(rb.blocks_under(text, "### A"), ["x\n- y"])
        self.assertEqual(rb.blocks_under(text, "## Left out"), ["- w\n"])
        self.assertEqual(rb.blocks_under(text, "### C"), [])
        self.assertTrue(rb.kept(text, {"text": "z", "under": "### B"}))
        self.assertFalse(rb.kept(text, {"text": "z", "under": "### A"}))
        self.assertTrue(rb.kept(text, {"text": "z", "under": None}))


class Scoring(unittest.TestCase):
    def test_the_values_candidate_passes_a_toy_item_and_markdown_leaks(self):
        r = rb.score_item(item(), rb.load_render("tbs.candidates.render02_values:render_values"))
        self.assertEqual((r["valid"], r["misses"], r["leaks"], r.get("fault")), (True, [], [], None))
        md = rb.score_item(item(), rb.load_render("tbs.packet02:render_markdown"))
        self.assertEqual(sorted(x["text"] for x in md["leaks"]), ["Ship alpha", "since May", "the cap"])
        self.assertEqual([m["text"] for m in md["misses"]], ["Alpha caps retries at 3.", "Beta is the queue."])

    def test_invalid_fault_and_slow_items(self):
        bad = rb.score_item(item(primaries=["nope"]), boom)
        self.assertFalse(bad["valid"])
        self.assertIn("error", bad)
        self.assertIn("RuntimeError", rb.score_item(item(), boom)["fault"])
        self.assertIn("took", rb.score_item(item(), slow)["fault"])

    def test_malformed_items_are_invalid_not_a_crash(self):
        render = rb.load_render("tbs.candidates.render02_values:render_values")
        for bad in (item(keep=[{"under": "### Alpha"}]), item(keep=["Alpha"]), item(drop=[3]),
                    item(keep={"text": "x"}), item(keep=[{"text": "x", "under": 5}])):
            r = rb.score_item(bad, render)
            self.assertFalse(r["valid"], bad)
            self.assertTrue(r["error"].startswith("format: "))
        self.assertFalse(rb.score_item(["not", "an", "object"], render)["valid"])
        p = write_batch([item(), item(id="T3", drop=[None])])
        res = rb.score(p, "tbs.candidates.render02_values:render_values")
        self.assertEqual((res["outcome"], res["summary"]["invalid"], res["summary"]["drop"]), ("passed", ["T3"], 3))

    def test_compile_message_when_primaries_is_null(self):
        r = rb.score_item(item(primaries=None, message="Ship Alpha now"),
                          rb.load_render("tbs.candidates.render02_values:render_values"))
        self.assertTrue(r["valid"])
        self.assertEqual(r["misses"], [])

    def test_packages_and_pinned_mode_build(self):
        it = item(packages=[{"name": "std", "version": "1.0.0", "exports": ["rule"],
                             "concepts": [{"id": "rule", "name": "Rule", "definition": "the std rule"}]}],
                  workspace=[{"id": "a", "name": "A", "definition": "uses [[std:rule]]"}],
                  keep=[{"text": "the std rule", "under": "### Rule `std:rule`"}], drop=[])
        self.assertEqual(rb.score_item(it, rb.load_render("tbs.candidates.render02_values:render_values"))["misses"], [])
        pinned = dict(it, options={"mode": "pinned"}, keep=[{"text": "(not included; the package is needed)",
                                                             "under": "## Imports"}])
        r = rb.score_item(pinned, rb.load_render("tbs.candidates.render02_values:render_values"))
        self.assertEqual((r["valid"], r["misses"]), (True, []))


class ResultFile(unittest.TestCase):
    def test_result_follows_the_pass_rule_and_the_review_schema(self):
        p = write_batch([item(), item(id="T2", primaries=["nope"])])
        res = rb.score(p, "tbs.candidates.render02_values:render_values")
        self.assertEqual(res["outcome"], "passed")
        self.assertEqual(res["summary"]["invalid"], ["T2"])
        self.assertEqual((res["summary"]["valid"], res["summary"]["items"]), (1, 2))
        failed = rb.score(p, "tbs.packet02:render_markdown")
        self.assertEqual(failed["outcome"], "failed")
        self.assertEqual(failed["summary"]["false_readings"], ["T1"])
        self.assertEqual(failed["summary"]["contract_violations"], ["T1"])
        # the review validator's result checks accept it (same batch and candidate hashes, outcome)
        d = Path(tempfile.mkdtemp())
        (d / "r.json").write_text(json.dumps(res), encoding="utf-8")
        b = {"result": "r.json", "outcome": res["outcome"], "sha256": res["batch"]["sha256"], "first_run_at": None}
        self.assertEqual(review._result_problems(b, d, res["candidate"]["sha256"]), [])


if __name__ == "__main__":
    unittest.main()
