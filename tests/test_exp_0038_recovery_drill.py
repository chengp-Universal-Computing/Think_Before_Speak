"""Tests for EXP-0038's in-process recovery drill (ADR-0005 section 8).

The five drills run once for the class (about 25 s). What every resume must keep is asserted for all
five points. The runner defects the drill found (R1 to R5 in
research/experiments/EXP-0038-recovery-drill.md) are pinned as observed: fixing them is a runner
change, the owner's, and a fix will flip these assertions. The review that widened the drill is
research/experiments/EXP-0038/review.md (D1 to D9); the second review's E8 (R3 came from the drill,
which skipped the real restart's ensure_branch) and E2 (assert the lock the runner saw) are answered
by the drill's version 3 (runner session 49). E10 (where the gates kill is) is pinned since session
50. E7 and E6 (the report's committed count and the cycle's work commit after a kill) are pinned
since session 51, and so is E3's absence under the real restart.
"""

from __future__ import annotations

import re
import signal
import unittest

from research.experiments import exp_0038_recovery_drill as d

GOOD = ("session", "gates", "push", "checkpoint_tag")  # the points after which the dev branch is whole


class RecoveryDrillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.handlers_before = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}
        cls.res = {p: d.drill(p) for p in d.POINTS}
        cls.handlers_after = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}

    def test_every_point_is_killed_and_resumes_to_completion(self):
        for p, r in self.res.items():
            with self.subTest(point=p):
                self.assertTrue(r["killed"])
                self.assertEqual(r["outcome"], "completed")
                self.assertEqual(r["status"], "completed")
                # a stale lock of a dead process was written, and the resume took it over (D8)
                self.assertGreater(r["stale_lock_pid"], 0)
                self.assertFalse(r["stale_lock_pid_alive"])
                self.assertEqual(r["lock_seen_at_resume"], r["stale_lock_pid"])  # what the runner found (E2)
                self.assertFalse(r["lock_left"])
                self.assertEqual(r["uncommitted"], [])
                self.assertEqual(r["checkpoints"], ["cycle_01.json", "cycle_02.json"])
                self.assertEqual(r["report_runner_blocks"], {"CYCLE_01": 1, "CYCLE_02": 1})
                # every file any agent call wrote, the killed call's included, ends up committed
                self.assertEqual(len(r["work_files_committed"]), r["agent_calls"])
                self.assertEqual(r["ledger_not_in_state"], [])

    def test_the_dev_branch_is_whole_after_every_point(self):  # the candidate point too, since E8
        for p in d.POINTS:
            r = self.res[p]
            with self.subTest(point=p):
                self.assertEqual(r["branch_at_end"], d.BRANCH)
                self.assertTrue(r["remote_branch_is_head"])
                self.assertTrue(r["head_after_kill_in_history"])
                self.assertEqual(len(r["work_files_on_remote_dev"]), r["agent_calls"])

    def test_the_kill_points_are_where_they_say(self):
        r = self.res
        self.assertFalse(r["push"]["head_pushed_at_kill"])  # committed, not yet pushed
        for p in ("session", "gates", "checkpoint_tag", "candidate"):
            self.assertTrue(r[p]["head_pushed_at_kill"], p)
        self.assertEqual(r["checkpoint_tag"]["killed_at_s"], d.CONFIG["cycle_hours"] * 3600)
        self.assertTrue(r["candidate"]["branch_at_kill"].startswith("candidate/"))
        for p in GOOD:
            self.assertEqual(r[p]["branch_at_kill"], d.BRANCH, p)

    def test_e10_the_gates_kill_is_inside_the_gate_call(self):  # E10: pin where the gates kill is
        killed = f"session_{d.KILL_AT:04d}_gates.json"
        r = self.res["gates"]
        self.assertEqual(r["kill_frames"], ["gates_fn", "run_gates", "integrate"])
        self.assertNotIn(killed, r["gate_files_at_kill"])  # before the runner wrote the verdict
        self.assertIn(f"session_{d.KILL_AT - 1:04d}_gates.json", r["gate_files_at_kill"])
        c = self.res["candidate"]
        self.assertEqual(c["kill_frames"], ["commit_all", "commit_to_candidate", "integrate"])
        self.assertIn(killed, c["gate_files_at_kill"])  # the failed verdict was written first

    def test_session_kill_loses_only_the_killed_calls_ledger_row(self):
        r = self.res["session"]
        self.assertEqual(len(r["ledger_sessions"]), r["agent_calls"] - 1)
        self.assertEqual(r["ledger_duplicates"], [])

    def test_push_kill_loses_nothing(self):
        r = self.res["push"]
        self.assertEqual(len(r["ledger_sessions"]), r["agent_calls"])
        self.assertEqual(r["ledger_duplicates"], [])
        self.assertEqual(r["state_sessions"], r["ledger_sessions"])

    def test_r1_gates_kill_reuses_a_session_number_in_the_ledger(self):
        r = self.res["gates"]
        self.assertEqual(r["ledger_duplicates"], [d.KILL_AT])
        self.assertEqual(len(r["ledger_sessions"]), r["agent_calls"])
        self.assertEqual(len(r["state_sessions"]), r["agent_calls"] - 1)

    def test_r2_checkpoint_tag_kill_leaves_the_tag_local_only(self):
        r = self.res["checkpoint_tag"]
        self.assertEqual(r["tags"]["tbs-cycle-01"],
                         {"local": True, "remote": False, "state_tag": None, "points_at_state_checkpoint": False})
        self.assertEqual(r["checkpoint_commits"], {"1": 2, "2": 1})  # D5: the checkpoint is made twice
        for p in GOOD[:3]:
            self.assertEqual(self.res[p]["checkpoint_commits"], {"1": 1, "2": 1}, p)
            for t in self.res[p]["tags"].values():
                self.assertTrue(t["local"] and t["remote"] and t["points_at_state_checkpoint"], p)

    def test_r3_candidate_kill_under_the_real_restart_loses_only_the_verdict(self):  # D1, E8
        r = self.res["candidate"]
        self.assertTrue(r["branch_at_kill"].startswith("candidate/"))
        # the restart's ensure_branch puts git back on dev: version 2's R3 was the drill's
        self.assertEqual(r["branch_at_end"], d.BRANCH)
        self.assertTrue(r["local_dev_is_head"] and r["remote_branch_is_head"])
        self.assertEqual(len(r["work_files_on_remote_dev"]), r["agent_calls"])
        # what remains: the killed session's failed-gates verdict is never recorded (no state
        # record for its call), and its session number is used again in the ledger, as in R1
        self.assertEqual(len(r["state_sessions"]), r["agent_calls"] - 1)
        self.assertEqual(r["ledger_duplicates"], [d.KILL_AT])

    def test_e7_push_kill_leaves_its_session_uncounted_in_the_cycle_report(self):  # E7
        r = self.res["push"]
        # the kill came inside integrate's push, so the session's record never got "integrated"
        self.assertIsNone(r["state_integrated"][str(d.KILL_AT)])
        self.assertIn(f"Cycle 1 session {d.KILL_AT}: verified progress", r["commit_subjects"])
        self.assertEqual(r["report_sessions_lines"]["CYCLE_01"], ["- Sessions: 4 (3 committed after passing gates)"])
        for p in ("session", "gates", "checkpoint_tag", "candidate"):
            for k, lines in self.res[p]["report_sessions_lines"].items():
                with self.subTest(point=p, cycle=k):
                    self.assertEqual(len(lines), 1)
                    n, ok = re.fullmatch(r"- Sessions: (\d+) \((\d+) committed after passing gates\)", lines[0]).groups()
                    self.assertEqual(n, ok)

    def test_e6_checkpoint_tag_kill_names_the_first_checkpoint_as_the_work_commit(self):  # E6
        first_checkpoint = "Cycle 1 checkpoint: report and state snapshot"
        r = self.res["checkpoint_tag"]
        self.assertEqual(r["work_commit_subjects"]["1"], {"checkpoint_file": first_checkpoint, "state": first_checkpoint})
        self.assertEqual(r["work_commit_subjects"]["2"]["checkpoint_file"], "Cycle 2 session 8: verified progress")
        for p in ("session", "gates", "push", "candidate"):
            for k, w in self.res[p]["work_commit_subjects"].items():
                with self.subTest(point=p, cycle=k):
                    self.assertRegex(w["checkpoint_file"], rf"^Cycle {k} session \d+: verified progress$")
                    self.assertEqual(w["checkpoint_file"], w["state"])

    def test_e3_tags_and_work_commits_end_on_remote_dev_after_every_point(self):  # E3, under version 3
        # E3 (version 2): at the candidate point both tags and both work commits were off remote dev,
        # though each checkpoint claimed its work commit was pushed. Since the real restart's
        # ensure_branch (E8), every tag target and work commit is in remote dev's history.
        for p in d.POINTS:
            r = self.res[p]
            with self.subTest(point=p):
                self.assertEqual(r["tags_on_remote_dev"], {"tbs-cycle-01": True, "tbs-cycle-02": True})
                self.assertEqual(r["work_commits_on_remote_dev"],
                                 {k: {"commit": True, "claimed_pushed": True} for k in ("1", "2")})

    def test_r5_the_resume_pause_starts_at_a_stale_heartbeat(self):  # D3, D4
        restart = 2 * 3600 + d.DOWNTIME
        for p in ("session", "gates", "candidate"):
            r = self.res[p]
            self.assertEqual(r["pauses"], [[0.0, float(restart), "runner_not_running"]], p)
            acct = r["accounting"]["1"]
            self.assertGreater(acct["active_seconds"] + acct["paused_seconds"], acct["wall_seconds"], p)
        self.assertEqual(self.res["push"]["pauses"], [[3600.0, float(restart), "runner_not_running"]])
        boundary = d.CONFIG["cycle_hours"] * 3600
        self.assertEqual(self.res["checkpoint_tag"]["pauses"],
                         [[float(boundary), float(boundary + d.DOWNTIME), "runner_not_running"]])

    def test_signal_handlers_are_restored(self):  # D9
        self.assertEqual(self.handlers_after, self.handlers_before)

    def test_unknown_point(self):
        with self.assertRaises(ValueError):
            d.drill("nowhere")


if __name__ == "__main__":
    unittest.main()
