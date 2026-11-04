"""EXP-0023 (``research/experiments/exp_0023.py``): every planted resolver fault stays caught.

If a change to the generator or the oracle in ``tests/test_resolver.py`` lets one of these faults
pass every seed, the resolver tests have gone blind to that rule of spec §4.2.
"""

from __future__ import annotations

import unittest

import tbs.resolver as R
from research.experiments import exp_0023 as X


class PlantedFaultTests(unittest.TestCase):
    def test_every_mutant_is_caught_and_the_resolver_is_restored(self):
        for name in list(X.TARGET_MUTANTS) + list(X.REPORT_MUTANTS):
            with self.subTest(name):
                self.assertGreater(X.caught(name), 0)
                self.assertIs(R.resolve_target, X._target)

    def test_the_unplanted_resolver_matches_on_every_seed(self):
        self.assertEqual(X.caught("none"), 0)


if __name__ == "__main__":
    unittest.main()
