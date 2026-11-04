"""The held-back batch scorer (research/review/batch_score.py) on synthetic batches only.

The real batch (REV-0002) is not read here: it is first scored in a session after the runner has
committed it (the committed tier of research/review/BRIEF.md).
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from research.benchmarks import checker_v2, work_order
from research.review import batch_score as bs


def item(i, artifact, patterns, states, kind="required"):
    return {"id": f"T{i}", "artifact": artifact, "check": {"kind": kind, "any_of": patterns},
            "states_value": states, "value": "v", "targets": "t", "reason": "r"}


def batch(*items):
    return {"schema": bs.BATCH_SCHEMA, "review": "REV-TEST", "items": list(items)}


def fake(reads_by_id):
    """A checker whose required checks pass exactly on the listed ids."""
    def check(task, text):
        c = task["checks"][0]
        hit = reads_by_id.get(c["id"], False)
        return [{"id": c["id"], "passed": hit if c["kind"] == "required" else not hit, "view": "words"}]
    return check


class ScoreTest(unittest.TestCase):
    def test_real_checkers_on_synthetic_items(self):
        b = batch(
            item(1, "threshold_percent: 3\n", [r"\b3\s*(?:%|percent)"], True),      # recovered by a view
            item(2, "Threshold is 3%.\n", [r"\b3\s*(?:%|percent)"], True),          # both read it
            item(3, "retries: 3\n", [r"\b3\s*(?:%|percent)"], False),               # nobody reads it
        )
        r = bs.score(b, checker_v2.check_artifact, work_order.check_artifact)
        s = r["summary"]
        self.assertEqual(r["outcome"], "passed", s)
        self.assertEqual(s["recovered"], {"count": 1, "of": 1, "ids": ["T1"]})
        self.assertEqual(s["false_readings"], [])

    def test_false_reading_fails(self):
        b = batch(item(1, "a", ["x"], False), item(2, "b", ["x"], True))
        r = bs.score(b, fake({"T1": True, "T2": True}), fake({"T2": True}))
        self.assertEqual(r["outcome"], "failed")
        self.assertEqual(r["summary"]["false_readings"], ["T1"])

    def test_v1_false_reading_is_not_the_candidates(self):
        b = batch(item(1, "a", ["x"], False))
        r = bs.score(b, fake({"T1": True}), fake({"T1": True}))
        self.assertEqual(r["outcome"], "passed")
        self.assertEqual(r["summary"]["v1_reads_with_states_value_false"], ["T1"])

    def test_contract_violation_fails(self):
        b = batch(item(1, "a", ["x"], True))
        r = bs.score(b, fake({}), fake({"T1": True}))
        self.assertEqual((r["outcome"], r["summary"]["contract_violations"]), ("failed", ["T1"]))

    def test_forbidden_checks_read_on_failure(self):
        b = batch(item(1, "a", ["x"], False, kind="forbidden"))
        r = bs.score(b, fake({"T1": True}), fake({}))
        self.assertEqual(r["summary"]["false_readings"], ["T1"])

    def test_exception_and_slow_items_are_faults(self):
        def boom(task, text):
            raise ValueError("bad")
        r = bs.score(batch(item(1, "a", ["x"], True)), boom, fake({}))
        self.assertEqual((r["outcome"], r["summary"]["faults"]), ("failed", ["T1"]))
        ticks = iter([0.0, 2.0])
        r = bs.score(batch(item(1, "a", ["x"], True)), fake({}), fake({}), clock=lambda: next(ticks))
        self.assertEqual(r["summary"]["faults"], ["T1"])
        self.assertIn("over", r["items"][0]["fault"])

    def test_format_problems(self):
        self.assertEqual(bs.format_problems(batch(item(1, "a", ["x"], True))), [])
        self.assertIn("schema", bs.format_problems({"schema": "x"})[0])
        bad = batch(item(1, "a", [], True), item(1, 5, ["x"], "yes"))
        found = bs.format_problems(bad)
        for needle in ("non-empty any_of", "duplicate id", "artifact must be", "states_value must be"):
            self.assertTrue(any(needle in x for x in found), (needle, found))


class CliTest(unittest.TestCase):
    def test_refuses_a_candidate_at_another_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.json"
            b = batch(item(1, "a", ["x"], True))
            b["candidate"] = {"file": "research/benchmarks/checker_v2.py", "sha256": "0" * 64}
            p.write_text(json.dumps(b), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = bs.main([str(p), "--out", str(Path(d) / "r.json")])
            self.assertEqual(code, 2)
            self.assertFalse((Path(d) / "r.json").exists())

    def test_scores_a_synthetic_batch_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.json"
            b = batch(item(1, "threshold_percent: 3\n", [r"\b3\s*(?:%|percent)"], True))
            b["candidate"] = {"file": "research/benchmarks/checker_v2.py",
                              "sha256": bs.sha256_file(bs.ROOT / "research" / "benchmarks" / "checker_v2.py")}
            p.write_text(json.dumps(b), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = bs.main([str(p), "--out", str(Path(d) / "r.json")])
            self.assertEqual(code, 0, buf.getvalue())
            out = json.loads((Path(d) / "r.json").read_text(encoding="utf-8"))
            self.assertEqual((out["schema"], out["outcome"]), (bs.RESULT_SCHEMA, "passed"))


if __name__ == "__main__":
    unittest.main()
