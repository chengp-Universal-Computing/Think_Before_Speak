import json
import unittest
from pathlib import Path

from research.experiments import exp_0022 as e

REPO = Path("/repo")
TEMPLATE = (Path(__file__).resolve().parents[1] / "orchestrator/session_prompt.md").read_text(encoding="utf-8")


def prompt(mode: str, handoff: str) -> str:
    return TEMPLATE.format(cycle=1, cycles=4, phase="implementation", goals="{}", cycle_remaining_h="9.00",
                           run_remaining_h="45.00", session_minutes="90", tokens_used="0",
                           token_budget="6,000,000,000", handoff_mode=mode, handoff=handoff, champion="{}")


def user(text, ts="2026-11-03T10:00:00.000Z"):
    return {"type": "user", "timestamp": ts, "message": {"role": "user", "content": text}}


def tool(ts, mid, name, usage=None, **inp):
    return {"type": "assistant", "timestamp": ts,
            "message": {"id": mid, "usage": usage or {}, "content": [{"type": "tool_use", "name": name, "input": inp}]}}


U = {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 100, "output_tokens": 5}


class HandoffExtractionTest(unittest.TestCase):
    def test_extracts_exact_handoff_from_the_real_template(self):
        text = "# Next\n\nDo {this} first.\n\nRules for this session: are in CLAUDE.md\n"
        mode, got = e.extract_handoff(prompt("nl", text))
        self.assertEqual(mode, "nl")
        self.assertEqual(got, text)

    def test_first_prompt_skips_other_user_text(self):
        rows = [user("caveat"), user(prompt("tbs", "packet")), user(prompt("nl", "later"))]
        self.assertEqual(e.extract_handoff(e.first_prompt(rows)), ("tbs", "packet"))
        self.assertIsNone(e.first_prompt([user("no header")]))


class OrientationTest(unittest.TestCase):
    def rows(self):
        return [
            user(prompt("nl", "h")),
            tool("2026-11-03T10:00:10.000Z", "m1", "Read", U, file_path="/repo/CLAUDE.md"),
            tool("2026-11-03T10:00:10.500Z", "m1", "Read", U, file_path="/repo/CLAUDE.md"),  # same message
            tool("2026-11-03T10:00:20.000Z", "m2", "Read", U, file_path="/repo/tbs/x.py"),
            tool("2026-11-03T10:00:25.000Z", "m3", "Read", U, file_path="/elsewhere/y.py"),
            tool("2026-11-03T10:00:30.000Z", "m4", "Write", U, file_path="/repo/orchestrator/state/h.py", content="x"),
            tool("2026-11-03T10:01:00.000Z", "m5", "Edit", U, file_path="/repo/tbs/x.py", old_string="a", new_string="b"),
            tool("2026-11-03T10:02:00.000Z", "m6", "Write", U, file_path="/repo/research/experiments/EXP-0099-x.md",
                 content="written"),
            tool("2026-11-03T10:03:00.000Z", "m7", "Read", U, file_path="/repo/late.py"),
        ]

    def test_first_artifact_edit_and_first_experiment_record(self):
        start = e.parse_ts("2026-11-03T10:00:00.000Z")
        o = e.orientation(self.rows(), start, 600.0, REPO)
        self.assertEqual(o["first_edit_path"], "tbs/x.py")        # state helpers do not count
        self.assertEqual(o["D1_s_to_first_edit"], 60.0)
        self.assertEqual(o["D2_s_to_first_exp_record"], 120.0)
        self.assertEqual(o["first_exp_record"], "research/experiments/EXP-0099-x.md")
        self.assertEqual(o["D3_tool_calls_before_edit"], 5)
        self.assertEqual(o["D4_files_read_before_edit"], 2)       # CLAUDE.md, tbs/x.py; not outside the repo
        self.assertEqual(o["D5_tokens_before_edit"], 5 * 116)    # m1..m5, m1 counted once
        self.assertEqual(o["D6_share_before_edit"], 0.1)

    def test_no_edit_leaves_metrics_empty(self):
        o = e.orientation([user(prompt("nl", "h"))], 0.0, 10.0, REPO)
        self.assertIsNone(o["D1_s_to_first_edit"])
        self.assertIsNone(o["D2_s_to_first_exp_record"])


class RebuildTest(unittest.TestCase):
    P = "/repo/orchestrator/state/handoff.md"

    def test_last_write_with_later_edits(self):
        rows = [tool("2026-11-03T10:00:00Z", "a", "Write", file_path=self.P, content="old"),
                tool("2026-11-03T10:00:01Z", "b", "Write", file_path=self.P, content="one two two"),
                tool("2026-11-03T10:00:02Z", "c", "Edit", file_path=self.P, old_string="two", new_string="2"),
                tool("2026-11-03T10:00:03Z", "d", "Edit", file_path=self.P, old_string="one", new_string="1",
                     replace_all=True),
                tool("2026-11-03T10:00:04Z", "e", "Bash", command="cat orchestrator/state/handoff.md")]
        self.assertEqual(e.rebuild_file(rows, e.NL_FILE, REPO), "1 2 two")

    def test_unrebuildable_cases_give_none(self):
        w = tool("2026-11-03T10:00:00Z", "a", "Write", file_path=self.P, content="text")
        bad_edit = tool("2026-11-03T10:00:01Z", "b", "Edit", file_path=self.P, old_string="zzz", new_string="y")
        shell = tool("2026-11-03T10:00:02Z", "c", "Bash", command="python3 x.py > orchestrator/state/handoff.md")
        edit_first = tool("2026-11-03T10:00:00Z", "d", "Edit", file_path=self.P, old_string="t", new_string="u")
        self.assertEqual(e.rebuild_status([w, bad_edit], e.NL_FILE, REPO), (None, "Edit does not apply"))
        self.assertEqual(e.rebuild_status([w, shell], e.NL_FILE, REPO), (None, "shell command may write it"))
        self.assertEqual(e.rebuild_status([edit_first], e.NL_FILE, REPO), (None, "Edit before any Write"))
        self.assertEqual(e.rebuild_file([edit_first, w], e.NL_FILE, REPO), "text")  # a later Write resets
        self.assertIsNone(e.rebuild_file([], e.NL_FILE, REPO))

    def test_detects_tbs_handoff_builds(self):
        compose = tool("2026-11-03T10:00:00Z", "a", "Bash",
                       command="python -m tbs --ws orchestrator/state/handoff_ws.json compose x a b --json "
                               "> orchestrator/state/handoff.json")
        self.assertTrue(e.wrote_tbs_handoff([compose]))
        self.assertFalse(e.wrote_tbs_handoff([tool("2026-11-03T10:00:00Z", "a", "Bash", command="ls")]))


class GitTest(unittest.TestCase):
    LOG = ("COMMIT\tabc\tAdd things\n\nTBS runner: cycle 1, session 3, handoff=tbs\nGates: ok\n\x00\n"
           "10\t2\tresearch/experiments/EXP-0005-x.md\n5\t0\tresearch/experiments/EXP-0004-y.md\n"
           "1\t0\torchestrator/token_ledger/ledger.jsonl\n-\t-\tdata.bin\n"
           " create mode 100644 research/experiments/EXP-0005-x.md\n"
           "COMMIT\tdef\tPromote research champion\n\x00\n1\t1\torchestrator/checkpoints/champion.json\n")

    def test_parse_and_session_metrics(self):
        commits = e.parse_numstat(self.LOG)
        self.assertEqual([c["sha"] for c in commits], ["abc", "def"])
        self.assertEqual((commits[0]["session"], commits[0]["mode"]), (3, "tbs"))
        self.assertIsNone(commits[1]["session"])
        m = e.commit_metrics(commits, 3)
        self.assertEqual(m["B4_exp_records_added"], 1)            # EXP-0004 was only appended to
        self.assertEqual(m["B5_lines_changed"], 17)               # ledger excluded, binary counts 0
        self.assertIsNone(e.commit_metrics(commits, 4)["B5_lines_changed"])


class SessionSelectionTest(unittest.TestCase):
    def test_generic_pairings_reproduce_the_registered_ones(self):
        self.assertEqual(e.pairings(range(1, 12)), e.PAIRINGS)
        self.assertEqual(e.pairings([16, 12, 13, 15]), {"P1": [(12, 13), (15, 16)], "P2": []})  # 13-15 is a gap

    def test_parse_sessions(self):
        self.assertEqual(e.parse_sessions("12-14,20"), [12, 13, 14, 20])
        self.assertEqual(e.parse_sessions("3"), [3])


class RuleTest(unittest.TestCase):
    def rows(self, values):
        return [{"session": n, "mode": "tbs" if n % 2 else "nl", "x": v} for n, v in zip(e.SESSIONS, values)]

    def test_flag_needs_all_ten_pairs_and_a_twenty_percent_gap(self):
        alternating = [1, 10, 1, 10, 1, 10, 1, 10, 1, 10, 1]
        s = e.mode_summary(self.rows(alternating), "x")
        p = {k: e.pair_counts(self.rows(alternating), "x", v) for k, v in e.PAIRINGS.items()}
        self.assertEqual(p["P1"], {"tbs_lower": 5, "tbs_higher": 0, "tied": 0, "missing": 0})
        self.assertTrue(e.flag(s, p)["flagged"])

        tie = list(alternating)
        tie[1] = 1                                                # session 2 ties session 1 and 3
        p = {k: e.pair_counts(self.rows(tie), "x", v) for k, v in e.PAIRINGS.items()}
        self.assertFalse(e.flag(e.mode_summary(self.rows(tie), "x"), p)["flagged"])

        small = [10, 11, 10, 11, 10, 11, 10, 11, 10, 11, 10]      # same side, but under 20% apart
        p = {k: e.pair_counts(self.rows(small), "x", v) for k, v in e.PAIRINGS.items()}
        r = e.flag(e.mode_summary(self.rows(small), "x"), p)
        self.assertTrue(r["same_side_all_pairs"])
        self.assertFalse(r["flagged"])

    def test_missing_values_break_the_flag(self):
        vals = [1, 10, 1, 10, 1, 10, 1, 10, 1, None, 1]
        p = {k: e.pair_counts(self.rows(vals), "x", v) for k, v in e.PAIRINGS.items()}
        self.assertEqual(p["P1"]["missing"], 1)
        self.assertFalse(e.flag(e.mode_summary(self.rows(vals), "x"), p)["flagged"])

    def test_report_renders_every_metric(self):
        rows = [{"session": n, "mode": "tbs" if n % 2 else "nl", **{m: n for m in e.METRICS}} for n in e.SESSIONS]
        table = e.report({"analysis": e.analyze(rows)})
        self.assertEqual(len(table.splitlines()), 2 + len(e.METRICS))
        json.dumps(e.analyze(rows))                               # results are JSON-serialisable


if __name__ == "__main__":
    unittest.main()
