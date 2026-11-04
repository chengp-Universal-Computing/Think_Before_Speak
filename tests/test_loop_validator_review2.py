"""Regression tests for the second-pass review of the validator fixes (EXP-0033, fourth Reviewer).

Each test is one of the Reviewer's inputs on which a fixed validator still crashed, accepted
what its spec forbids, or rejected what it allows.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from research import frozen, pool, review
from research.review import batch_score as bs
from tests.test_loop_validator_review import PoolReviewFixTest
from tests.test_review import Fixture

R = "research/review/records/"


class PoolSecondPassTest(PoolReviewFixTest):
    def test_cited_record_with_a_non_object_reviewer_is_a_problem_not_a_crash(self):
        for value in ("someone", ["a"]):
            with self.subTest(value):
                rec = self.fx.code_review()
                rec["reviewer"] = value
                self.write_rec("REV-0001.json", rec)
                self.assertTrue(self.p(self.entry(self.full())))

    def test_preregistration_must_be_a_top_level_exp_record(self):
        sub = self.root / "research" / "experiments" / "sub"
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "scratch.md").write_text(self.fx.h["cand.py"], encoding="utf-8")
        h = self.full()
        h[4] = self.step("preregistered", 4, ["research/experiments/sub/scratch.md"])
        self.assertTrue(any("preregistered needs" in x for x in self.p(self.entry(h))))

    def test_control_may_not_be_the_candidate_in_another_spelling_or_an_identical_copy(self):
        (self.root / "copy.py").write_bytes((self.root / "cand.py").read_bytes())
        for cfile in ("CAND.py", "copy.py"):
            with self.subTest(cfile):
                e = self.entry(self.full())
                if not (self.root / cfile).exists():
                    continue  # a case-sensitive file system: CAND.py is simply missing
                e["control"] = {"file": cfile, "sha256": self.fx.h["cand.py"]}
                self.assertTrue(any("control" in x for x in self.p(e)), self.p(e))


class ReviewSecondPassTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_independence_wordings(self):
        for text, ok in (("partial: same family", True), ("Independence is partial: same family", True),
                         ("The independence of this review is partial", True),
                         ("complete and impartial", False), ("full", False)):
            with self.subTest(text):
                rec = self.fx.code_review()
                rec["independence"] = text
                found = [x for x in review.problems(rec, self.fx.root) if "independence" in x]
                self.assertEqual(not found, ok, found)

    def test_fixed_in_may_not_be_the_candidate_in_another_spelling(self):
        if not (self.fx.root / "CAND.py").exists():
            self.skipTest("case-sensitive file system")
        rec = self.fx.code_review()
        rec["findings"][0].update(fixed=True, fixed_in="CAND.py")
        self.assertTrue(any("not the frozen candidate" in x for x in review.problems(rec, self.fx.root)))

    def test_a_result_scored_before_the_stated_first_run(self):
        rec = self.fx.batch_review()
        res = json.loads((self.fx.root / "result.json").read_text(encoding="utf-8"))
        res["scored_at"] = "2026-11-04T07:45:00Z"  # the record says the first run was at 07:50
        (self.fx.root / "result.json").write_text(json.dumps(res), encoding="utf-8")
        self.assertTrue(any("scored_at" in x for x in review.problems(rec, self.fx.root)))
        res.pop("scored_at")
        (self.fx.root / "result.json").write_text(json.dumps(res), encoding="utf-8")
        self.assertTrue(any("scored_at" in x for x in review.problems(rec, self.fx.root)))

    def test_a_result_whose_summary_contradicts_its_outcome(self):
        rec = self.fx.batch_review()
        res = json.loads((self.fx.root / "result.json").read_text(encoding="utf-8"))
        res["summary"] = {"false_readings": ["i1"], "contract_violations": [], "faults": []}
        (self.fx.root / "result.json").write_text(json.dumps(res), encoding="utf-8")
        self.assertTrue(any("summary" in x for x in review.problems(rec, self.fx.root)))


class BatchScoreSecondPassTest(unittest.TestCase):
    def batch(self, **check):
        c = {"kind": "required", "any_of": ["x"]}
        c.update(check)
        return {"schema": bs.BATCH_SCHEMA, "items": [{"id": "i", "artifact": "a", "check": c,
                                                       "states_value": True}]}

    def test_a_bad_regex_is_a_format_problem(self):
        self.assertTrue(any("regex" in x for x in bs.format_problems(self.batch(any_of=["("]))))

    def test_system_exit_in_a_checker_is_a_fault(self):
        def leave(task, text):
            raise SystemExit(0)
        ok = lambda task, text: [{"id": "i", "passed": True, "view": "text"}]
        r = bs.score(self.batch(), leave, ok)
        self.assertEqual(r["outcome"], "failed")
        self.assertEqual(r["summary"]["faults"], ["i"])

    def test_a_non_boolean_passed_is_a_fault(self):
        odd = lambda task, text: [{"id": "i", "passed": "false", "view": "words"}]
        ok = lambda task, text: [{"id": "i", "passed": False, "view": "text"}]
        r = bs.score(self.batch(), odd, ok)
        self.assertEqual(r["summary"]["faults"], ["i"])

    def test_scoring_off_the_main_thread_has_no_spurious_fault(self):
        import threading
        ok = lambda task, text: [{"id": "i", "passed": True, "view": "text"}]
        out = {}
        t = threading.Thread(target=lambda: out.update(r=bs.score(self.batch(), ok, ok)))
        t.start()
        t.join()
        self.assertEqual(out["r"]["summary"]["faults"], [])

    def test_a_non_json_batch_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.json"
            p.write_text("not json", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(bs.main([str(p), "--out", str(Path(d) / "r.json")]), 2)


class CliSecondPassTest(unittest.TestCase):
    def test_mains_report_malformed_files(self):
        with tempfile.TemporaryDirectory() as d:
            lst = Path(d) / "list.json"
            lst.write_text("[1, 2]", encoding="utf-8")
            bad = Path(d) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            for main, flag in ((frozen.main, "--registry"), (pool.main, "--pool")):
                for path in (lst, bad):
                    with self.subTest(main=main.__module__, path=path.name):
                        with redirect_stdout(io.StringIO()):
                            self.assertEqual(main(["check", flag, str(path)]), 1)


if __name__ == "__main__":
    unittest.main()
