"""EXP-0051 part A: runner v2 resumes from each of EXP-0038's kill points with every defect repaired.

The same points pinned runner v1's defects (``tests/test_exp_0038_recovery_drill.py``, run against
the frozen copy in ``orchestrator/controls/runner_c04``). Here the repaired runner must hold the
invariants that v1 broke.
"""

import unittest

from research.experiments import exp_0051_runner_drill as d


class DrillV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {p: d.drill(p) for p in d.POINTS}
        cls.charged = d.drill("session", policy="charge")

    def common(self, o, sessions=8):
        self.assertEqual(o["killed_at"], o["point"], "the kill happened where the drill aimed it")
        self.assertEqual(o["agent_calls"], sessions)
        self.assertEqual(o["state_sessions"], o["agent_calls"], "no lost and no duplicated session")
        self.assertTrue(o["session_numbers_unique"], "R1: a number is never reused")
        self.assertTrue(o["legacy_rows_unique"])
        self.assertTrue(o["remote_equals_head"], "E9: the remote branch equals HEAD at the end")
        self.assertEqual(o["branch"], d.BRANCH)
        self.assertTrue(o["active_plus_paused_within_wall"], "R5: active plus paused time within the wall")
        self.assertIsNone(o["inflight_left"])
        self.assertEqual(o["pending"], {"push": False, "tags": [], "candidates": []})
        self.assertEqual(o["restarts"], 1)

    def complete_window(self, o, candidates=0):
        self.assertEqual(o["outcome"], "completed")
        for tag, t in o["tags"].items():
            self.assertTrue(t["verified"], tag)
            self.assertEqual(t["remote_commit"], t["state_checkpoint"], f"R2: {tag} on the remote at the checkpoint")
        self.assertEqual(o["checkpoint_commits"], {"1": 1, "2": 1}, "R2/D5: one checkpoint commit per cycle")
        self.assertEqual(o["work_commit_is_a_checkpoint_commit"], {"1": False, "2": False}, "E6")
        self.assertEqual(sum(o["reported_committed"]), o["committed_in_state"], "E7: the reports count every commit")
        self.assertEqual(o["committed_in_state"], 8 - candidates)
        self.assertTrue(o["usage_complete"])
        self.assertEqual(o["usage_tokens"], 8 * 1100)

    def test_gates_point(self):
        o = self.out["gates"]
        self.common(o)
        self.complete_window(o)

    def test_push_point(self):
        o = self.out["push"]
        self.common(o)
        self.complete_window(o)

    def test_checkpoint_tag_point_pushes_the_local_tag_without_moving_it(self):
        o = self.out["checkpoint_tag"]
        self.common(o)
        self.complete_window(o)

    def test_candidate_point_records_the_verdict_and_pushes_the_branch(self):
        o = self.out["candidate"]
        self.common(o)
        self.complete_window(o, candidates=1)
        self.assertEqual(o["candidates_on_remote"], ["candidate/c01-s0002"], "R3: the candidate reached the remote")
        self.assertEqual(o["candidate_verdicts"], {"2": "candidate"}, "R3: the verdict is recorded")

    def test_session_point_is_fail_closed(self):
        o = self.out["session"]
        self.common(o, sessions=2)
        self.assertEqual(o["outcome"], "usage_unknown", "no dispatch while a session's usage is unknown")
        self.assertFalse(o["usage_complete"])
        self.assertEqual(len(o["usage_unknown"]), 1)
        self.assertEqual(o["committed_in_state"], 2, "the killed session's work is committed once, as itself")

    def test_session_point_with_an_explicit_charge_runs_to_the_end(self):
        o = self.charged
        self.common(o)
        self.assertEqual(o["outcome"], "completed")
        self.assertFalse(o["usage_complete"], "the charge does not make the unknown known")
        self.assertEqual(o["checkpoint_commits"], {"1": 1, "2": 1})


if __name__ == "__main__":
    unittest.main()
