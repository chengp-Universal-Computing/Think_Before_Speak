"""EXP-0025's script reports every comparison equal (closure 0.1 mode against the Cycle 1 composer)."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from research.experiments import exp_0025


class Exp0025(unittest.TestCase):
    def test_every_comparison_is_equal(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = exp_0025.main()
        stats = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(stats["equal_json"], stats["generated"])
        self.assertEqual(stats["equal_markdown"], stats["generated"])
        self.assertEqual((stats["cycle1_packets"], stats["cycle1_identical"]), (55, 55))
        self.assertGreater(min(stats["notes_undefined"], stats["notes_depth"]), 30)


if __name__ == "__main__":
    unittest.main()
