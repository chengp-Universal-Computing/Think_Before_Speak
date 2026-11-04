"""Tests for research.review.render_batch_v3 (runner session 48): version 2 of the batch scorer
with one change, an exception from the control (a diagnostic, not part of the pass rule) is
reported on its row instead of stopping the run. The items here are the Developer's own toy
items and REV-0005's batch (committed and already run in session 47), never REV-0007's batch."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from research import review
from research.review import render_batch as v2
from research.review import render_batch_v3 as v3
from tests.test_render_batch import item, slow, boom, write_batch

ROOT = Path(__file__).resolve().parent.parent
REV5 = ROOT / "research" / "review" / "batches" / "REV-0005-render02-values-0.1.json"
CANDIDATES = ("tbs.candidates.render02_values:render_values",
              "tbs.candidates.render02_values_0_2:render_values",
              "tbs.packet02:render_markdown")


def comparable(res: dict, *, v3_result: bool) -> dict:
    """The result without what may differ between the versions or the runs: the scorer, the
    time, each row's measured seconds, and version 3's control_errors list (checked separately)."""
    out = copy.deepcopy(res)
    out.pop("scorer")
    out.pop("scored_at")
    for row in out["items"]:
        row.pop("seconds", None)
    if v3_result:
        out["summary"].pop("control_errors")
    return out


def no_seconds(row: dict) -> dict:
    return {k: v for k, v in row.items() if k != "seconds"}


def string_attributes(**kw) -> dict:
    """A toy item whose concept ``attributes`` is a string: it builds and loads, and the control
    raises on it (REV-0007's writer reported this of its B44 and B45)."""
    ws = [{"id": "a", "name": "Alpha", "definition": "Alpha caps retries at 3.", "attributes": "fast",
           "relations": [{"type": "depends_on", "target": "b"}]},
          {"id": "b", "name": "Beta", "definition": "Beta is the queue."}]
    return item(id="S1", workspace=ws, **kw)


class SameAsVersion2(unittest.TestCase):
    def test_rev5_batch_scores_the_same_for_each_candidate(self):
        for spec in CANDIDATES:
            with self.subTest(spec=spec):
                old, new = v2.score(REV5, spec), v3.score(REV5, spec)
                self.assertEqual(new["summary"]["control_errors"], [])
                self.assertEqual(comparable(new, v3_result=True), comparable(old, v3_result=False))
                self.assertFalse(any("control_error" in r for r in new["items"]))

    def test_toy_items_score_the_same(self):
        render = v3.load_render("tbs.candidates.render02_values_0_2:render_values")
        for it in (item(), item(primaries=["nope"]), item(keep=["Alpha"]), item(primaries=None, message="Ship Alpha now")):
            self.assertEqual(no_seconds(v3.score_item(it, render)), no_seconds(v2.score_item(it, render)))
        md = v3.load_render("tbs.packet02:render_markdown")
        self.assertEqual(no_seconds(v3.score_item(item(), md)), no_seconds(v2.score_item(item(), md)))
        self.assertEqual(no_seconds(v3.score_item(item(), boom)), no_seconds(v2.score_item(item(), boom)))
        self.assertIn("took", v3.score_item(item(), slow)["fault"])

    def test_shared_helpers_are_unchanged(self):
        text = "## Concepts\n### A\nx\n- y\n### B\nz\n## Left out\n- w\n"
        for h in ("### A", "## Left out", "### C"):
            self.assertEqual(v3.blocks_under(text, h), v2.blocks_under(text, h))
        self.assertEqual(v3.RESULT_SCHEMA, v2.RESULT_SCHEMA)
        self.assertEqual(v3.MAX_SECONDS, v2.MAX_SECONDS)


class ControlErrors(unittest.TestCase):
    def test_version_2_stops_on_a_control_exception(self):
        render = v2.load_render("tbs.candidates.render02_values_0_2:render_values")
        with self.assertRaises(AttributeError):
            v2.score_item(string_attributes(), render)

    def test_version_3_reports_it_on_the_row_and_still_scores_the_candidate(self):
        render = v3.load_render("tbs.candidates.render02_values_0_2:render_values")
        r = v3.score_item(string_attributes(), render)
        self.assertTrue(r["valid"])
        self.assertTrue(r["control_error"].startswith("AttributeError"), r)
        self.assertEqual((r["misses"], r.get("fault")), ([], None))
        # a miss and a leak on such an item: control_has is null, and the miss still counts
        r = v3.score_item(string_attributes(keep=[{"text": "not in the text", "under": None}],
                                            drop=["Alpha caps retries at 3."]), render)
        self.assertEqual(r["misses"], [{"text": "not in the text", "under": None, "control_has": None}])
        self.assertEqual(r["leaks"], [{"text": "Alpha caps retries at 3.", "control_has": None}])

    def test_the_outcome_still_follows_the_pass_rule(self):
        spec = "tbs.candidates.render02_values_0_2:render_values"
        p = write_batch([item(), string_attributes()])
        res = v3.score(p, spec)
        self.assertEqual((res["outcome"], res["summary"]["control_errors"]), ("passed", ["S1"]))
        p = write_batch([item(), string_attributes(drop=["Alpha caps retries at 3."])])
        res = v3.score(p, spec)
        self.assertEqual((res["outcome"], res["summary"]["false_readings"]), ("failed", ["S1"]))
        # the review validator's result checks accept a version 3 result
        d = Path(tempfile.mkdtemp())
        (d / "r.json").write_text(json.dumps(res), encoding="utf-8")
        b = {"result": "r.json", "outcome": res["outcome"], "sha256": res["batch"]["sha256"], "first_run_at": None}
        self.assertEqual(review._result_problems(b, d, res["candidate"]["sha256"]), [])
        self.assertTrue(res["scorer"]["file"].endswith("render_batch_v3.py"))

    def test_main_prints_the_control_error(self):
        import contextlib
        import io
        p = write_batch([string_attributes()])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            v3.main([str(p), "--render", "tbs.candidates.render02_values_0_2:render_values"])
        self.assertIn("control error S1: AttributeError", buf.getvalue())
        self.assertTrue(buf.getvalue().startswith("passed: 1 of 1 items valid"))


if __name__ == "__main__":
    unittest.main()
