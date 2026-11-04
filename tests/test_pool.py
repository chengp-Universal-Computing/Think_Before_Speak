"""ADR-0005 §4: the candidate pool and its validator, with planted faults."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from research import pool, review
from tests.test_review import Fixture

PREREG = "research/experiments/PREREG.md"


class StepRuleTest(unittest.TestCase):
    def test_ladder_steps(self):
        for a, b in zip(pool.LADDER, pool.LADDER[1:]):
            self.assertIsNone(pool.step_error(a, b, "primary"), (a, b))
        self.assertIsNotNone(pool.step_error("built", "reviewed", "primary"))
        self.assertIsNotNone(pool.step_error("scored", "frozen", "primary"))

    def test_second_scorer_may_skip_the_batch_only(self):
        self.assertIsNone(pool.step_error("reviewed", "preregistered", "second_scorer"))
        self.assertIsNotNone(pool.step_error("reviewed", "preregistered", "primary"))
        self.assertIsNotNone(pool.step_error("frozen", "preregistered", "second_scorer"))

    def test_ends(self):
        for s in pool.LADDER:
            self.assertIsNone(pool.step_error(s, "rejected", "primary"))
            self.assertIsNone(pool.step_error(s, "retired", "primary"))
        self.assertIsNone(pool.step_error("scored", "promoted", "primary"))
        for s in pool.LADDER[:-1]:
            self.assertIsNotNone(pool.step_error(s, "promoted", "second_scorer"))
        for end in pool.ENDS:
            self.assertIsNotNone(pool.step_error(end, "retired", "primary"))


class PoolFaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.fx = Fixture(self.root)
        (self.root / "ctrl.py").write_text("x = 0\n", encoding="utf-8")
        (self.root / "REC.md").write_text("frozen\n", encoding="utf-8")
        (self.root / "research" / "experiments").mkdir(parents=True)
        (self.root / PREREG).write_text(f"second scorer at {self.fx.h['cand.py'][:16]}\n", encoding="utf-8")
        (self.root / "OWNER.md").write_text("approved\n", encoding="utf-8")
        recs = self.root / "research" / "review" / "records"
        recs.mkdir(parents=True)
        (recs / "REV-0001.json").write_text(json.dumps(self.fx.code_review()), encoding="utf-8")
        (recs / "REV-0002.json").write_text(json.dumps(self.fx.batch_review()), encoding="utf-8")
        (recs / "REV-0003.json").write_text(json.dumps(dict(self.fx.batch_review("hash_and_time"), id="REV-0003")),
                                            encoding="utf-8")
        import hashlib
        self.ctrl = {"file": "ctrl.py", "sha256": hashlib.sha256(b"x = 0\n").hexdigest()}

    def tearDown(self):
        self.tmp.cleanup()

    def entry(self, steps, role="primary"):
        return {"id": "cand", "kind": "evaluator", "role": role, "file": "cand.py",
                "sha256": self.fx.h["cand.py"], "control": dict(self.ctrl), "status": steps[-1]["status"],
                "history": steps}

    def step(self, status, minute, evidence=("REC.md",), **kw):
        return dict({"status": status, "at": f"2026-11-04T08:{minute:02d}:00Z", "evidence": list(evidence)}, **kw)

    def full(self):
        R = "research/review/records/"
        return [self.step("built", 0), self.step("frozen", 1), self.step("reviewed", 2, [R + "REV-0001.json"]),
                self.step("batch_passed", 3, [R + "REV-0002.json"]), self.step("preregistered", 4, [PREREG]),
                self.step("scored", 5), self.step("promoted", 6, ["REC.md"], owner_approval="OWNER.md")]

    def p(self, *entries):
        when = datetime(2026, 11, 4, 7, 45, tzinfo=timezone.utc)  # before the fixture's first run, 07:50
        return pool.problems({"schema": pool.SCHEMA, "candidates": list(entries)}, self.root,
                             git=lambda commit, path: (True, self.fx.h["batch.json"], when))

    def test_a_full_legal_history_passes(self):
        self.assertEqual(self.p(self.entry(self.full())), [])

    def test_second_scorer_path(self):
        h = self.full()[:3] + [self.step("preregistered", 4, [PREREG])]
        self.assertEqual(self.p(self.entry(h, role="second_scorer")), [])
        self.assertTrue(any("only a second_scorer" in x for x in self.p(self.entry(h))))

    def test_admitted_first_step(self):
        e = self.entry([self.step("rejected", 0, admitted=True, basis="EXP-0032")])
        self.assertEqual(self.p(e), [])
        for st in ("batch_passed", "promoted"):
            bad = self.entry([self.step(st, 0, admitted=True, basis="x")])
            self.assertTrue(any("cannot be admitted" in x for x in self.p(bad)), st)
        nobasis = self.entry([self.step("frozen", 0, admitted=True)])
        self.assertTrue(any("states its basis" in x for x in self.p(nobasis)))
        late = self.entry([self.step("built", 0), self.step("frozen", 1, admitted=True, basis="x")])
        self.assertTrue(any("only the first step" in x for x in self.p(late)))

    def test_planted_faults(self):
        R = "research/review/records/"
        cases = {
            "duplicate id": lambda: [self.entry(self.full()), self.entry(self.full())],
            "kind must be": lambda: [dict(self.entry(self.full()), kind="model")],
            "role must be": lambda: [dict(self.entry(self.full()), role="judge")],
            "is not the last step": lambda: [dict(self.entry(self.full()), status="scored")],
            "starts at built": lambda: [self.entry([self.step("frozen", 0)])],
            "not a legal step": lambda: [self.entry([self.step("built", 0), self.step("reviewed", 1, [R + "REV-0001.json"])])],
            "out of time order": lambda: [self.entry([self.step("built", 5), self.step("frozen", 1)])],
            "evidence 'NONE.md' is missing": lambda: [self.entry([self.step("built", 0, ["NONE.md"])])],
            "evidence must be": lambda: [self.entry([self.step("built", 0, [])])],
            "reviewed needs": lambda: [self.entry(self.full()[:2] + [self.step("reviewed", 2)])],
            "batch_passed needs": lambda: [self.entry(self.full()[:3] + [self.step("batch_passed", 3, [R + "REV-0003.json"])])],
            "states the candidate's hash": lambda: [self.entry(self.full()[:4] + [self.step("preregistered", 4)])],
            "owner approval": lambda: [self.entry(self.full()[:6] + [self.step("promoted", 6)])],
            "promoted needs batch_passed": lambda: [self.entry(
                [self.step("scored", 0, admitted=True, basis="x"), self.step("promoted", 1, owner_approval="OWNER.md")])],
            "nothing follows": lambda: [self.entry([self.step("rejected", 0, admitted=True, basis="x"), self.step("retired", 1)])],
            "no control_note": lambda: [dict(self.entry(self.full()), control=None)],
        }
        for needle, build in cases.items():
            with self.subTest(needle):
                found = self.p(*build())
                self.assertTrue(any(needle in x for x in found), found)

    def test_changed_files(self):
        (self.root / "ctrl.py").write_text("x = -1\n", encoding="utf-8")
        self.assertTrue(any("control has changed" in x for x in self.p(self.entry(self.full()))))
        (self.root / "cand.py").write_text("x = 9\n", encoding="utf-8")
        self.assertTrue(any("changed since it was frozen" in x for x in self.p(self.entry(self.full()))))
        built = self.entry([self.step("built", 0)])
        self.assertFalse(any("changed since" in x for x in self.p(built)))

    def test_a_review_of_another_hash_does_not_count(self):
        e = self.entry(self.full()[:3])
        e["sha256"] = self.fx.h["cand_0_3.py"]
        e["file"] = "cand_0_3.py"
        self.assertTrue(any("reviewed needs" in x for x in self.p(e)))

    def test_cited_review_records_are_validated(self):
        recs = self.root / "research" / "review" / "records"
        bad = self.fx.code_review()
        bad["independence"] = "full"
        (recs / "REV-0001.json").write_text(json.dumps(bad), encoding="utf-8")
        self.assertTrue(any("REV-0001.json: independence" in x for x in self.p(self.entry(self.full()))))

    def test_batch_passed_cannot_hold_without_the_git_check(self):
        found = pool.problems({"schema": pool.SCHEMA, "candidates": [self.entry(self.full())]}, self.root)
        self.assertTrue(any("needs the git check" in x for x in found), found)

    def test_schema(self):
        self.assertEqual(pool.problems({"schema": "x"}, self.root), [f"schema is not {pool.SCHEMA!r}"])
        self.assertEqual(pool.problems({"schema": pool.SCHEMA, "candidates": []}, self.root),
                         ["candidates: missing or empty"])


class RepositoryPoolTest(unittest.TestCase):
    # Runner session 59: research.pool check verifies committed batches against git history, which a
    # git archive export (research.install_check) does not have. There the test is skipped with this
    # reason, and the installation check names it among the skipped tests (ADR-0006 §6).
    @unittest.skipUnless((pool.ROOT / ".git").exists(),
                         "needs git history: research.pool check verifies committed batches with git, "
                         "and this tree has no .git (an export)")
    def test_committed_pool_holds(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = pool.main(["check"])
        self.assertEqual(code, 0, buf.getvalue())

    def test_initial_pool(self):
        got = {c["id"]: c["status"] for c in pool.load()["candidates"]}
        self.assertEqual(got.get("forbidden_use_0_1"), "rejected")
        self.assertEqual(got.get("checker_v2_0_1"), "retired")
        # Session 42: REV-0002's held-back batch (committed tier) failed, so 0.2 is rejected (EXP-0035).
        self.assertEqual(got.get("checker_v2_0_2"), "rejected")
        self.assertNotIn("promoted", got.values())

    def test_checker_v2_0_2_rejection_rests_on_its_failed_batch(self):
        from research import review
        entry = next(c for c in pool.load()["candidates"] if c["id"] == "checker_v2_0_2")
        last = entry["history"][-1]
        self.assertEqual(last["status"], "rejected")
        self.assertIn("research/review/records/REV-0002.json", last["evidence"])
        rec = review.load(review.ROOT / "research/review/records/REV-0002.json")
        self.assertEqual(rec["batch"]["outcome"], "failed")
        self.assertEqual(rec["batch"]["tier"], "committed")
        self.assertFalse(review.batch_passed(rec))
        self.assertEqual([s["status"] for s in entry["history"]], ["frozen", "reviewed", "rejected"])

    def test_frozen_candidates_are_in_the_registry(self):
        from research import frozen
        listed = {e["path"]: e["sha256"] for e in frozen.load()["entries"]}
        for c in pool.load()["candidates"]:
            if c["status"] != "built":
                self.assertEqual(listed.get(c["file"]), c["sha256"], c["id"])


if __name__ == "__main__":
    unittest.main()
