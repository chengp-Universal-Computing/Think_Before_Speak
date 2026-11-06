"""Proposed regression test for runner patch P01 (Cycle 05): a failed session's commit must not be titled
"verified progress". Add as tests/test_runner_titles.py together with runner.patch. It fails on bf3ad7f."""

import os
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock
from orchestrator.runner import Runner, _GateReport, _GateResult
from tests.helpers import git, make_repo_with_remote

BRANCH = "dev/tbs-autonomous-research"


def gates_ok(repo, changed, h, champion):
    return _GateReport([_GateResult("unit_tests", True, "stand-in")])


class FailsThenWorks:
    """Call 1 fails in 2 s like Cycle 05's sessions 1 and 2 (no files, no commit message); later calls work."""

    def __init__(self, clock):
        self.clock, self.calls = clock, 0

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        if self.calls == 1:
            self.clock.advance(2)
            return SessionResult(1, start, self.clock.now(), is_error=True,
                                 result_text="Failed to authenticate: this login reached its time limit")
        self.clock.advance(min(3600, timeout_s))
        (Path(cwd) / "work").mkdir(exist_ok=True)
        (Path(cwd) / f"work/s{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


class FailedSessionTitle(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        (self.repo / ".gitignore").write_text("orchestrator/state/\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "ignore")
        git(self.repo, "checkout", "-b", BRANCH)
        self.clock = FakeClock(1_800_000_000)
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)
        os.environ.pop("ANTHROPIC_API_KEY", None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_a_failed_session_without_a_message_is_not_called_progress(self):
        agent = FailsThenWorks(self.clock)
        r = Runner(self.repo, config={"poll_seconds": 300, "final_push_backoff_seconds": 10, "cycles": 1,
                                      "cycle_hours": 3}, clock=self.clock, session_fn=agent, gates_fn=gates_ok,
                   log=lambda m: None)
        r.init()
        r.run()
        titles = git(self.repo, "log", "--reverse", "--format=%s").splitlines()
        s1 = [t for t in titles if " session 1: " in t]
        s2 = [t for t in titles if " session 2: " in t]
        self.assertEqual(len(s1), 1, titles)
        self.assertNotIn("verified progress", s1[0])
        self.assertIn("session failed (exit 1), no commit message; runner records only", s1[0])
        self.assertTrue(s2 and s2[0].endswith("verified progress"), titles)  # a working session keeps the old title


if __name__ == "__main__":
    unittest.main()
