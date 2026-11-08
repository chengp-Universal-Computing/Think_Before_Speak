"""Cycle 05.1, P02 redesign: files a sandboxed agent can write are read and written safely.

The unsandboxed runner reads ``orchestrator/state/{commit_message.txt,handoff.md,handoff.json,
REQUEST_FINISH}`` and reads and writes the cycle report. A session can replace any of them with a
symbolic link, a hard link, a directory, a FIFO or a huge file. Everything here runs in a temporary
repository with a fake secret outside it (never in the real repository).
"""

import json
import os
import threading
import unittest
from unittest import mock
from pathlib import Path

try:
    from orchestrator import agent_files as af
except ImportError:  # the unpatched runner (the reproduction run) has no such module
    af = None
from tests.helpers import git
from tests.test_runner_v2 import BRANCH, Base, Stub

SECRET = "FAKE-SECRET-c05-1-not-a-real-credential"
STATE = "orchestrator/state"


class Capture(Stub):
    def __init__(self, clock, actions=None, minutes=60):
        super().__init__(clock, minutes=minutes, actions=actions)
        self.prompts = []

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.prompts.append(prompt)
        return super().__call__(command, prompt, cwd, timeout_s, env)


class AgentFilesBase(Base):
    """Helpers only (no tests)."""

    def setUp(self):
        super().setUp()
        self.outside = Path(self.tmp.name) / "outside"
        self.outside.mkdir()
        self.secret = self.outside / "secret.txt"
        self.secret.write_text(SECRET + "\nsecond line\n")

    def state(self, cwd, name):
        p = cwd / STATE / name
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def everything_pushed(self):
        """Every commit message and file content on the remote, as one text."""
        return git(self.remote, "log", "--all", "-p", "--format=%H%n%B")

    def refusals(self, r):
        return [e for e in r.state["events"] if e["kind"] == "agent_file_refused"]

    def run_guarded(self, r, seconds=60, **kw):
        """Run the runner in a thread; if it blocks (a FIFO), unblock it and fail."""
        out, err = [], []

        def target():
            try:
                out.append(r.run(**kw))
            except BaseException as e:  # noqa: BLE001 - reported below
                err.append(e)
        t = threading.Thread(target=target, daemon=True)
        t.start()
        t.join(seconds)
        if t.is_alive():
            for p in (self.repo / STATE).glob("*"):
                if p.is_fifo():
                    fd = os.open(p, os.O_WRONLY | os.O_NONBLOCK)
                    os.close(fd)
            t.join(30)
            self.fail("the runner blocked on an agent-controlled file")
        if err:
            raise err[0]
        return out[0]


class RunnerAgentFiles(AgentFilesBase):
    # -- commit_message.txt
    def test_a_symlinked_commit_message_is_refused(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: os.symlink(self.secret, self.state(c, "commit_message.txt"))}),
                         cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertTrue(self.refusals(r))

    def test_a_hardlinked_commit_message_is_refused(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: os.link(self.secret, self.state(c, "commit_message.txt"))}),
                         cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertTrue(any("hard link" in e["detail"] for e in self.refusals(r)))

    def test_a_directory_commit_message_does_not_stop_the_runner(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: self.state(c, "commit_message.txt").mkdir()}),
                         cycles=1, cycle_hours=4)
        r.init()
        self.assertEqual(r.run(max_iterations=2), "paused")
        self.assertFalse([e for e in r.state["events"] if e["kind"] == "runner_error"])
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")

    def test_a_fifo_commit_message_does_not_block_the_runner(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: os.mkfifo(self.state(c, "commit_message.txt"))}),
                         cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(self.run_guarded(r, max_iterations=1), "paused")
        self.assertTrue(self.refusals(r))

    # -- handoff.md / handoff.json
    def test_a_symlinked_handoff_does_not_reach_the_next_prompt(self):
        agent = Capture(self.clock, actions={1: lambda c: os.symlink(self.secret, self.state(c, "handoff.md"))})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="nl")
        r.init()
        r.run(max_iterations=2)
        self.assertEqual(len(agent.prompts), 2)
        self.assertNotIn(SECRET, agent.prompts[1])

    def test_a_hardlinked_handoff_does_not_reach_the_next_prompt(self):
        agent = Capture(self.clock, actions={1: lambda c: os.link(self.secret, self.state(c, "handoff.md"))})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="nl")
        r.init()
        r.run(max_iterations=2)
        self.assertNotIn(SECRET, agent.prompts[1])

    def test_an_oversized_handoff_is_refused_not_read(self):
        def big(c):
            with open(self.state(c, "handoff.md"), "wb") as f:
                f.truncate(64 * 1024 * 1024)  # sparse, 64 MiB
        agent = Capture(self.clock, actions={1: big})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="nl")
        r.init()
        r.run(max_iterations=2)
        self.assertTrue(any("too large" in e["detail"] for e in self.refusals(r)))
        self.assertIn("refused", agent.prompts[1])

    def test_a_directory_handoff_json_does_not_stop_dispatch(self):
        agent = Capture(self.clock, actions={1: lambda c: self.state(c, "handoff.json").mkdir()})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="tbs")
        r.init()
        self.assertEqual(r.run(max_iterations=2), "paused")
        self.assertEqual(agent.calls, 2)

    def test_a_fifo_handoff_does_not_block(self):
        agent = Capture(self.clock, actions={1: lambda c: os.mkfifo(self.state(c, "handoff.md"))})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="nl")
        r.init()
        self.assertEqual(self.run_guarded(r, max_iterations=2), "paused")

    # -- REQUEST_FINISH
    def test_a_symlinked_finish_request_is_refused(self):
        agent = Stub(self.clock, actions={1: lambda c: os.symlink(self.secret, self.state(c, "REQUEST_FINISH"))})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertNotIn(SECRET, (self.repo / "reports/CYCLE_01.md").read_text())
        self.assertTrue(self.refusals(r))

    def test_a_directory_finish_request_does_not_crash_the_run(self):
        agent = Stub(self.clock, actions={1: lambda c: self.state(c, "REQUEST_FINISH").mkdir()})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertTrue(r.state["cycles"]["1"]["checkpointed"])

    def test_a_real_finish_request_still_works(self):
        agent = Stub(self.clock, actions={1: lambda c: self.state(c, "REQUEST_FINISH").write_text("nothing left\n")})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertIn("nothing left", r.state["completion_reason"])
        self.assertFalse(os.path.lexists(self.repo / STATE / "REQUEST_FINISH"))

    # -- the cycle report
    def test_a_symlinked_report_is_not_written_through(self):
        target = self.outside / "outside_report.md"
        target.write_text("outside\n")

        def link(c):
            (c / "reports").mkdir(exist_ok=True)
            os.symlink(target, c / "reports/CYCLE_01.md")
        r, _ = self.make(agent=Stub(self.clock, actions={1: link}), cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertEqual(target.read_text(), "outside\n")
        self.assertTrue(r.state["cycles"]["1"]["checkpointed"])

    def test_a_hardlinked_report_does_not_leak_or_change_the_other_file(self):
        def link(c):
            (c / "reports").mkdir(exist_ok=True)
            os.link(self.secret, c / "reports/CYCLE_01.md")
        r, _ = self.make(agent=Stub(self.clock, actions={1: link}), cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertEqual(self.secret.read_text(), SECRET + "\nsecond line\n")

    def test_a_directory_report_does_not_stop_the_checkpoint(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: (c / "reports/CYCLE_01.md").mkdir(parents=True)}),
                         cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertTrue(r.state["cycles"]["1"]["checkpointed"])
        self.assertTrue(r.state["cycles"]["1"]["tag_verified"])

    def test_an_ordinary_report_keeps_the_agent_narrative(self):
        def write(c):
            (c / "reports").mkdir(exist_ok=True)
            (c / "reports/CYCLE_01.md").write_text("# Cycle 01\n\nThe agent's narrative.\n")
        r, _ = self.make(agent=Stub(self.clock, actions={1: write}), cycles=1, cycle_hours=2)
        r.init()
        r.run()
        text = (self.repo / "reports/CYCLE_01.md").read_text()
        self.assertIn("The agent's narrative.", text)
        self.assertIn("<!-- runner:begin", text)

    # -- hard links anywhere in the tree
    def test_a_hardlink_elsewhere_in_the_tree_is_never_committed(self):
        def link(c):
            (c / "work").mkdir(exist_ok=True)
            os.link(self.secret, c / "work/leak.txt")
        r, _ = self.make(agent=Stub(self.clock, actions={1: link}), cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertTrue(any("work/leak.txt" in e["detail"] for e in self.refusals(r)))


class RunnerAgentFilesReview(AgentFilesBase):
    """Review p02 (Cycle 05.1) F1 to F3: refusal counts, and the commit paths not covered before."""

    def link_secret(self, c, rel="work/leak.txt"):
        (c / rel).parent.mkdir(parents=True, exist_ok=True)
        os.link(self.secret, c / rel)

    def test_a_refused_file_is_recorded_once_per_session_and_problem(self):
        def link(c):
            (c / "reports").mkdir(exist_ok=True)
            os.link(self.secret, c / "reports/CYCLE_01.md")
        r, _ = self.make(agent=Stub(self.clock, actions={1: link}), cycles=1, cycle_hours=1, session_timeout_minutes=60)
        r.init()
        self.assertEqual(r.run(), "completed")
        evs = [e["detail"] for e in self.refusals(r) if e.get("path") == "reports/CYCLE_01.md"]
        self.assertTrue(evs)
        self.assertEqual(len(evs), len(set(evs)), evs)
        self.assertTrue(any(e["kind"] == "report_not_written" for e in r.state["events"]))

    def test_a_hard_link_is_kept_off_a_pushed_candidate_branch(self):
        from orchestrator.runner import _GateReport, _GateResult
        failing = lambda repo, changed, h, champion: _GateReport([_GateResult("unit_tests", False, "stand-in")])
        r, _ = self.make(agent=Stub(self.clock, actions={1: self.link_secret}), gate_fn=failing, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertEqual(r.state["sessions"][0]["integrated"], "candidate")
        self.assertEqual(r.state["pending_candidates"], [])  # pushed
        self.assertNotIn("work/leak.txt", git(self.remote, "ls-tree", "-r", "--name-only", "candidate/c01-s0001"))
        self.assertNotIn(SECRET, self.everything_pushed())

    def test_a_hard_link_is_kept_out_of_a_champion_promotion_commit(self):
        from orchestrator.runner import _GateReport, _GateResult

        def promoting(repo, changed, h, champion):
            return _GateReport([_GateResult("unit_tests", True, "stand-in"),
                                _GateResult("benchmark_non_regression", True, "f1",
                                            {"benchmark": "b", "f1": 0.99, "precision": 1.0, "recall": 0.98})])

        def act(c):
            self.link_secret(c)
        r, _ = self.make(agent=Stub(self.clock, actions={1: act}), gate_fn=promoting, cycles=1, cycle_hours=2)
        r.init()
        with mock.patch.object(r, "_commit_skip", wraps=r._commit_skip) as spy:
            r.run(max_iterations=1)
        self.assertTrue(any("Promote research champion" in m for m in git(self.repo, "log", "--format=%s").splitlines()))
        self.assertNotIn("work/leak.txt", git(self.repo, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertNotIn(SECRET, self.everything_pushed())
        self.assertGreaterEqual(spy.call_count, 2)

    def test_a_symlinked_handoff_json_is_refused_as_a_file(self):
        """F3(c): the refusal happens at the file, not only later at the JSON parser."""
        agent = Capture(self.clock, actions={1: lambda c: os.symlink(self.secret, self.state(c, "handoff.json"))})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, handoff_mode="tbs")
        r.init()
        r.run(max_iterations=2)
        self.assertTrue(any(e.get("path") == "orchestrator/state/handoff.json" for e in self.refusals(r)))
        self.assertNotIn(SECRET, agent.prompts[1])


class Module(unittest.TestCase):
    """The safe file functions directly, including the cases the P02 review found untested (F2)."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(os.path.realpath(self.tmp.name)) / "repo"
        (self.root / "a").mkdir(parents=True)
        self.secret = Path(self.tmp.name) / "secret.txt"
        self.secret.write_text(SECRET)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_regular_file_is_read(self):
        (self.root / "a/f.txt").write_text("hello")
        self.assertEqual(af.read_text(self.root, "a/f.txt", 100), ("hello", None))

    def test_an_absent_file_is_none_without_a_problem(self):
        self.assertEqual(af.read_text(self.root, "a/missing.txt", 100), (None, None))
        self.assertEqual(af.read_text(self.root, "nodir/missing.txt", 100), (None, None))

    def test_a_final_symlink_is_refused(self):
        os.symlink(self.secret, self.root / "a/f.txt")
        text, problem = af.read_text(self.root, "a/f.txt", 100)
        self.assertIsNone(text)
        self.assertIn("symbolic link", problem)

    def test_a_symlinked_directory_on_the_path_is_refused(self):
        os.symlink(self.secret.parent, self.root / "b")
        text, problem = af.read_text(self.root, "b/secret.txt", 100)
        self.assertIsNone(text)
        self.assertIn("symbolic link", problem)

    def test_a_fifo_with_a_writer_attached_is_refused(self):
        fifo = self.root / "a/f.txt"
        os.mkfifo(fifo)
        rfd = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
        wfd = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
        os.write(wfd, b"data the runner must not read")
        try:
            text, problem = af.read_text(self.root, "a/f.txt", 100)
        finally:
            os.close(wfd)
            os.close(rfd)
        self.assertIsNone(text)
        self.assertIn("not a regular file", problem)

    def test_a_directory_is_refused(self):
        (self.root / "a/d").mkdir()
        text, problem = af.read_text(self.root, "a/d", 100)
        self.assertIsNone(text)
        self.assertIn("not a regular file", problem)

    def test_a_hard_link_is_refused(self):
        os.link(self.secret, self.root / "a/f.txt")
        text, problem = af.read_text(self.root, "a/f.txt", 100)
        self.assertIsNone(text)
        self.assertIn("hard link", problem)

    def test_a_file_over_the_bound_is_refused(self):
        (self.root / "a/f.txt").write_text("x" * 101)
        text, problem = af.read_text(self.root, "a/f.txt", 100)
        self.assertIsNone(text)
        self.assertIn("too large", problem)

    def test_an_oversized_file_is_refused_before_any_read(self):
        """F3(a): a huge or sparse file is refused from its size alone; nothing is read."""
        with open(self.root / "a/big.txt", "wb") as f:
            f.truncate(64 * 1024 * 1024)
        real_read = os.read
        with mock.patch.object(af.os, "read", side_effect=lambda *a: self.fail("read a file over the bound")):
            text, problem = af.read_text(self.root, "a/big.txt", 1000)
        self.assertIsNone(text)
        self.assertIn("too large", problem)
        self.assertIs(os.read, real_read)

    def test_present_sees_a_dangling_link_without_following_it(self):
        """F3(b): presence is lexists, so a dangling link is present (and then refused, not ignored)."""
        os.symlink(self.root / "nowhere", self.root / "a/dangling")
        self.assertTrue(af.present(self.root, "a/dangling"))
        self.assertFalse(af.present(self.root, "a/absent"))
        text, problem = af.read_text(self.root, "a/dangling", 100)
        self.assertIsNone(text)
        self.assertIn("symbolic link", problem)

    def test_bad_utf8_is_replaced_not_fatal(self):
        (self.root / "a/f.txt").write_bytes(b"ok \xff\xfe")
        text, problem = af.read_text(self.root, "a/f.txt", 100)
        self.assertIsNone(problem)
        self.assertTrue(text.startswith("ok "))

    def test_paths_that_leave_the_root_are_refused(self):
        for rel in ("../secret.txt", "/etc/passwd", "a/../../secret.txt", ""):
            with self.subTest(rel):
                text, problem = af.read_text(self.root, rel, 100)
                self.assertIsNone(text)
                self.assertTrue(problem)

    def test_remove_unlinks_a_link_not_its_target(self):
        os.symlink(self.secret, self.root / "a/f.txt")
        self.assertIsNone(af.remove(self.root, "a/f.txt"))
        self.assertFalse(os.path.lexists(self.root / "a/f.txt"))
        self.assertEqual(self.secret.read_text(), SECRET)

    def test_remove_leaves_a_directory_and_says_so(self):
        (self.root / "a/d").mkdir()
        problem = af.remove(self.root, "a/d")
        self.assertIn("directory", problem)
        self.assertTrue((self.root / "a/d").is_dir())

    def test_write_replaces_a_link_without_following_it(self):
        os.symlink(self.secret, self.root / "a/r.md")
        self.assertIsNone(af.write_text(self.root, "a/r.md", "new"))
        self.assertEqual(self.secret.read_text(), SECRET)
        self.assertFalse((self.root / "a/r.md").is_symlink())
        self.assertEqual((self.root / "a/r.md").read_text(), "new")

    def test_write_refuses_a_directory_and_leaves_no_temporary_file(self):
        (self.root / "a/r.md").mkdir()
        problem = af.write_text(self.root, "a/r.md", "new")
        self.assertIn("directory", problem)
        self.assertEqual(sorted(p.name for p in (self.root / "a").iterdir()), ["r.md"])

    def test_write_refuses_a_symlinked_parent(self):
        os.symlink(self.secret.parent, self.root / "linked")
        problem = af.write_text(self.root, "linked/r.md", "new")
        self.assertIn("symbolic link", problem)
        self.assertFalse((self.secret.parent / "r.md").exists())

    def test_write_creates_missing_directories(self):
        self.assertIsNone(af.write_text(self.root, "x/y/r.md", "new"))
        self.assertEqual((self.root / "x/y/r.md").read_text(), "new")

    def test_commit_problems_names_hard_links_only(self):
        (self.root / "a/plain.txt").write_text("p")
        os.link(self.secret, self.root / "a/hard.txt")
        os.symlink(self.secret, self.root / "a/soft.txt")
        found = af.commit_problems(self.root, ["a/plain.txt", "a/hard.txt", "a/soft.txt", "a/gone.txt"])
        self.assertEqual(sorted(found), ["a/hard.txt"])


if __name__ == "__main__":
    unittest.main()
