import copy
import re
import unittest
from pathlib import Path

from research.experiments import call_costs
from research.experiments import final_report_numbers as frn
from research.experiments.summary_numbers import Records

REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "reports/FINAL_RESEARCH_REPORT.md"
SENTENCES = (("total", frn.TOTAL), ("ledger", frn.LEDGER), ("smoke", frn.SMOKE))


def bump_last_digit(text: str) -> str:
    i = max(i for i, ch in enumerate(text) if ch.isdigit())
    return text[:i] + str((int(text[i]) + 1) % 10) + text[i + 1:]


def loose(pattern: re.Pattern) -> re.Pattern:
    """A sentence pattern that also matches where the report wraps a line."""
    return re.compile(pattern.pattern.replace(" ", r"\s+"))


class HelpersTest(unittest.TestCase):
    def test_costs_section_runs_to_the_next_level_2_heading(self):
        text = "# R\n## A\nx\n## Costs\n\na\n### Sub\nb\n## Next\nc\n"
        self.assertEqual(frn.costs_section(text), "\n\na\n### Sub\nb\n")
        self.assertEqual(frn.costs_section("# R\n## Costs of things\n## Other\n"), "")

    def test_table_rows_skip_the_header_and_rule_and_stop_at_the_table_end(self):
        section = ("text\n| Cycles | Sessions | Complete count | x |\n|---|---|---|---|\n| 1 | a |\n"
                   "| 2 | b |\n\n| 3 | c |\n")
        self.assertEqual(frn.table_rows(section, frn.SESSION_HEADER), ["| 1 | a |", "| 2 | b |"])
        self.assertEqual(frn.table_rows(section, frn.EXPERIMENT_HEADER), [])

    def test_spans_and_money(self):
        self.assertEqual(frn.span("41 to 44"), [41, 42, 43, 44])
        self.assertEqual(frn.span("3"), [3])
        self.assertTrue(frn.money(1021.8379, "1021.84"))
        self.assertTrue(frn.money(1021.8379, "1,021.84"))
        self.assertFalse(frn.money(1021.8379, "1021.83"))


class AgreesWithTheCycleReportsTest(unittest.TestCase):
    """The range functions give the figures the cycle reports stated, which earlier checks
    (summary_numbers for Cycle 1, the fact-checkers for Cycles 2 and 3) confirmed."""

    @classmethod
    def setUpClass(cls):
        cls.rec = Records()

    def test_session_ranges(self):
        cases = (  # (sessions, complete count, ledger tokens, dollars): the report that states it
            (range(1, 24), 317_924_938, 275_455_288, 214.09),         # CYCLE_01.md, Token use
            (range(25, 38), 528_806_313, 252_347_132, 271.70),        # CYCLE_02.md, Token use
            (range(41, 53), 1_000_860_441, 436_773_733, 401.50),      # CYCLE_03.md, Token use
            (range(1, 38), 848_294_006, 529_365_175, 487.20),         # CYCLE_02.md, run through 37
            (range(1, 53), 1_968_080_714, 983_708_586, 938.38),       # CYCLE_03.md, run through 52
        )
        for sessions, complete, ledger, usd in cases:
            acc, problems = frn.session_totals(self.rec, list(sessions))
            self.assertEqual(problems, [], sessions)
            self.assertEqual((acc["complete"], acc["ledger"]), (complete, ledger), sessions)
            self.assertEqual(acc["missing"], complete - ledger)
            self.assertAlmostEqual(acc["usd"], usd, places=2, msg=str(sessions))

    def test_experiment_ranges(self):
        cases = (  # (first, last, calls, input, output, dollars)
            ("EXP-0001", "EXP-0022", 1506, 7_538_317, 4_844_505, 16.55),   # CYCLE_01.md
            ("EXP-0001", "EXP-0043", 2316, 9_798_275, 6_451_846, 29.26),   # CYCLE_03.md
        )
        for first, last, calls, inp, out, usd in cases:
            acc = frn.call_totals(self.rec, frn.with_calls(self.rec, first, last))
            self.assertEqual((acc["calls"], acc["errors"], acc["input_tokens"], acc["output_tokens"]),
                             (calls, 0, inp, out))
            self.assertAlmostEqual(acc["cost_usd"], usd, places=2)
        self.assertEqual(frn.with_calls(self.rec, "EXP-0023", "EXP-0032"), ["EXP-0024"])     # CYCLE_02.md
        self.assertEqual(frn.with_calls(self.rec, "EXP-0033", "EXP-0043"), ["EXP-0034", "EXP-0042"])
        smoke = frn.call_totals(self.rec, frn.with_calls(self.rec, "EXP-0001", "EXP-0043", "smoke"), "smoke")
        self.assertEqual(smoke["calls"], 7)
        self.assertAlmostEqual(smoke["cost_usd"], 0.09, places=2)

    def test_call_totals_agree_with_call_costs(self):
        tally = call_costs.tally()
        acc = frn.call_totals(self.rec, sorted(tally["experiments"]))
        for key in ("calls", "errors", "input_tokens", "output_tokens"):
            self.assertEqual(acc[key], tally["total"][key], key)
        self.assertAlmostEqual(acc["cost_usd"], tally["total"]["cost_usd"], places=9)

    def test_the_cycles_are_the_ledgers(self):
        cycles = frn.cycles_of(self.rec)
        self.assertEqual(cycles[1], list(range(1, 25)))
        self.assertEqual(cycles[2], list(range(25, 41)))
        self.assertEqual(cycles[3], list(range(41, 55)))


class CommittedReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = Records()
        cls.text = REPORT.read_text(encoding="utf-8")
        cls.start = cls.text.index("\n## Costs\n")

    def check(self, text: str, rec: Records | None = None) -> list[str]:
        return frn.check_text(text, rec or self.rec)[1]

    def test_committed_report_states_the_records(self):
        found, problems = frn.check_text(self.text, self.rec)
        self.assertEqual(problems, [])
        for key in frn.REQUIRED:
            self.assertIn(f"sessions {key}", found)
            self.assertIn(f"experiments {key}", found)
        for name, _ in SENTENCES:
            self.assertIn(name, found)

    def figures(self) -> list[tuple[str, int, int]]:
        """(label, start, end) in the report's text of every group of every checked row and sentence."""
        out = []
        for header, pattern in ((frn.SESSION_HEADER, frn.SESSION_ROW), (frn.EXPERIMENT_HEADER, frn.EXPERIMENT_ROW)):
            for line in frn.table_rows(frn.costs_section(self.text), header):
                at = self.text.index(line, self.start)
                m = pattern.fullmatch(line)
                out += [(f"{line[:24]}... {g}", at + m.start(g), at + m.end(g)) for g in m.re.groupindex]
        for name, pattern in SENTENCES:
            m = loose(pattern).search(self.text, self.start)
            self.assertIsNotNone(m, name)
            out += [(f"{name}.{g}", m.start(g), m.end(g)) for g in m.re.groupindex]
        return out

    def test_every_stated_figure_is_checked(self):
        figures = self.figures()
        self.assertGreaterEqual(len(figures), 4 * 6 + 4 * 9 + 7 + 4 + 4)
        for label, s, e in figures:
            mutated = self.text[:s] + bump_last_digit(self.text[s:e]) + self.text[e:]
            self.assertTrue(self.check(mutated), f"{label}: changing {self.text[s:e]!r} went unnoticed")

    def replace(self, old: str, new: str) -> str:
        self.assertEqual(self.text.count(old), 1, old)
        return self.text.replace(old, new)

    def test_a_missing_or_doubled_row_is_caught(self):
        row = next(line for line in self.text.splitlines() if line.startswith("| 2 | 25 to 40 |"))
        problems = self.check(self.replace(row + "\n", ""))
        self.assertIn("session rows: no row for cycles 2", problems)
        problems = self.check(self.replace(row + "\n", row + "\n" + row + "\n"))
        self.assertIn("session rows: cycles 2 have two rows", problems)

    def test_a_row_out_of_the_checked_form_is_caught(self):
        problems = self.check(self.replace("| $215.50 |", "| 215.50 |"))
        self.assertTrue(any("not in the checked form" in p for p in problems), problems)

    def test_an_experiment_with_calls_left_out_is_caught(self):
        problems = self.check(self.replace("| EXP-0034 and EXP-0042 |", "| EXP-0034 |"))
        self.assertTrue(any("with calls are ['EXP-0034', 'EXP-0042']" in p for p in problems), problems)

    def test_record_ranges_must_follow_each_other(self):
        # EXP-0023 has no calls, so starting Cycle 2 at EXP-0024 changes no figure; only the
        # order check sees the gap.
        problems = self.check(self.replace("| 2 | EXP-0023 to EXP-0032 |", "| 2 | EXP-0024 to EXP-0032 |"))
        self.assertEqual(problems, ["experiment rows: cycle 2's records do not start right after cycle 1's"])

    def test_a_session_whose_dollars_differ_from_its_ledger_row_is_caught(self):
        rec = Records()
        next(e for e in rec.audit["sessions"] if e["session"] == 41)["cost_matches_ledger"] = False
        problems = self.check(self.text, rec)
        self.assertTrue(problems)
        self.assertTrue(all("session 41: its cost state's dollars differ" in p for p in problems), problems)

    def row(self, cycles: str, sessions: list[int]) -> str:
        """A session row for explicit sessions. Not `frn.session_row`, which takes every ledger
        session of the cycles: a running cycle's newest session has no audit entry yet."""
        acc, why = frn.session_totals(self.rec, sessions)
        self.assertEqual(why, [])
        share = 100 * acc["missing"] / acc["complete"]
        return (f"| {cycles} | {sessions[0]} to {sessions[-1]} | {acc['complete']:,} | {acc['ledger']:,} | "
                f"{share:.1f}% | ${acc['usd']:.2f} |")

    def test_the_last_cycle_may_be_given_in_part(self):
        # A Cycle 4 row for session 55 alone, then a later ledger row in Cycle 4: still valid,
        # since the ledger's last cycle may still be running.
        row = self.row("4", [55])
        anchor = "| 1 to 3 | 1 to 54 |"
        text = self.replace(anchor, row + "\n" + anchor)
        self.assertEqual(self.check(text), [])
        rec = Records()
        last = max(int(r["session"]) for r in rec.rows)
        rec.rows.append({**rec.rows[-1], "session": last + 1, "cycle": 4})
        rec.audit["sessions"].append({**copy.deepcopy(rec.audit["sessions"][-1]), "session": last + 1})
        self.assertEqual(self.check(text, rec), [])

    def test_a_finished_cycle_must_be_given_whole(self):
        # Cycle 3 is finished (the ledger has Cycle 4 rows), so a row for sessions 41 to 53 fails
        # even when every figure in it is right for those sessions.
        partial = self.row("3", list(range(41, 54)))
        whole = next(line for line in self.text.splitlines() if line.startswith("| 3 | 41 to 54 |"))
        problems = self.check(self.replace(whole, partial))
        self.assertEqual(problems, ["session row 3: cycles 3 are sessions 41 to 54"])

    def test_a_ledger_row_the_audit_does_not_hold_yet_leaves_the_report_valid(self):
        # The runner adds each session's ledger row when it ends; the audit gains it only when a
        # later session rebuilds it. The next session's gates run in between.
        rec = Records()
        last = max(int(r["session"]) for r in rec.rows)
        rec.rows.append({**rec.rows[-1], "session": last + 1, "cycle": 4})
        self.assertEqual(self.check(self.text, rec), [])
        with self.assertRaisesRegex(ValueError, "no cost state in the audit"):
            frn.session_row(rec, "4")

    def test_later_sessions_and_experiments_leave_the_report_valid(self):
        rec = Records()
        last = max(int(r["session"]) for r in rec.rows)
        worst = next(e for e in rec.audit["sessions"] if e["session"] == 2)  # several results, subagents
        for k in (1, 2):
            rec.audit["sessions"].append({**copy.deepcopy(worst), "session": last + k})
            rec.rows.append({**rec.rows[-1], "session": last + k, "cycle": 4})
        later = {"calls": call_costs.blank(), "smoke": call_costs.blank()}
        later["calls"]["calls"] = later["smoke"]["calls"] = 5
        rec.experiments["EXP-9999"] = later
        rec.records.append("EXP-9999")
        self.assertEqual(self.check(self.text, rec), [])


if __name__ == "__main__":
    unittest.main()
