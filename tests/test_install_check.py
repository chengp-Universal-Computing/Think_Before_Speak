"""The installation check (ADR-0006 §6): guide parsing, stub runs, exports, and the real guide's commands."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research import install_check as ic

ROOT = Path(__file__).resolve().parent.parent

GUIDE = """# Guide

```bash
python3 -m unittest discover -s tests -t .
```

```console
$ python3 -m tbs list
a v1 [term] A
$ python3 -m tbs compose "x" a --json > p.json
$ python3 -m tbs verify p.json
ok sha256:1 status=ready
```

Text.

```console
$ echo hello
hello
```
"""


def _cp(stdout: str = "", code: int = 0, stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(["x"], code, stdout, stderr)


class ParseTest(unittest.TestCase):
    def test_console_blocks_only(self):
        steps = ic.parse_console(GUIDE)
        self.assertEqual([s.command for s in steps], ["python3 -m tbs list", 'python3 -m tbs compose "x" a --json > p.json',
                                                      "python3 -m tbs verify p.json", "echo hello"])
        self.assertEqual(steps[0].expected, "a v1 [term] A")
        self.assertEqual(steps[1].expected, "")
        self.assertEqual(steps[2].expected, "ok sha256:1 status=ready")
        self.assertEqual([s.block for s in steps], [1, 1, 1, 2])
        self.assertEqual(steps[0].line, 8)

    def test_an_unclosed_block_is_an_error(self):
        with self.assertRaises(ValueError):
            ic.parse_console("```console\n$ python3 -m tbs list\n")

    def test_split_command(self):
        argv, redirect, _ = ic.split_command('python3 -m tbs compose "a b" x --json > p.json')
        self.assertEqual(argv[1:], ["-m", "tbs", "compose", "a b", "x", "--json"])
        self.assertEqual(redirect, "p.json")
        for bad in ("echo hi", "python3 -m gates check", "python3 -m tbs list | head",
                    "python3 -m tbs list > /tmp/x", "python3 -m tbs list > ../x", 'python3 -m tbs elicit "x'):
            self.assertIsNone(ic.split_command(bad)[0], bad)


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_stub_outcomes(self):
        replies = iter([_cp("a v1 [term] A\n"), _cp('{"json": 1}\n'), _cp("ok sha256:2 status=ready\n", 0, "warn")])
        calls = []

        def stub(argv, **kw):
            calls.append((argv, kw))
            return next(replies)

        out = ic.run_guide(self.root, ic.parse_console(GUIDE), stub)
        self.assertEqual([o.state for o in out], ["match", "match", "differs", "not run"])
        self.assertEqual((self.root / "p.json").read_text(encoding="utf-8"), '{"json": 1}\n')
        self.assertTrue(any(d.startswith("+ok sha256:2") for d in out[2].diff))
        self.assertEqual(out[2].note, "warn")
        self.assertEqual(len(calls), 3)  # echo is never run
        self.assertEqual(calls[0][1]["cwd"], str(self.root))
        self.assertEqual(calls[0][1]["env"]["PYTHONPATH"], str(self.root))

    def test_env_drops_runner_and_key_variables(self):
        with mock.patch.dict(os.environ, {"TBS_RUNNER_CHILD": "1", "ANTHROPIC_API_KEY": "k", "TBS_JS_ENGINE": "n"}):
            env = ic.clean_env(self.root)
        for k in ic.DROP_ENV:
            self.assertNotIn(k, env)

    def test_an_os_error_is_reported(self):
        def boom(argv, **kw):
            raise OSError("no python")
        out = ic.run_guide(self.root, ic.parse_console(GUIDE)[:1], boom)
        self.assertEqual(out[0].state, "error")

    def test_check_needs_the_guide_and_every_match(self):
        self.assertFalse(ic.check(self.root)["ok"])
        (self.root / "docs").mkdir()
        (self.root / "docs" / "INSTALL.md").write_text("```console\n$ python3 -m tbs list\nA\n```\n", encoding="utf-8")
        self.assertTrue(ic.check(self.root, run=lambda argv, **kw: _cp("A\n"))["ok"])
        self.assertFalse(ic.check(self.root, run=lambda argv, **kw: _cp("B\n"))["ok"])

    def test_suite_result_decides_with_suite(self):
        (self.root / "docs").mkdir()
        (self.root / "docs" / "INSTALL.md").write_text("```console\n$ python3 -m tbs list\nA\n```\n", encoding="utf-8")

        def stub(argv, **kw):
            if argv[1:3] == ["-m", "unittest"]:
                return _cp("", 1, "FAIL: test_a (tests.test_x.T.test_a)\nRan 3 tests in 1s\n\nFAILED (failures=1)\n")
            return _cp("A\n")
        rep = ic.check(self.root, suite=True, run=stub)
        self.assertFalse(rep["ok"])
        self.assertEqual(rep["suite"]["ran"], 3)
        self.assertEqual(rep["suite"]["failed_or_errored"], ["tests.test_x.T.test_a"])
        self.assertEqual(rep["suite"]["last_line"], "FAILED (failures=1)")

    def test_summarize_suite(self):
        s = ic.summarize_suite("ERROR: test_b (m.C.test_b)\nRan 2 tests in 0.1s\n\nOK (skipped=1)\n", 0)
        self.assertEqual((s["ran"], s["passed"], s["last_line"]), (2, True, "OK (skipped=1)"))
        self.assertEqual(s["failed_or_errored"], ["m.C.test_b"])
        self.assertEqual(s["skipped"], [])

    def test_skipped_tests_are_named_with_their_reasons(self):   # session 59: the git-history test
        err = ("test_a (tests.test_x.T.test_a) ... ok\n"
               "test_git (tests.test_pool.R.test_git) ... skipped 'needs git history: no .git'\n"
               "test_doc (tests.test_y.U.test_doc)\n"
               "A docstring's first line ... skipped \"needs the owner's engine\"\n"
               "test_c (tests.test_y.U.test_c) ... ok\n"
               "\n----------------------------------------------------------------------\n"
               "Ran 4 tests in 0.2s\n\nOK (skipped=2)\n")
        s = ic.summarize_suite(err, 0)
        self.assertEqual(s["skipped"], [{"test": "tests.test_pool.R.test_git", "reason": "needs git history: no .git"},
                                        {"test": "tests.test_y.U.test_doc", "reason": "needs the owner's engine"}])
        self.assertEqual((s["ran"], s["passed"], s["last_line"]), (4, True, "OK (skipped=2)"))

    def test_the_suite_runs_verbosely(self):
        seen = []

        def stub(argv, **kw):
            seen.append(argv)
            return _cp("", 0, "Ran 0 tests in 0s\n\nOK\n")
        ic.run_suite(self.root, stub)
        self.assertEqual(seen[0][1:5], ["-m", "unittest", "discover", "-v"])

    def test_the_git_history_test_skips_only_without_git(self):
        from tests import test_pool
        method = test_pool.RepositoryPoolTest.test_committed_pool_holds
        self.assertTrue(getattr(method, "__unittest_skip__", False) is not (ic.ROOT / ".git").exists())
        self.assertIn("needs git history", getattr(method, "__unittest_skip_why__", "needs git history"))


class ExportTest(unittest.TestCase):
    def test_archive_and_worktree_exports(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d) / "repo"
            repo.mkdir()
            git = ["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t"]
            subprocess.run(git + ["init", "-q"], check=True)
            (repo / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
            (repo / "tracked.txt").write_text("t\n", encoding="utf-8")
            subprocess.run(git + ["add", "."], check=True)
            subprocess.run(git + ["commit", "-q", "-m", "c"], check=True)
            (repo / "ignored.txt").write_text("i\n", encoding="utf-8")
            (repo / "new.txt").write_text("n\n", encoding="utf-8")
            a, w = Path(d) / "a", Path(d) / "w"
            a.mkdir()
            w.mkdir()
            ic.export_ref(repo, "HEAD", a)
            self.assertEqual(sorted(p.name for p in a.iterdir()), [".gitignore", "tracked.txt"])
            self.assertEqual(ic.export_worktree(repo, w), 3)
            self.assertEqual(sorted(p.name for p in w.iterdir()), [".gitignore", "new.txt", "tracked.txt"])
            with self.assertRaises(RuntimeError):
                ic.export_ref(repo, "no-such-ref", Path(d) / "x")


class RealGuideTest(unittest.TestCase):
    def test_the_guide_parses_into_tbs_commands_only(self):
        steps = ic.parse_console((ROOT / ic.GUIDE).read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(steps), 10)
        self.assertTrue(all(ic.split_command(s.command)[0] for s in steps), [s.command for s in steps])

    def test_the_guide_matches_the_tool(self):
        # The product package and the guide alone, in a fresh folder: what a reader with an export has.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(ROOT / "tbs", root / "tbs", ignore=shutil.ignore_patterns("__pycache__"))
            (root / "docs").mkdir()
            shutil.copyfile(ROOT / ic.GUIDE, root / ic.GUIDE)
            rep = ic.check(root)
        self.assertTrue(rep["ok"], [c for c in rep["commands"] if c["state"] != "match"])


if __name__ == "__main__":
    unittest.main()
