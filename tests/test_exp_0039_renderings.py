"""EXP-0039: the compact and values-only 0.2 renderings (runner session 46), measured on both
frozen task sets against the 0.2 markdown control. Pins the recorded results and checks that the
committed sizes file is what the driver produces today."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from research.experiments import exp_0039_renderings as exp

SIZES = Path(__file__).resolve().parent.parent / "research/experiments/EXP-0039/sizes.json"


class RenderingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = exp.run()

    def test_frozen_inputs(self):
        files = {k: v[:12] for k, v in self.rep["files"].items()}
        self.assertEqual(files["tbs/packet02.py"], "c20476d4da1c")              # EXP-0034's pin
        self.assertEqual(files["tbs/candidates/render02_values.py"], "f0040ec9cc1a")
        self.assertEqual(files["tbs/candidates/render02_compact.py"], "624bca0c1c24")
        tasks = {k: v[:12] for k, v in self.rep["task_files"].items()}
        self.assertEqual(tasks, {"research/benchmarks/cross_context_v1/dev.json": "dacb8156c9fd",
                                 "research/benchmarks/cross_context_v1/heldout.json": "6cbd5e41e99c",
                                 "research/benchmarks/cross_context_v2/dev.json": "11967afa8aca",
                                 "research/benchmarks/cross_context_v2/heldout.json": "119fd857e9c5"})

    def test_packet_counts(self):
        s = self.rep["summary"]
        self.assertEqual([s[k]["packets"] for k in ("v1/3", "v1/3L", "v2/3", "v2/3L", "v2/3S", "all")],
                         [10, 10, 14, 14, 14, 62])

    def test_every_required_value_survives_in_both_candidates(self):
        for row in self.rep["rows"]:
            for name, r in row["renderings"].items():
                self.assertTrue(r["survives"], (row["set"], row["task"], row["arm"], name))
                self.assertEqual(r["lost"], [], (row["task"], row["arm"], name))
                self.assertEqual(r["extra"], [], (row["task"], row["arm"], name))

    def test_values_is_the_exp_0036_estimate_on_every_packet(self):
        self.assertTrue(all(r["values_equals_exp_0036_estimate"] for r in self.rep["rows"]))

    def test_sizes(self):
        s = self.rep["summary"]
        want = {("v1/3", "values"): 0.633, ("v1/3L", "values"): 0.648, ("v2/3", "values"): 0.640,
                ("v2/3L", "values"): 0.664, ("v2/3S", "values"): 0.756, ("all", "values"): 0.676,
                ("v1/3", "compact"): 0.920, ("v1/3L", "compact"): 0.926, ("v2/3S", "compact"): 0.943,
                ("all", "compact"): 0.927}
        for (key, name), ratio in want.items():
            self.assertAlmostEqual(s[key][name]["vs_control_chars"], ratio, delta=0.0006, msg=(key, name))
        self.assertAlmostEqual(s["all"]["values"]["vs_control_prompt_chars"], 0.736, delta=0.0006)
        self.assertAlmostEqual(s["all"]["compact"]["vs_control_prompt_chars"], 0.941, delta=0.0006)
        for row in self.rep["rows"]:                       # each candidate is smaller on every packet
            self.assertLess(row["renderings"]["values"]["chars"], row["renderings"]["compact"]["chars"])
            self.assertLess(row["renderings"]["compact"]["chars"], row["renderings"]["md"]["chars"])

    def test_committed_sizes_file_is_reproduced(self):
        self.assertEqual(json.loads(SIZES.read_text(encoding="utf-8")), json.loads(json.dumps(self.rep)))


if __name__ == "__main__":
    unittest.main()
