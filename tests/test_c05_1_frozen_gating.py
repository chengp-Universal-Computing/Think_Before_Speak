"""Cycle 05.1: what is gated is exactly what is committed.

The runner used to gate the working tree and then ``git add`` it, so a process an agent left running
could change a file (or plant a hard link) between the gates and the commit. Now it stages the
changes through safe descriptors, gates an export of that staged tree, and commits exactly that
tree; commits that are not gated (checkpoints, champion promotions) hold only files the runner
wrote. Agents cannot write ``.git``, so the index cannot change under the runner.
"""

import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from orchestrator import agent_files
from orchestrator.gitops import Git
from orchestrator.runner import _GateReport, _GateResult
from tests.helpers import git, make_repo_with_remote
from tests.test_runner_v2 import BRANCH, Base, Stub

SECRET = "FAKE-SECRET-frozen-gating-not-real"


class FrozenGating(Base):
    def setUp(self):
        super().setUp()
        self.outside = Path(self.tmp.name) / "outside"
        self.outside.mkdir()
        self.secret = self.outside / "secret.txt"
        self.secret.write_text(SECRET + "\n")

    def pushed(self):
        return git(self.remote, "log", "--all", "-p", "--format=%H%n%B")

    def test_a_change_during_gating_is_not_committed_and_is_gated_later(self):
        seen = []

        def gates(root, changed, h, champion):
            seen.append((Path(root) / "work/s001.txt").read_text() if (Path(root) / "work/s001.txt").exists() else None)
            if len(seen) == 1:  # a process the agent left behind rewrites the file while the gates run
                (self.repo / "work/s001.txt").write_text("swapped in after the gates started\n")
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])

        r, _ = self.make(gate_fn=gates, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertEqual(seen[0], "call 1\n", "the gates read the staged export, not the live tree")
        self.assertEqual(git(self.repo, "show", "HEAD:work/s001.txt"), "call 1", "the commit holds what was gated")
        self.assertIn("work/s001.txt", git(self.repo, "status", "--porcelain"), "the later change waits for the next gates")
        r.run(max_iterations=1)
        self.assertEqual(seen[1], "swapped in after the gates started\n")

    def test_a_hard_link_planted_after_the_check_is_never_staged(self):
        def act(c):
            (c / "work").mkdir(exist_ok=True)
            os.link(self.secret, c / "work/leak.txt")
        r, _ = self.make(agent=Stub(self.clock, actions={1: act}), cycles=1, cycle_hours=2)
        r.init()
        with mock.patch.object(agent_files, "commit_problems", return_value={}):  # the check is passed by a race
            r.run(max_iterations=1)
        self.assertNotIn("work/leak.txt", git(self.repo, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertNotIn(SECRET, self.pushed())

    def test_the_checkpoint_commit_holds_only_runner_files(self):
        r, _ = self.make(cycles=1, cycle_hours=1)
        r.init()
        real = r.write_cycle_report

        def report_and_stray(k, cp):
            (self.repo / "stray.txt").write_text("written after the last gates\n")
            return real(k, cp)
        with mock.patch.object(r, "write_cycle_report", report_and_stray):
            self.assertEqual(r.run(), "completed")
        files = git(self.repo, "show", "--name-only", "--format=", r.state["cycles"]["1"]["checkpoint_commit"]).splitlines()
        self.assertNotIn("stray.txt", files)
        self.assertIn("reports/CYCLE_01.md", files)
        self.assertIn("orchestrator/checkpoints/cycle_01.json", files)
        self.assertIn("stray.txt", git(self.repo, "status", "--porcelain"))

    def test_a_promotion_commit_holds_only_the_champion(self):
        def promoting(root, changed, h, champion):
            (self.repo / "late.txt").write_text("not gated\n")  # appears while the gates run
            return _GateReport([_GateResult("unit_tests", True, "stand-in"),
                                _GateResult("benchmark_non_regression", True, "f1",
                                            {"benchmark": "b", "f1": 0.99, "precision": 1.0, "recall": 0.98})])
        r, _ = self.make(gate_fn=promoting, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        log = git(self.repo, "log", "--format=%H %s").splitlines()
        promo = next(l.split()[0] for l in log if "Promote research champion" in l)
        self.assertEqual(git(self.repo, "show", "--name-only", "--format=", promo).splitlines(),
                         ["orchestrator/checkpoints/champion.json"])
        self.assertNotIn("late.txt", git(self.repo, "ls-tree", "-r", "--name-only", "HEAD"))

    def test_a_link_pointing_outside_does_not_stop_gating(self):
        r, _ = self.make(agent=Stub(self.clock, actions={1: lambda c: os.symlink("/etc/passwd", c / "work/link")}),
                         cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(max_iterations=1), "paused")
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")
        self.assertTrue(any(e["kind"] == "export_skipped" for e in r.state["events"]))
        self.assertEqual(git(self.repo, "cat-file", "-p", "HEAD:work/link"), "/etc/passwd", "committed as a link")


class SafeStaging(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        self.g = Git(self.repo)
        self.outside = Path(self.tmp.name) / "secret.txt"
        self.outside.write_text(SECRET)

    def tearDown(self):
        self.tmp.cleanup()

    def staged(self):
        return git(self.repo, "diff", "--cached", "--name-only").splitlines()

    def test_regular_link_and_deletion_are_staged(self):
        (self.repo / "a.txt").write_text("a\n")
        os.symlink("README.md", self.repo / "l")
        (self.repo / "README.md").unlink()
        self.assertEqual(self.g.stage(["a.txt", "l", "README.md"]), [])
        self.assertEqual(sorted(self.staged()), ["README.md", "a.txt", "l"])
        self.assertEqual(git(self.repo, "ls-files", "-s", "l").split()[0], "120000")

    def test_hard_links_fifos_and_directories_are_refused(self):
        os.link(self.outside, self.repo / "hard.txt")
        os.mkfifo(self.repo / "fifo")
        (self.repo / "dir").mkdir()
        problems = self.g.stage(["hard.txt", "fifo", "dir"])
        self.assertEqual(len(problems), 3, problems)
        self.assertEqual(self.staged(), [])

    def test_staged_bytes_are_the_bytes_read(self):
        (self.repo / "a.txt").write_bytes(b"\x00\xffbinary\n")
        self.g.stage(["a.txt"])
        blob = subprocess.run(["git", "show", ":a.txt"], cwd=self.repo, capture_output=True).stdout
        self.assertEqual(blob, b"\x00\xffbinary\n")

    def test_the_exported_tree_is_the_staged_tree(self):
        (self.repo / "a.txt").write_text("staged\n")
        self.g.stage(["a.txt"])
        tree = self.g.write_tree()
        (self.repo / "a.txt").write_text("changed later\n")
        dest = Path(self.tmp.name) / "export"
        self.assertEqual(self.g.export_tree(tree, dest), [])
        self.assertEqual((dest / "a.txt").read_text(), "staged\n")
        self.assertTrue((dest / ".git").is_file())


if __name__ == "__main__":
    unittest.main()
