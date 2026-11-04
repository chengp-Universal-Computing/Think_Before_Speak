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

    def test_each_mutation_changes_the_text_and_names_a_finding(self):
        for finding, what, old, new in m.MUTATIONS:
            self.assertNotEqual(old, new, what)
            self.assertRegex(finding, r"^[VW]\d+$")  # V: first review; W: second review (session 49)


if __name__ == "__main__":
    unittest.main()
