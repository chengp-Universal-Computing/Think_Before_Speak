"""REV-0008's findings reproduce on the frozen linker v2 (research/experiments/exp_0045_rev_repro.py)."""

import unittest

from research.experiments import exp_0045_rev_repro as rr


class ReproTest(unittest.TestCase):
    def test_every_case_reproduces(self):
        rows = rr.run()
        self.assertTrue(rows)
        for r in rows:
            self.assertTrue(r["reproduced"], r)

    def test_case_names_are_unique(self):
        names = [c[0] for c in rr.CASES]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
