"""Tests of the reproduction harness's CLI exit status (runner session 48; the EXP-0037 second
review's W6: a ``main()`` that never failed, without ``--require-committed``, passed every test).
The cases are stand-ins: ``select``, ``run_case``, ``uncommitted`` and ``head`` are patched, so no
driver runs."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from research import reproduce as rp
from research.reproduce import __main__ as cli

CASE = rp.Case("T/one", "research/experiments/EXP-0041-rev7-values-0.2.md", "research.experiments.exp_0041_rev7")
OTHER = rp.Case("T/two", "research/experiments/EXP-0041-rev7-values-0.2.md", "research.experiments.exp_0041_rev7")


RAN = (rp.MATCH, rp.DIFFERS, rp.ERROR)  # the statuses of a run that started the driver


def run(statuses: list[str], dirty: list[str] | None, argv: list[str],
        opened: dict[str, tuple[str, ...] | None] | None = None, calls: list | None = None) -> tuple[int, str]:
    """``opened``: what each case's run recorded (R1; by default one file for a run, None otherwise);
    ``calls`` collects the ``opened`` mapping that ``uncommitted`` was given."""
    cases = [CASE, OTHER][:len(statuses)]
    by_name = {c.name: s for c, s in zip(cases, statuses)}
    opened = opened or {}
    default = {c.name: (("research/data.json",) if by_name[c.name] in RAN else None) for c in cases}

    def uncommitted(cs, opened=None):
        if calls is not None:
            calls.append(opened)
        return dirty

    buf = io.StringIO()
    with mock.patch.object(rp, "select", lambda names: cases), \
            mock.patch.object(rp, "run_case", lambda c, root, local: rp.Result(
                c, by_name[c.name], opened=opened.get(c.name, default[c.name]))), \
            mock.patch.object(rp, "uncommitted", uncommitted), \
            mock.patch.object(rp, "head", lambda: "abc123"), \
            contextlib.redirect_stdout(buf):
        code = cli.main(argv)
    return code, buf.getvalue()


def run_capture(messages: list[str]) -> tuple[int, str]:
    by_case = dict(zip(["T/one", "T/two"], messages))
    buf = io.StringIO()
    with mock.patch.object(rp, "select", lambda names: [CASE, OTHER][:len(messages)]), \
            mock.patch.object(rp, "capture", lambda c, force=False: by_case[c.name]), \
            contextlib.redirect_stdout(buf):
        code = cli.main(["--capture"])
    return code, buf.getvalue()


class ExitStatus(unittest.TestCase):
    def test_all_match_and_committed_is_zero(self):
        for argv in ([], ["--require-committed"]):
            code, out = run([rp.MATCH, rp.MATCH], [], argv)
            self.assertEqual(code, 0, out)
            self.assertTrue(out.startswith("head abc123\n"))
            self.assertIn("2 cases: 2 match", out)
            self.assertIn("uncommitted inputs: 0", out)

    def test_each_failing_status_is_one(self):
        for status in rp.FAILING:
            code, out = run([rp.MATCH, status], [], [])
            self.assertEqual(code, 1, (status, out))

    def test_local_and_unreproducible_do_not_fail(self):
        code, out = run([rp.LOCAL, rp.UNREPRODUCIBLE], [], ["--require-committed"])
        self.assertEqual(code, 0, out)

    def test_uncommitted_inputs_fail_only_with_require_committed(self):
        code, out = run([rp.MATCH], ["research/x.py"], [])
        self.assertEqual(code, 0, out)
        self.assertIn("uncommitted inputs: 1 (research/x.py)", out)
        code, _ = run([rp.MATCH], ["research/x.py"], ["--require-committed"])
        self.assertEqual(code, 1)

    def test_unknown_git_status_fails_with_require_committed(self):
        code, out = run([rp.MATCH], None, [])
        self.assertEqual(code, 0, out)
        self.assertIn("uncommitted inputs: unknown (git status failed)", out)
        code, _ = run([rp.MATCH], None, ["--require-committed"])
        self.assertEqual(code, 1)

    def test_opened_files_reach_the_committed_check(self):  # R1
        calls = []
        # two tree files, and a path where nothing exists (Q6: passed to git, not counted as a file)
        files = ("research/__init__.py", "research/reproduce/__init__.py", "research/no-such-file.json")
        code, out = run([rp.MATCH, rp.LOCAL], [], ["--require-committed"], opened={"T/one": files}, calls=calls)
        self.assertEqual(code, 0, out)
        self.assertEqual(calls, [{"T/one": files}])  # not T/two: it did not run
        self.assertIn("run-time inputs: 2 tree files opened by 1 runs", out)

    def test_a_match_without_a_record_fails_with_require_committed(self):  # R1
        code, out = run([rp.MATCH, rp.MATCH], [], [], opened={"T/two": None})
        self.assertEqual(code, 0, out)
        self.assertIn("not recorded for T/two", out)
        code, _ = run([rp.MATCH, rp.MATCH], [], ["--require-committed"], opened={"T/two": None})
        self.assertEqual(code, 1)
        code, _ = run([rp.MATCH, rp.MATCH], [], ["--require-committed"], opened={"T/two": ()})  # none opened
        self.assertEqual(code, 0)

    def test_a_refused_capture_is_one(self):  # R5: --capture exited 0 when every capture was refused
        code, out = run_capture(["T/one: exit 1 (expected 0): boom; not captured"])
        self.assertEqual(code, 1, out)
        code, _ = run_capture(["T/one: wrote x (3 bytes)", "T/two: missing y; not captured"])
        self.assertEqual(code, 1)
        code, out = run_capture(["T/one: wrote x (3 bytes)",
                                 "T/two: x exists; not overwritten (use --force, and record why)"])
        self.assertEqual(code, 0, out)
        code, _ = run_capture(["T/one: compares with the record's own file z; nothing to capture"])
        self.assertEqual(code, 0)


class NotVacuous(unittest.TestCase):
    """Each mutant of the CLI (the second review's probe P6 and two more; the third review's R1 and
    R5, session 52; the fourth review's Q6, session 53) fails an ExitStatus test."""

    MUTANTS = {
        "never fails": ("failed = any(r.status in rp.FAILING for r in results)", "failed = False"),
        "no --require-committed": ("if a.require_committed and (dirty is None or dirty):", "if False:"),
        "unknown git status passes": ("(dirty is None or dirty)", "(dirty)"),
        "opened files not checked (R1)": ("dirty = rp.uncommitted(cases, opened=opened)",
                                          "dirty = rp.uncommitted(cases)"),
        "a run without a record passes (R1)": ("if a.require_committed and unrecorded:", "if False:"),
        "a refused capture exits 0 (R5)": ("return 1 if refused else 0", "return 0"),
        "a missing path counts as a tree file (Q6)": ("for p in files if (rp.ROOT / p).is_file()}", "for p in files}"),
    }

    def test_each_mutant_is_caught(self):
        import sys
        import types
        from pathlib import Path
        src = Path(cli.__file__).read_text(encoding="utf-8")
        for name, (old, new) in self.MUTANTS.items():
            self.assertEqual(src.count(old), 1, name)
            mutant = types.ModuleType("mutant_cli")
            exec(compile(src.replace(old, new), "mutant_cli", "exec"), mutant.__dict__)
            with mock.patch.object(sys.modules[__name__], "cli", mutant):
                res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(
                    unittest.defaultTestLoader.loadTestsFromTestCase(ExitStatus))
            self.assertGreater(len(res.failures) + len(res.errors), 0, name)


if __name__ == "__main__":
    unittest.main()
