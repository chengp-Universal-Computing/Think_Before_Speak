"""EXP-0037's mutation list stays applicable: each mutation's old text occurs once in the harness.

The mutation run itself (python3 -m research.experiments.exp_0037_mutations, about 75 s) is not
part of the suite; its output is recorded in research/experiments/EXP-0037-reproduction-harness.md.
"""

from __future__ import annotations

import unittest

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
            self.assertRegex(finding, r"^[VW]\d+$")  # V: first review; W: second review (session 49)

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


if __name__ == "__main__":
    unittest.main()
