import re
import unittest
from pathlib import Path

from research.experiments import call_costs
from research.experiments import summary_numbers as sn

REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "reports/CYCLE_01.md"


def bump_last_digit(text: str) -> str:
    i = max(i for i, ch in enumerate(text) if ch.isdigit())
    return text[:i] + str((int(text[i]) + 1) % 10) + text[i + 1:]


class HelpersTest(unittest.TestCase):
    def test_same_uses_the_texts_precision(self):
        self.assertTrue(sn.same(16.806, "16.8"))
        self.assertTrue(sn.same(16.806, "17"))
        self.assertTrue(sn.same(16.806, "16.81"))
        self.assertFalse(sn.same(16.806, "16.80"))
        self.assertTrue(sn.same(175.624081, "175.62"))
        self.assertFalse(sn.same(4.418, "4.5"))

    def test_summary_section_is_cut_at_the_next_level_2_heading_and_unwrapped(self):
        text = "# R\n\n## Cycle 1 summary\n\n- a\n  b\n\n### Sub\nc\n## 1. Next\nd\n"
        self.assertEqual(sn.summary_section(text), "- a b ### Sub c")
        self.assertEqual(sn.summary_section("# R\n## Other\n"), "")

    def test_per_experiment_agrees_with_call_costs(self):
        tally = call_costs.tally()
        mine = sn.per_experiment()
        for name, acc in tally["experiments"].items():
            for key in ("calls", "errors", "input_tokens", "output_tokens"):
                self.assertEqual(mine[name]["calls"][key], acc[key], (name, key))
            self.assertAlmostEqual(mine[name]["calls"]["cost_usd"], acc["cost_usd"], places=9)
        self.assertEqual({n for n, s in mine.items() if s["calls"]["calls"]}, set(tally["experiments"]))
        smoke = sum(s["smoke"]["calls"] for s in mine.values())
        self.assertEqual(smoke, tally["smoke"]["calls"])


class CycleOneSummaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = sn.Records()
        cls.summary = sn.summary_section(REPORT.read_text(encoding="utf-8"))

    def check(self, summary: str):
        return sn.check_text("## Cycle 1 summary\n" + summary, self.records)

    def test_committed_summary_states_the_records(self):
        found, problems = self.check(self.summary)
        self.assertEqual(problems, [])
        self.assertEqual(found, [name for name, _, _ in sn.CLAIMS])

    def test_every_stated_figure_is_checked(self):
        for name, pattern, _ in sn.CLAIMS:
            m = re.search(pattern, self.summary)
            for group in m.re.groupindex:
                s, e = m.span(group)
                mutated = self.summary[:s] + bump_last_digit(m[group]) + self.summary[e:]
                _, problems = self.check(mutated)
                self.assertTrue(problems, f"{name}.{group}: changing {m[group]!r} went unnoticed")

    def test_session_14s_ranking_error_is_caught(self):
        # Session 14's summary named EXP-0007 ($1.33) as the third largest; EXP-0008 costs $1.36.
        wrong = self.summary.replace("EXP-0008 ($1.36)", "EXP-0007 ($1.33)")
        self.assertNotEqual(wrong, self.summary)
        _, problems = self.check(wrong)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("largest_experiments: the three largest are"))


if __name__ == "__main__":
    unittest.main()
