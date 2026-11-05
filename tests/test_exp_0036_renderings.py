"""EXP-0036: renderings of EXP-0024's closures, measured deterministically on the frozen v1 tasks."""

from __future__ import annotations

import unittest

from research.experiments import exp_0036_renderings as exp


class RenderingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = exp.run()

    def test_frozen_task_files(self):
        hashes = {k.rsplit("/", 1)[-1]: v[:12] for k, v in self.rep["task_files"].items()}
        self.assertEqual(hashes, {"dev.json": "dacb8156c9fd", "heldout.json": "6cbd5e41e99c"})

    def test_inlining_is_a_no_op_on_these_tasks(self):
        for arm in exp.ARMS:
            for name in ("md_inline1", "md_inline2"):
                s = self.rep["summary"][arm][name]
                self.assertEqual(s["differs_from_control"], 0, (arm, name))
                self.assertEqual(s["vs_control_chars"], 1.0)

    def test_json_doubles_the_size_and_loses_nothing(self):
        for arm in exp.ARMS:
            s = self.rep["summary"][arm]["json"]
            self.assertGreater(s["vs_control_chars"], 2.0)
            self.assertLess(s["vs_control_chars"], 2.1)
            self.assertEqual(s["tasks_where_values_survive"], s["tasks"])
            self.assertEqual(s["extra"], ["H02:k6"])  # "35" inside a sha256 hash string

    def test_values_only_estimate_keeps_every_value_at_about_two_thirds(self):
        for arm, ratio in (("3", 0.633), ("3L", 0.648)):
            ve = self.rep["summary"][arm]["values_view_estimate"]
            self.assertAlmostEqual(ve["vs_control_chars"], ratio, delta=0.0006)  # printed with 3 digits
            self.assertEqual(ve["tasks_where_values_survive"], ve["tasks"])
        comp = self.rep["summary"]["3"]["composition_share"]
        self.assertAlmostEqual(sum(comp.values()), 1.0, delta=0.002)
        self.assertAlmostEqual(comp["intent"], 0.110, delta=0.0006)  # the message, repeated as the packet's title

    def test_every_rendering_keeps_every_required_value_the_control_carries(self):
        for row in self.rep["rows"]:
            for name, r in row["renderings"].items():
                self.assertTrue(r["survives"], (row["task"], row["arm"], name))


if __name__ == "__main__":
    unittest.main()
