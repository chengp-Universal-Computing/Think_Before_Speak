import json
import unittest
from pathlib import Path

from research.benchmarks.clar_relabel import GOLD
from research.experiments import exp_0008 as ex

EXP4 = Path(__file__).resolve().parents[1] / "research/experiments/EXP-0004"


def _row(task, arm, rep, tokens, clarify, error=""):
    return {"task": task, "arm": arm, "repeat": rep, "input_tokens": tokens, "clarify": clarify,
            "error": error, "parsed": not error}


class CalibrationTests(unittest.TestCase):
    def test_empty_handoff_prompt_and_token_arithmetic(self):
        from research.benchmarks.paired_handoff import Reply, TASKS_V2, build_prompt, load_tasks
        from research.experiments import exp_0008_calibrate as cal
        tasks = load_tasks(TASKS_V2)[:2]
        p = cal.empty_prompt(tasks[0])
        self.assertIn("=== HANDOFF START ===\n\n=== HANDOFF END ===", p)
        tail = lambda s: s.split("=== HANDOFF END ===")[1]
        self.assertEqual(tail(p), tail(build_prompt(tasks[0], "tbs_md")))
        calib = cal.calibrate(tasks, lambda prompt, t: Reply("{}", input_tokens=1000 + len(t["id"])))
        self.assertEqual([r["input_tokens"] for r in calib], [1000 + len(t["id"]) for t in tasks])
        a, b = (t["id"] for t in tasks)
        run = [{"task": a, "arm": "tbs_md", "input_tokens": 1000 + len(a) + 700, "error": ""},
               {"task": a, "arm": "prose_digest", "input_tokens": 1000 + len(a) + 340, "error": ""},
               {"task": a, "arm": "prose_digest", "input_tokens": 1000 + len(a) + 360, "error": ""},
               {"task": b, "arm": "tbs_md", "input_tokens": 1000 + len(b) + 600, "error": ""},
               {"task": b, "arm": "prose_digest", "input_tokens": 1000 + len(b) + 300, "error": ""},
               {"task": b, "arm": "tbs_md", "input_tokens": 0, "error": "timeout"}]
        r = cal.handoff_tokens(run, calib)
        self.assertEqual(r["arms"]["tbs_md"]["handoff_tokens_mean"], 650.0)       # (700 + 600) / 2
        self.assertEqual(r["arms"]["prose_digest"]["handoff_tokens_mean"], 325.0)  # (350 + 300) / 2
        self.assertEqual(r["tbs_md_over_prose_digest"], 2.0)


class Exp0008AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.gold = json.loads(GOLD.read_text(encoding="utf-8"))["tasks"]

    def test_reproduces_exp_0006_on_exp_0004_rows(self):
        # The same analysis code must give EXP-0006's recorded v2b numbers on EXP-0004's rows.
        want = {"opus": ((1, 3, 16), {"prose": 19, "tbs_md": 20, "tbs_json": 19}),
                "haiku": ((2, 5, 13), {"prose": 11, "tbs_md": 15, "tbs_json": 13})}
        for model, (wlt, unneeded) in want.items():
            rows = json.loads((EXP4 / f"{model}.json").read_text(encoding="utf-8"))["rows"]
            r = ex.analyse(rows, self.gold)
            c = r["comparisons"]["tbs_md_vs_prose"]["clarification_errors_paired_v2b"]
            self.assertEqual((c["wins"], c["losses"], c["ties"]), wlt, model)
            self.assertEqual({a: v["clar_v2b"]["unneeded"] for a, v in r["arms"].items()}, unneeded)
            tok = r["comparisons"]["tbs_md_vs_prose"]["input_tokens"]
            self.assertAlmostEqual(tok["mean_rel_diff"], -0.025, delta=0.001)  # EXP-0004: -2.5%

    def test_markdown_tables_come_from_the_analysis(self):
        rows = json.loads((EXP4 / "opus.json").read_text(encoding="utf-8"))["rows"]
        md = ex.markdown({"opus": ex.analyse(rows, self.gold)})
        self.assertIn("| opus | tbs_md | 1.000 | 0.000 | 2245.1 |", md)
        self.assertIn("| opus | tbs_md vs prose | 2 / 8, p=0.1094 | -57.5 | -2.49% |", md)
        self.assertIn("1/3/16, p=0.625 |", md)

    def test_token_comparison_and_error_exclusion(self):
        rows = [_row("T01-upgrade-proration", "tbs_md", 0, 120, []),
                _row("T01-upgrade-proration", "prose_digest", 0, 100, []),
                _row("T02-mobile-release", "tbs_md", 0, 90, []),
                _row("T02-mobile-release", "prose_digest", 0, 100, []),
                _row("T02-mobile-release", "tbs_md", 1, 0, [], error="timeout"),
                _row("T02-mobile-release", "prose_digest", 1, 100, ["c1"])]
        tc = ex.token_comparison(rows, "tbs_md", "prose_digest")
        self.assertEqual((tc["tbs_md_more"], tc["tbs_md_less"], tc["tasks"]), (1, 1, 2))
        self.assertEqual(tc["per_task_diff"], {"T01-upgrade-proration": 20.0, "T02-mobile-release": -10.0})
        self.assertEqual(ex.bad_pairs(rows, ("tbs_md", "prose_digest")), {("T02-mobile-release", 1)})
        for r in rows:
            r.update(correct=0, total=0, known_correct=0, known_total=0, fabrications=0,
                     unknown_total=0, false_unknowns=0, clarifying_questions=0, handoff_chars=0,
                     output_tokens=0, seconds=0.0, cost_usd=0.0, clar_tp=0, clar_fp=0, clar_fn=0,
                     by_kind={})
        res = ex.analyse(rows, self.gold)
        cmp_ = res["comparisons"]["tbs_md_vs_prose_digest"]
        self.assertEqual(cmp_["dropped_pairs"], ["T02-mobile-release#1"])
        self.assertEqual(res["errors"], 1)
        self.assertEqual(res["unneeded_by_item"]["prose_digest"], {"T02:c1": 1})


if __name__ == "__main__":
    unittest.main()
