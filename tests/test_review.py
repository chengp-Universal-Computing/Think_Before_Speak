"""ADR-0005 §2: review records (tbs.review/0.1) and their validator, with planted faults."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from research import review
from research.review import __main__ as review_cli


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class Fixture:
    """A temporary tree with a candidate, a template, a brief and a batch."""

    def __init__(self, root: Path):
        self.root = root
        files = {"cand.py": b"x = 1\n", "BRIEF.md": b"template\n", "b1.md": b"brief\n",
                 "batch.json": b"{\"items\": []}\n", "cand_0_3.py": b"x = 3\n"}
        files["result.json"] = json.dumps({"schema": review.RESULT_SCHEMA, "outcome": "passed",
                                           "scored_at": "2026-11-04T07:50:00Z",
                                           "summary": {"false_readings": [], "contract_violations": [],
                                                       "faults": []},
                                           "batch": {"sha256": _sha(files["batch.json"])},
                                           "candidate": {"sha256": _sha(files["cand.py"])}}).encode()
        for name, data in files.items():
            (root / name).write_bytes(data)
        self.h = {name: _sha(data) for name, data in files.items()}

    def code_review(self) -> dict:
        return {
            "schema": review.SCHEMA, "id": "REV-0001", "duty": "code_review",
            "candidate": {"pool_id": "cand", "file": "cand.py", "sha256": self.h["cand.py"]},
            "brief": {"template": "BRIEF.md", "template_version": review.BRIEF_VERSION,
                      "template_sha256": self.h["BRIEF.md"], "file": "b1.md", "sha256": self.h["b1.md"]},
            "reviewer": {"launched_at": "2026-11-04T07:00:00Z", "reported_at": "2026-11-04T07:30:00Z"},
            "status": "reported",
            "findings": [{"id": "F1", "class": "false_reading", "summary": "reads a comment",
                          "reproduced": True, "fixed": False}],
            "independence": "partial: the same model family",
        }

    def batch_review(self, tier: str = "committed") -> dict:
        rec = self.code_review()
        rec.update(id="REV-0002", duty="batch", findings=[])
        rec["batch"] = {"file": "batch.json", "sha256": self.h["batch.json"], "tier": tier,
                        "fixed_at": "2026-11-04T07:40:00Z", "commit": "abc1234" if tier == "committed" else None,
                        "first_run_at": "2026-11-04T07:50:00Z", "outcome": "passed", "result": "result.json"}
        return rec


class ReviewRecordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, rec, git=None):
        return review.problems(rec, self.fx.root, git=git)

    def test_clean_records_pass(self):
        self.assertEqual(self.p(self.fx.code_review()), [])
        self.assertEqual(self.p(self.fx.batch_review()), [])
        self.assertEqual(self.p(self.fx.batch_review("hash_and_time")), [])

    def test_planted_faults(self):
        def finding(**kw):
            return lambda r: r["findings"][0].update(**kw)
        cases = {
            "schema": lambda r: r.update(schema="tbs.review/0.0"),
            "id must look": lambda r: r.update(id="R1"),
            "duty must be": lambda r: r.update(duty="opinion"),
            "pool_id": lambda r: r["candidate"].update(pool_id=""),
            "template_version": lambda r: r["brief"].update(template_version="tbs.review-brief/9"),
            "launched_at": lambda r: r["reviewer"].update(launched_at="07:00"),
            "reported_at": lambda r: r["reviewer"].pop("reported_at"),
            "status must be": lambda r: r.update(status="done"),
            "independence": lambda r: r.update(independence="independent"),
            "class must be": finding(**{"class": "bug"}),
            "reproduced must be": finding(reproduced="yes"),
            "fixed without being reproduced": finding(reproduced=False, fixed=True, fixed_in="cand_0_3.py"),
            "a fix must name a new file": finding(fixed=True, fixed_in="cand.py"),
            "fixed_in nope.py is missing": finding(fixed=True, fixed_in="nope.py"),
            "only a batch review has a batch": lambda r: r.update(batch={}),
            "not_reported: a review whose report never arrived": lambda r: r.update(status="not_reported"),
        }
        for needle, plant in cases.items():
            with self.subTest(needle):
                rec = copy.deepcopy(self.fx.code_review())
                plant(rec)
                found = self.p(rec)
                self.assertTrue(any(needle in x for x in found), found)

    def test_changed_files_fail(self):
        for name, what in (("cand.py", "candidate"), ("BRIEF.md", "brief template"), ("b1.md", "filled brief")):
            with self.subTest(name):
                fx = Fixture(Path(self.tmp.name))
                (fx.root / name).write_bytes(b"edited\n")
                self.assertTrue(any(what in x and "changed" in x for x in review.problems(fx.code_review(), fx.root)))

    def test_fix_in_a_new_file_is_allowed(self):
        rec = self.fx.code_review()
        rec["findings"][0].update(fixed=True, fixed_in="cand_0_3.py")
        self.assertEqual(self.p(rec), [])

    def test_not_reported_record_holds_but_does_not_count(self):
        rec = self.fx.code_review()
        rec.update(status="not_reported", findings=[])
        rec["reviewer"].pop("reported_at")
        self.assertEqual(self.p(rec), [])
        self.assertFalse(review.counts_as_review(rec))
        self.assertTrue(review.counts_as_review(self.fx.code_review()))

    def test_batch_faults(self):
        cases = {
            "tier must be": lambda b: b.update(tier="trusted"),
            "fixed_at must be": lambda b: b.update(fixed_at=None),
            "first run must come after": lambda b: b.update(first_run_at="2026-11-04T07:39:00Z"),
            "outcome must be": lambda b: b.update(outcome="ok"),
            "an outcome needs first_run_at": lambda b: b.update(first_run_at=None),
            "an outcome needs a result file": lambda b: b.update(result="missing.json"),
            "names the commit": lambda b: b.update(commit=None),
            "batch.json has changed": lambda b: b.update(sha256=_sha(b"other")),
        }
        for needle, plant in cases.items():
            with self.subTest(needle):
                rec = self.fx.batch_review()
                plant(rec["batch"])
                found = self.p(rec)
                self.assertTrue(any(needle in x for x in found), found)
        rec = self.fx.batch_review("hash_and_time")
        rec["batch"]["commit"] = "abc1234"
        self.assertTrue(any("hash_and_time names no commit" in x for x in self.p(rec)))
        rec = self.fx.batch_review()
        rec.pop("batch")
        self.assertTrue(any("needs a batch object" in x for x in self.p(rec)))

    def test_a_batch_awaiting_its_commit_holds_and_does_not_count(self):
        rec = self.fx.batch_review()
        rec["batch"].update(commit=None, first_run_at=None, outcome=None, result=None)
        self.assertEqual(self.p(rec), [])
        self.assertFalse(review.batch_passed(rec))

    def test_only_a_committed_passed_batch_counts(self):
        self.assertTrue(review.batch_passed(self.fx.batch_review()))
        self.assertFalse(review.batch_passed(self.fx.batch_review("hash_and_time")))
        failed = self.fx.batch_review()
        failed["batch"]["outcome"] = "failed"
        self.assertFalse(review.batch_passed(failed))
        self.assertFalse(review.batch_passed(self.fx.code_review()))

    def test_git_checks_for_the_committed_tier(self):
        good = self.fx.h["batch.json"]
        before = datetime(2026, 11, 4, 7, 45, tzinfo=timezone.utc)
        after = datetime(2026, 11, 4, 7, 55, tzinfo=timezone.utc)
        self.assertEqual(self.p(self.fx.batch_review(), git=lambda c, f: (True, good, before)), [])
        cases = {
            "not an ancestor": (False, good, before),
            "does not hold the batch": (True, _sha(b"x"), before),
            "not before the first run": (True, good, after),
        }
        for needle, answer in cases.items():
            with self.subTest(needle):
                found = self.p(self.fx.batch_review(), git=lambda c, f, a=answer: a)
                self.assertTrue(any(needle in x for x in found), found)

    def test_parse_time(self):
        self.assertIsNotNone(review.parse_time("2026-11-04T07:00:00Z"))
        for bad in ("2026-11-04T07:00:00", "07:00Z", None, 5):
            self.assertIsNone(review.parse_time(bad))


class RepositoryRecordsTest(unittest.TestCase):
    def test_committed_records_hold(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = review_cli.main(["check"])
        self.assertEqual(code, 0, buf.getvalue())

    def test_template_and_briefs_exist(self):
        base = review.ROOT / "research" / "review"
        self.assertIn(review.BRIEF_VERSION, (base / "BRIEF.md").read_text(encoding="utf-8"))
        for p in sorted((base / "briefs").glob("REV-*.md")):
            self.assertIn("research/review/BRIEF.md", p.read_text(encoding="utf-8"), p.name)


if __name__ == "__main__":
    unittest.main()
