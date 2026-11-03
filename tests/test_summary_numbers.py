import copy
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

    def test_summary_section_starts_with_the_status_paragraph(self):
        # The Status paragraph runs to the first blank line; only one before the heading is added.
        text = "# R\n\n**Status: a\nb.** c\n\nOther\n## Cycle 1 summary\n\n- d\n## 1. Next\ne\n"
        self.assertEqual(sn.summary_section(text), "**Status: a b.** c - d")
        self.assertEqual(sn.summary_section("## Cycle 1 summary\n- d\n\n**Status: x**\n## 1. N\n"), "- d **Status: x**")

    def test_session_lists_are_read_and_written_the_way_the_summary_writes_them(self):
        self.assertEqual(sn.session_list("1 and 9 to 14"), [1, 9, 10, 11, 12, 13, 14])
        self.assertEqual(sn.session_list("2, 4 and 5"), [2, 4, 5])
        self.assertEqual(sn.session_list("2 to 8"), list(range(2, 9)))
        self.assertEqual(sn.say([1, 9, 10, 11, 12, 13, 14]), "1 and 9 to 14")
        self.assertEqual(sn.say([2, 4, 5]), "2, 4 and 5")
        self.assertEqual(sn.say([7]), "7")
        self.assertEqual(sn.say([]), "none")
        for sessions in ([1, 2, 3], [1, 3, 4, 5, 9], [2, 4, 5], list(range(1, 16))):
            self.assertEqual(sn.session_list(sn.say(sessions)), sessions)
        self.assertEqual(sn.ints("3, 1 and 6"), [3, 1, 6])
        self.assertEqual(sn.tails("9 of 39, 27 of 110 and 20 of 111"), [(9, 39), (27, 110), (20, 111)])

    def test_problem_messages_give_shares_to_three_decimals(self):
        self.assertEqual(sn.percent(42_469_650, 260_846_199), "16.281%")
        self.assertEqual(sn.percent(1, 0), "undefined (no tokens)")

    def test_experiment_records_are_the_markdown_records(self):
        ids = sn.experiment_records()
        self.assertEqual(ids[:22], [f"EXP-{i:04d}" for i in range(1, 23)])  # Cycle 1
        self.assertEqual(ids, sorted(set(ids)))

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

    def match(self, claim: str) -> re.Match:
        return re.search(dict((name, p) for name, p, _ in sn.CLAIMS)[claim], self.summary)

    def test_a_partly_updated_summary_is_caught(self):
        # Leave one sentence a session behind. Its own check still passes (the ledger holds that
        # session), so only the agreement check can see it.
        m = self.match("usage_limit")
        stale = self.summary[:m.start("n")] + str(int(m["n"]) - 1) + self.summary[m.end("n"):]
        _, problems = self.check(stale)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("last_session: the sentences cover different last sessions"))

    def test_a_stale_status_paragraph_is_caught(self):
        # A later session that updates the figures but not the Status paragraph leaves it a session
        # behind. Its own check passes (the ledger holds that session); the agreement check fails.
        for claim in ("status", "status_by"):
            m = self.match(claim)
            stale = self.summary[:m.start("n")] + str(int(m["n"]) - 1) + self.summary[m.end("n"):]
            _, problems = self.check(stale)
            self.assertEqual(len(problems), 1, (claim, problems))
            self.assertTrue(problems[0].startswith("last_session: the sentences cover different last sessions"))
        self.assertEqual(self.match("status").start(), 0)  # the paragraph is read from the report itself

    def test_records_that_change_under_unchanged_text_are_caught(self):
        # If the summary's last session had used a subagent, three sentences would be wrong.
        records = sn.Records()
        n = int(self.match("complete_count")["n"])
        entry = next(e for e in records.audit["sessions"] if e["session"] == n)
        entry["transcripts"]["subagent_files"] = 1
        _, problems = sn.check_text("## Cycle 1 summary\n" + self.summary, records)
        self.assertEqual({p.split(":", 1)[0] for p in problems}, {"exact_sessions", "subagents", "gap_since"})

    def test_a_session_whose_transcripts_miss_the_cost_state_is_caught(self):
        # Two sentences say every session's transcripts sum to its cost state; neither has a
        # figure for the digit mutation above to change.
        records = sn.Records()
        n = int(self.match("complete_count")["n"])
        next(e for e in records.audit["sessions"] if e["session"] == n)["transcripts_match_cost_state"] = False
        _, problems = sn.check_text("## Cycle 1 summary\n" + self.summary, records)
        self.assertEqual({p.split(":", 1)[0] for p in problems}, {"transcripts_sum", "option_b"})

    def test_a_cycle_experiment_with_calls_outside_the_call_range_is_caught(self):
        # The summary's call range is EXP-0003 to EXP-0021, and its records run to EXP-0022.
        # Calls committed under EXP-0022 would be missing from the total recorded use.
        records = sn.Records()
        last = self.match("experiment_records")["last"]
        self.assertFalse(records.experiments[last]["calls"]["calls"])
        records.experiments[last]["calls"]["calls"] = 1
        _, problems = sn.check_text("## Cycle 1 summary\n" + self.summary, records)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("experiment_records: experiments with calls outside"), problems)
        self.assertIn(f"['{last}']", problems[0])

    def test_later_sessions_leave_this_summary_valid(self):
        # Later rows, even ones with subagents and several results (copies of session 2's), must not
        # change the verdict on a summary whose sentences name their sessions.
        records = sn.Records()
        last = max(e["session"] for e in records.audit["sessions"])
        worst = next(e for e in records.audit["sessions"] if e["session"] == 2)
        self.assertTrue(worst["result_index"] and worst["transcripts"]["subagent_files"])
        for k in (1, 2):
            entry = copy.deepcopy(worst)
            entry["session"] = last + k
            records.audit["sessions"].append(entry)
            records.rows.append({**records.rows[-1], "session": last + k})
        self.assertEqual(sn.check_text("## Cycle 1 summary\n" + self.summary, records)[1], [])

    def test_a_later_cycles_experiments_leave_this_summary_valid(self):
        records = sn.Records()
        later = {"calls": call_costs.blank(), "smoke": call_costs.blank()}
        later["calls"]["calls"] = 5
        records.experiments["EXP-9999"] = later
        records.records.append("EXP-9999")
        self.assertEqual(sn.check_text("## Cycle 1 summary\n" + self.summary, records)[1], [])


if __name__ == "__main__":
    unittest.main()
