import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import combine_check as cc


def _filler(n, start=0):
    return " ".join(f"w{start + i}" for i in range(n))


class WindowTests(unittest.TestCase):
    def test_word_index_counts_words_before_a_match(self):
        text = "alpha beta gamma delta"
        self.assertEqual(cc.word_index(text, text.find("alpha")), 0)
        self.assertEqual(cc.word_index(text, text.find("gamma")), 2)
        self.assertEqual(cc.word_index(text, text.find("amma")), 2)   # starts inside "gamma"

    def test_positions_are_case_insensitive_and_find_every_occurrence(self):
        text = "Rate is 5. later the RATE IS 5 again"
        self.assertEqual(cc.positions(text, "rate is 5"), [0, 5])
        self.assertEqual(cc.positions(text, "absent"), [])
        self.assertEqual(cc.positions(text, ""), [])

    def test_min_window_uses_the_closest_occurrences(self):
        self.assertEqual(cc.min_window([[0, 500], [490], [700]]), 210)
        self.assertEqual(cc.min_window([[0], [10], [20]]), 20)
        self.assertEqual(cc.min_window([[5], [5]]), 0)
        self.assertIsNone(cc.min_window([[1], []]))
        self.assertIsNone(cc.min_window([]))

    def test_number_tokens_skip_identifiers_and_drop_separators(self):
        nums = cc.number_tokens("v2 runs on etl_01 with 4,200 merchants, 20s timeout and 2.5 GB")
        self.assertEqual(nums, {"4200", "20", "2.5"})
        self.assertEqual(cc.number_tokens("6.0"), {"6"})


def _task(windows_ok=True):
    """A task that meets PILOT_SPEC when windows_ok, with facts planted at known word offsets."""
    parts = [_filler(10), "FACTA", _filler(400, 10), "FACTB", _filler(400, 410), "FACTC",
             _filler(400, 810), "FACTD", _filler(1000, 1210)]
    if not windows_ok:
        parts = [_filler(10), "FACTA FACTB FACTC FACTD", _filler(2200, 10)]
    prose = " ".join(parts)
    qs = []
    for i in range(12):
        ev = ["FACTA", "FACTB", "FACTC"] + (["FACTD"] if i < 6 else [])
        typ = "options" if i < 3 else "number" if i < 6 else "option"
        gold = ["a"] if typ == "options" else 99999 if typ == "number" else "a"
        qs.append({"id": f"q{i + 1}", "kind": "combine", "type": typ, "gold": gold, "evidence": ev,
                   "trap_evidence": ["FACTD"] if i >= 8 else []})
    for j, kind in enumerate(["direct", "direct", "superseded", "superseded", "distractor",
                              "distractor", "unknown", "unknown"]):
        qs.append({"id": f"q{13 + j}", "kind": kind, "type": "option",
                   "gold": "UNKNOWN" if kind == "unknown" else "a",
                   "evidence": [] if kind == "unknown" else ["FACTA"],
                   "trap_evidence": ["FACTB"] if kind in ("superseded", "distractor") else []})
    return {"id": "C09-test", "prose": prose, "questions": qs}


class CheckTaskTests(unittest.TestCase):
    def test_a_task_meeting_the_spec_has_no_issues(self):
        r = cc.check_task(_task())
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["kinds"], {"combine": 12, "direct": 2, "superseded": 2,
                                      "distractor": 2, "unknown": 2})
        deep = [q for q in r["combine"] if q["evidence"] >= 4]
        self.assertEqual(len(deep), 6)
        self.assertEqual({q["window"] for q in deep}, {1203})      # FACTA at 10, FACTD at 1213
        self.assertEqual({q["window"] for q in r["combine"] if q["evidence"] == 3}, {802})

    def test_facts_stated_together_fail_the_window_rule(self):
        r = cc.check_task(_task(windows_ok=False))
        self.assertEqual(sum("evidence window is" in i for i in r["issues"]), 12)

    def test_mix_counts_missing_evidence_and_length(self):
        t = _task()
        t["questions"][0]["evidence"] = ["FACTA", "not in thread", "FACTC"]
        t["questions"][1]["evidence"] = ["FACTA", "FACTC"]
        for q in t["questions"][8:12]:
            q["trap_evidence"] = []
        r = cc.check_task(t)
        joined = "\n".join(r["issues"])
        self.assertIn("C09-test:q1: evidence not in the thread: ['not in thread']", joined)
        self.assertIn("C09-test:q2: 2 evidence strings, need 3", joined)
        self.assertIn("0 combine questions carrying trap_evidence, need 4", joined)
        short = dict(_task(), prose="FACTA FACTB FACTC FACTD")
        self.assertTrue(any("words, need 2000 to 2600" in i for i in cc.check_task(short)["issues"]))
        fewer = dict(_task(), questions=_task()["questions"][:19])
        issues = cc.check_task(fewer)["issues"]
        self.assertIn("C09-test: 19 questions, need 20", issues)
        self.assertIn("C09-test: 1 unknown questions, need 2", issues)

    def test_numeric_gold_seen_in_the_thread_is_a_warning_not_an_issue(self):
        t = _task()
        t["prose"] += " the answer is 99999 already"
        r = cc.check_task(t)
        self.assertEqual(r["issues"], [])
        self.assertEqual(len(r["warnings"]), 3)                     # the three number questions

    def test_check_file_and_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            good, bad = Path(d, "good.json"), Path(d, "bad.json")
            good.write_text(json.dumps({"tasks": [_task()]}))
            bad.write_text(json.dumps({"tasks": [_task(windows_ok=False)]}))
            self.assertTrue(cc.check_file(good)["ok"])
            self.assertFalse(cc.check_file(bad)["ok"])
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cc.main([str(good)]), 0)
                self.assertEqual(cc.main([str(bad)]), 2)


if __name__ == "__main__":
    unittest.main()
