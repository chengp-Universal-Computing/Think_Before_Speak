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


def run(statuses: list[str], dirty: list[str] | None, argv: list[str]) -> tuple[int, str]:
    cases = [CASE, OTHER][:len(statuses)]
    by_name = {c.name: s for c, s in zip(cases, statuses)}
    buf = io.StringIO()
    with mock.patch.object(rp, "select", lambda names: cases), \
            mock.patch.object(rp, "run_case", lambda c, root, local: rp.Result(c, by_name[c.name])), \
            mock.patch.object(rp, "uncommitted", lambda cs: dirty), \
            mock.patch.object(rp, "head", lambda: "abc123"), \
            contextlib.redirect_stdout(buf):
        code = cli.main(argv)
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


class NotVacuous(unittest.TestCase):
    """Each mutant of the CLI (the second review's probe P6 and two more) fails an ExitStatus test."""

    MUTANTS = {
        "never fails": ("failed = any(r.status in rp.FAILING for r in results)", "failed = False"),
        "no --require-committed": ("if a.require_committed and (dirty is None or dirty):", "if False:"),
        "unknown git status passes": ("(dirty is None or dirty)", "(dirty)"),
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
