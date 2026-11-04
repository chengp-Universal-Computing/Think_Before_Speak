"""EXP-0037's mutation list stays applicable: each mutation's old text occurs once in the harness.

The mutation run itself (python3 -m research.experiments.exp_0037_mutations, about 75 s) is not
part of the suite; its output is recorded in research/experiments/EXP-0037-reproduction-harness.md.
"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

from research.experiments import exp_0037_mutations as m


class MutationListTest(unittest.TestCase):
    def test_each_mutation_applies_once(self):
        text = (m.ROOT / m.TARGET).read_text(encoding="utf-8")
        self.assertEqual(m.applicable(text), [f"{i}:1" for i in range(len(m.MUTATIONS))])
        tests = (m.ROOT / m.TESTS).read_text(encoding="utf-8")
        self.assertEqual(m.applicable(tests, m.TEST_MUTATIONS), [f"{i}:1" for i in range(len(m.TEST_MUTATIONS))])

    def test_each_mutation_changes_the_text_and_names_a_finding(self):
        for finding, what, old, new in (*m.MUTATIONS, *m.TEST_MUTATIONS):
            self.assertNotEqual(old, new, what)
            # V: first review; W: second review (session 49); R: third review (session 52);
            # Q: fourth review (session 53); F: fifth review (session 60)
            self.assertRegex(finding, r"^[VWRQF]\d+$")

    def test_verdict(self):  # W15: only a named failing test is a catch
        fail = "F.\n=====\nFAIL: test_facts (tests.test_reproduce.CaptureLinkTest.test_facts)\n---\nFAILED (failures=1)\n"
        self.assertEqual(m.verdict(1, fail), ("caught", ["test_facts"]))
        self.assertEqual(m.verdict(0, "..\nRan 2 tests\n\nOK\n"), ("survived", []))
        load = ("E\n=====\nERROR: test_reproduce (unittest.loader._FailedTest.test_reproduce)\n---\n"
                "ImportError: Failed to import test module: test_reproduce\nFAILED (errors=1)\n")
        self.assertEqual(m.verdict(1, load)[0], "invalid")  # the mutant broke the module, no test ran
        self.assertEqual(m.verdict(1, "Traceback (most recent call last):\nSyntaxError: invalid syntax\n")[0],
                         "invalid")
        self.assertEqual(m.verdict(-9, "")[0], "invalid")  # killed
        fixture = "E\n=====\nERROR: setUpClass (tests.test_reproduce.RealCasesTest)\n---\nFAILED (errors=1)\n"
        self.assertEqual(m.verdict(1, fixture)[0], "invalid")  # R9: a fixture error names no test

    def test_a_failing_control_stops_the_check(self):  # R9: the script ran no control
        def check(control):
            calls = []

            def fake(old, new, target=m.TARGET):
                calls.append(old)
                if old is None:
                    return control, "FAILED [test_x]" if control != "survived" else "OK"
                return "caught", "FAILED [test_y]"
            with mock.patch.object(m, "run_one", fake), contextlib.redirect_stdout(io.StringIO()) as out:
                code = m.main()
            return code, calls, out.getvalue()
        code, calls, out = check("caught")  # the unmutated copy fails a test
        self.assertEqual((code, calls), (2, [None]))  # no mutant ran
        self.assertIn("control  FAILS", out)
        code, calls, out = check("survived")
        self.assertEqual(code, 0, out)
        self.assertEqual(calls[0], None)
        self.assertEqual(len(calls), 1 + len(m.MUTATIONS) + len(m.TEST_MUTATIONS))


class NotVacuous(unittest.TestCase):
    """Each mutant of the mutation check itself (R9, session 52) fails a MutationListTest test."""

    MUTANTS = {
        "no control": ('    if control != "survived":\n', "    if False:\n"),
        "a fixture error counts as caught": (" - FIXTURES)", ")"),
    }

    def test_each_mutant_is_caught(self):
        import sys
        import types
        src = Path(m.__file__).read_text(encoding="utf-8")
        for name, (old, new) in self.MUTANTS.items():
            self.assertEqual(src.count(old), 1, name)
            mutant = types.ModuleType("mutant_exp_0037_mutations")
            mutant.__file__ = m.__file__
            exec(compile(src.replace(old, new), "mutant_exp_0037_mutations", "exec"), mutant.__dict__)
            with mock.patch.object(sys.modules[__name__], "m", mutant):
                res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(
                    unittest.defaultTestLoader.loadTestsFromTestCase(MutationListTest))
            self.assertGreater(len(res.failures) + len(res.errors), 0, name)


if __name__ == "__main__":
    unittest.main()
