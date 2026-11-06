"""Proposed regression test for runner patch P02 (Cycle 05, runner session 10): the runner must not follow a
symbolic link, or open a FIFO, in a path agents can write. Add as tests/test_runner_agent_files.py together
with runner.patch. On the unpatched runner (blob f64f603b...) the refusal tests fail and the ordinary-file
tests pass; with the patch all pass.

Each test drives runner v2 for one 3-hour FakeClock cycle in a temporary repository with a temporary bare
remote and a stand-in agent; the "secret" is a fake file outside the repository, in the same temporary
directory. No network, no model call, nothing read or written outside the temporary directory."""

import os
import threading
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock
from orchestrator.runner import Runner, _GateReport, _GateResult
from tests.helpers import git, make_repo_with_remote

BRANCH = "dev/tbs-autonomous-research"
TOKEN = "FAKE-SECRET-P02-0123456789abcdef"


def gates_ok(repo, changed, h, champion):
    return _GateReport([_GateResult("unit_tests", True, "stand-in")])


class Agent:
    """Call 1 runs ``plant(cwd)`` and makes one tracked change; later calls do ordinary work."""

    def __init__(self, clock, plant):
        self.clock, self.plant, self.calls, self.prompts = clock, plant, 0, []

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        self.prompts.append(prompt)
        start = self.clock.now()
        cwd = Path(cwd)
        if self.calls == 1:
            self.plant(cwd)
        self.clock.advance(min(3600, timeout_s))
        (cwd / "work").mkdir(exist_ok=True)
        (cwd / f"work/s{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


class AgentFiles(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        (self.repo / ".gitignore").write_text("orchestrator/state/\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "ignore")
        git(self.repo, "checkout", "-b", BRANCH)
        self.outside = Path(self.tmp.name) / "outside"
        self.outside.mkdir()
        self.secret = self.outside / "outside_secret.txt"
        self.secret.write_text(TOKEN + " first line\nsecond line " + TOKEN + "\n")
        self.victim = self.outside / "victim.txt"
        self.victim.write_text("a file outside the repository\n")
        self.clock = FakeClock(1_800_000_000)
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)
        os.environ.pop("ANTHROPIC_API_KEY", None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def drive(self, plant, config=None, timeout=60):
        cfg = {"poll_seconds": 300, "final_push_backoff_seconds": 10, "cycles": 1, "cycle_hours": 3}
        cfg.update(config or {})
        self.agent = Agent(self.clock, plant)
        r = Runner(self.repo, config=cfg, clock=self.clock, session_fn=self.agent, gates_fn=gates_ok,
                   log=lambda m: None)
        r.init()
        box = {}
        t = threading.Thread(target=lambda: box.setdefault("result", r.run()), daemon=True)
        t.start()
        t.join(timeout)
        return r, t, box

    def link(self, target, name):
        def plant(cwd):
            p = cwd / name
            p.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(target, p)
        return plant

    def write(self, name, text):
        def plant(cwd):
            p = cwd / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return plant

    def pushed(self, *args):
        return git(self.remote, *args)

    def refused(self, r):
        return [e["detail"] for e in r.state["events"] if e["kind"] == "agent_file_refused"]

    # ---------------------------------------------------------------- refusals
    def test_a_linked_commit_message_is_not_read(self):
        r, t, _ = self.drive(self.link(self.secret, "orchestrator/state/commit_message.txt"))
        self.assertFalse(t.is_alive())
        self.assertNotIn(TOKEN, self.pushed("log", "--format=%B", BRANCH))
        self.assertTrue(any("commit_message.txt" in d for d in self.refused(r)), self.refused(r))
        self.assertFalse((self.repo / "orchestrator/state/commit_message.txt").is_symlink())
        self.assertTrue(self.secret.exists())  # the link was removed, never its target

    def test_a_linked_handoff_md_does_not_reach_the_prompt(self):
        r, t, _ = self.drive(self.link(self.secret, "orchestrator/state/handoff.md"), {"handoff_mode": "nl"})
        self.assertFalse(t.is_alive())
        self.assertGreaterEqual(self.agent.calls, 2)
        self.assertFalse(any(TOKEN in p for p in self.agent.prompts))
        self.assertTrue(any("handoff.md" in d for d in self.refused(r)), self.refused(r))

    def test_a_linked_finish_request_still_finishes_but_is_not_read(self):
        r, t, box = self.drive(self.link(self.secret, "orchestrator/state/REQUEST_FINISH"))
        self.assertFalse(t.is_alive())
        self.assertEqual(self.agent.calls, 1)  # the request itself is honoured
        self.assertNotIn(TOKEN, self.pushed("show", f"{BRANCH}:reports/CYCLE_01.md"))
        self.assertNotIn(TOKEN, self.pushed("show", f"{BRANCH}:orchestrator/checkpoints/cycle_01.json"))
        self.assertTrue(self.secret.exists())

    def test_a_linked_report_is_not_written_through(self):
        before = self.victim.read_text()
        r, t, _ = self.drive(self.link(self.victim, "reports/CYCLE_01.md"))
        self.assertFalse(t.is_alive())
        self.assertEqual(self.victim.read_text(), before)
        self.assertEqual(self.pushed("ls-tree", BRANCH, "reports/CYCLE_01.md").split(" ")[0], "100644")
        self.assertIn("runner:begin", self.pushed("show", f"{BRANCH}:reports/CYCLE_01.md"))

    def test_a_dangling_report_link_creates_nothing_outside(self):
        created = self.outside / "created_by_runner.txt"
        r, t, _ = self.drive(self.link(created, "reports/CYCLE_01.md"))
        self.assertFalse(t.is_alive())
        self.assertFalse(created.exists())

    def test_a_linked_report_folder_is_not_written_into(self):
        folder = self.outside / "elsewhere"
        folder.mkdir()
        r, t, _ = self.drive(self.link(folder, "reports"))
        self.assertFalse(t.is_alive())
        self.assertEqual(sorted(os.listdir(folder)), [])
        self.assertTrue(any("reports" in d for d in self.refused(r)), self.refused(r))

    def test_a_fifo_commit_message_does_not_block_the_runner(self):
        def plant(cwd):
            p = cwd / "orchestrator/state/commit_message.txt"
            p.parent.mkdir(parents=True, exist_ok=True)
            os.mkfifo(p)
        r, t, _ = self.drive(plant, timeout=30)
        hung = t.is_alive()
        if hung:  # release the blocked open() so the thread can end, then fail
            os.close(os.open(self.repo / "orchestrator/state/commit_message.txt", os.O_WRONLY | os.O_NONBLOCK))
            t.join(60)
        self.assertFalse(hung, "the runner blocked on a FIFO")

    # ------------------------------------------------- ordinary files still work
    def test_an_ordinary_commit_message_still_titles_the_commit(self):
        r, t, _ = self.drive(self.write("orchestrator/state/commit_message.txt", "Session 1: did the work\n"))
        self.assertFalse(t.is_alive())
        self.assertIn("Session 1: did the work", self.pushed("log", "--format=%s", BRANCH).splitlines())
        self.assertEqual(self.refused(r), [])

    def test_an_ordinary_handoff_md_still_reaches_the_next_prompt(self):
        r, t, _ = self.drive(self.write("orchestrator/state/handoff.md", "HANDOFF-MARKER-P02\n"),
                             {"handoff_mode": "nl"})
        self.assertFalse(t.is_alive())
        self.assertTrue(any("HANDOFF-MARKER-P02" in p for p in self.agent.prompts[1:]))
        self.assertEqual(self.refused(r), [])

    def test_an_ordinary_finish_request_still_gives_its_reason(self):
        r, t, _ = self.drive(self.write("orchestrator/state/REQUEST_FINISH", "nothing useful left\n"))
        self.assertFalse(t.is_alive())
        self.assertEqual(self.agent.calls, 1)
        self.assertIn("nothing useful left", self.pushed("show", f"{BRANCH}:reports/CYCLE_01.md"))
        self.assertEqual(self.refused(r), [])

    def test_an_ordinary_report_keeps_its_text_and_gets_the_block(self):
        r, t, _ = self.drive(self.write("reports/CYCLE_01.md", "# Cycle 01 report\n\nNARRATIVE-P02\n"))
        self.assertFalse(t.is_alive())
        report = self.pushed("show", f"{BRANCH}:reports/CYCLE_01.md")
        self.assertIn("NARRATIVE-P02", report)
        self.assertIn("runner:begin", report)
        self.assertEqual(self.refused(r), [])


if __name__ == "__main__":
    unittest.main()
