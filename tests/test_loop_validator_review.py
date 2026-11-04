"""Regression tests for the code review of the research loop's validators (EXP-0033, third Reviewer).

Each test is one of the Reviewer's inputs on which a validator accepted what its spec forbids, or
crashed. They were written from its report before the fixes and fail on the reviewed code.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from research import pool, review
from tests.test_pool import PoolFaultTest
from tests.test_review import Fixture

R = "research/review/records/"
EARLY = datetime(2026, 11, 4, 7, 45, tzinfo=timezone.utc)  # before the fixture's first run, 07:50


def git_ok(fx):
    return lambda commit, path: (True, fx.h["batch.json"], EARLY)


class PoolReviewFixTest(PoolFaultTest):
    def p(self, *entries, git=None):
        return pool.problems({"schema": pool.SCHEMA, "candidates": list(entries)}, self.root,
                             git=git if git is not None else git_ok(self.fx))

    def write_rec(self, name, rec):
        (self.root / R / name).write_text(rec if isinstance(rec, str) else json.dumps(rec), encoding="utf-8")

    def test_promotion_needs_the_git_check_of_the_committed_batch(self):
        gone = lambda c, f: (False, None, None)
        found = self.p(self.entry(self.full()), git=gone)
        self.assertTrue(any("not an ancestor" in x for x in found), found)
        self.assertTrue(any("batch_passed needs" in x for x in found), found)

    def test_preregistration_must_be_an_experiment_record(self):
        for ev in ("research/review/records/REV-0001.json",):
            with self.subTest(ev):
                h = self.full()
                h[4] = self.step("preregistered", 4, [ev])
                self.assertTrue(any("preregistered needs" in x for x in self.p(self.entry(h))))

    def test_review_record_crashes_become_problems(self):
        for name, rec in (("REV-0001.json", "[1, 2]"), ("REV-0001.json", "{not json"),
                          ("REV-0001.json", dict(self.fx.code_review(), candidate="cand.py"))):
            with self.subTest(rec=str(rec)[:20]):
                self.write_rec(name, rec)
                found = self.p(self.entry(self.full()))
                self.assertTrue(found, "a broken review record must be reported")

    def test_admitted_step_review_records_are_validated(self):
        bad = self.fx.code_review()
        bad["independence"] = "full"
        self.write_rec("REV-0001.json", bad)
        e = self.entry([self.step("reviewed", 0, [R + "REV-0001.json"], admitted=True, basis="x")])
        self.assertTrue(any("independence" in x for x in self.p(e)))

    def test_bad_types_are_problems_not_crashes(self):
        for field, value in (("id", ["a"]), ("sha256", 5), ("history", "x"), ("control", "ctrl.py")):
            with self.subTest(field):
                e = self.entry(self.full())
                e[field] = value
                self.assertTrue(self.p(e))
        e = self.entry(self.full())
        e["history"][0]["evidence"] = [5]
        self.assertTrue(self.p(e))

    def test_non_utf8_evidence_is_a_problem_not_a_crash(self):
        (self.root / "research" / "experiments").mkdir(parents=True, exist_ok=True)
        (self.root / "research" / "experiments" / "BIN.md").write_bytes(b"\xff\xfe" + self.fx.h["cand.py"].encode())
        h = self.full()
        h[4] = self.step("preregistered", 4, ["research/experiments/BIN.md"])
        self.assertIsInstance(self.p(self.entry(h)), list)

    def test_control_must_be_another_file(self):
        e = self.entry(self.full())
        e["control"] = {"file": "cand.py", "sha256": self.fx.h["cand.py"]}
        self.assertTrue(any("control" in x for x in self.p(e)))

    def test_steps_cannot_predate_their_evidence(self):
        # The fixture's review is reported at 07:30 and its batch first runs at 07:50.
        h = self.full()[:4]
        for step, at in zip(h, ("07:00", "07:01", "07:31", "07:45")):
            step["at"] = f"2026-11-04T{at}:00Z"
        found = self.p(self.entry(h))
        self.assertTrue(any("dated before the batch's first run" in x for x in found), found)
        h = self.full()[:3]
        for step, at in zip(h, ("07:00", "07:01", "07:10")):
            step["at"] = f"2026-11-04T{at}:00Z"
        found = self.p(self.entry(h))
        self.assertTrue(any("dated before its review was reported" in x for x in found), found)


class ReviewRecordFixTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, rec):
        return review.problems(rec, self.fx.root)

    def test_impartial_is_not_partial(self):
        rec = self.fx.code_review()
        rec["independence"] = "complete and impartial"
        self.assertTrue(any("independence" in x for x in self.p(rec)))

    def test_reported_before_launch(self):
        rec = self.fx.code_review()
        rec["reviewer"]["reported_at"] = "2026-11-04T06:00:00Z"
        self.assertTrue(any("reported_at" in x for x in self.p(rec)))

    def test_fixed_in_must_be_a_new_file_inside_the_repository(self):
        for target in ("./cand.py", "/etc/hosts", "sub/../cand.py"):
            with self.subTest(target):
                rec = self.fx.code_review()
                rec["findings"][0].update(fixed=True, fixed_in=target)
                self.assertTrue(any("fixed_in" in x or "new file" in x for x in self.p(rec)), self.p(rec))

    def test_outcome_must_match_the_result_file(self):
        rec = self.fx.batch_review()
        (self.fx.root / "result.json").write_text(json.dumps(
            {"schema": review.RESULT_SCHEMA, "outcome": "failed", "batch": {"sha256": self.fx.h["batch.json"]},
             "candidate": {"sha256": self.fx.h["cand.py"]}}), encoding="utf-8")
        self.assertTrue(any("does not match the result file" in x for x in self.p(rec)), self.p(rec))
        (self.fx.root / "result.json").write_text(json.dumps({"outcome": "passed"}), encoding="utf-8")
        self.assertTrue(any("is not a tbs.review-batch-result" in x for x in self.p(rec)), self.p(rec))

    def test_bad_types_are_problems_not_crashes(self):
        for field, value in (("candidate", "cand.py"), ("brief", 3), ("reviewer", []), ("batch", [1])):
            with self.subTest(field):
                rec = self.fx.batch_review()
                rec[field] = value
                self.assertTrue(self.p(rec))
        rec = self.fx.code_review()
        rec["findings"] = ["F1"]
        self.assertTrue(self.p(rec))


class BatchScoreFixTest(unittest.TestCase):
    def setUp(self):
        from research.review import batch_score as bs
        self.bs = bs

    def batch(self, **item):
        it = {"id": "i", "artifact": "a", "check": {"kind": "required", "any_of": ["x"]}, "states_value": False}
        it.update(item)
        return {"schema": self.bs.BATCH_SCHEMA, "items": [it]}

    @staticmethod
    def reads(task, text):
        return [{"id": task["checks"][0]["id"], "passed": True, "view": "words"}]

    def test_a_control_exception_fails_the_batch(self):
        def boom(task, text):
            raise RuntimeError("v1")
        r = self.bs.score(self.batch(), self.reads, boom)
        self.assertEqual(r["outcome"], "failed")

    def test_the_limit_uses_the_unrounded_time(self):
        ticks = iter([0.0, 1.00004])
        r = self.bs.score(self.batch(states_value=True), self.reads, self.reads, clock=lambda: next(ticks))
        self.assertEqual(r["outcome"], "failed")

    def test_the_hard_stop_is_not_an_exception(self):
        self.assertFalse(issubclass(self.bs._Stop, Exception))
        self.assertTrue(issubclass(self.bs._Stop, BaseException))

    def test_items_need_a_string_id(self):
        b = self.batch()
        del b["items"][0]["id"]
        self.assertTrue(self.bs.format_problems(b))
        self.assertTrue(self.bs.format_problems(self.batch(id=["i"])))

    def test_only_checker_v2_is_scored(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.json"
            b = self.batch()
            pool_file = "research/candidates/pool.json"
            b["candidate"] = {"file": pool_file, "sha256": self.bs.sha256_file(self.bs.ROOT / pool_file)}
            p.write_text(json.dumps(b), encoding="utf-8")
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                code = self.bs.main([str(p), "--out", str(Path(d) / "r.json")])
            self.assertEqual(code, 2)
            self.assertFalse((Path(d) / "r.json").exists())


class FrozenFixTest(unittest.TestCase):
    def test_malformed_registries_are_problems_not_crashes(self):
        from research import frozen
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "REC.md").write_bytes(b"\xff\xfe not utf-8")
            (root / "a.py").write_text("x\n", encoding="utf-8")
            import hashlib
            digest = hashlib.sha256(b"x\n").hexdigest()
            cases = [
                [1, 2],
                {"schema": frozen.SCHEMA, "entries": [{"path": ["a.py"]}]},
                {"schema": frozen.SCHEMA, "entries": [{"path": "a\x00.py", "sha256": digest, "kind": "module",
                                                       "frozen_by": "x", "stated": []}]},
                {"schema": frozen.SCHEMA, "entries": [{"path": "a.py", "sha256": digest, "kind": "module",
                                                       "frozen_by": "x",
                                                       "stated": [{"record": "REC.md", "digits": 8}]}]},
                {"schema": frozen.SCHEMA, "entries": [{"path": "a.py", "sha256": digest, "kind": "module",
                                                       "frozen_by": "x",
                                                       "stated": [{"record": "R\x00.md", "digits": 8}]}]},
            ]
            for reg in cases:
                with self.subTest(reg=str(reg)[:40]):
                    found = frozen.problems(reg, root)
                    self.assertTrue(found)


if __name__ == "__main__":
    unittest.main()
