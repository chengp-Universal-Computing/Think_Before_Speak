"""EXP-0034 driver: regression tests for the fourth review's findings G1 and G2
(``research/experiments/EXP-0034/driver_review4.md``), from the Reviewer's inputs
(``orchestrator/state/s44_dr4_cut.py``). Fake calls only.

A kill inside the write of a chunk record (G1), of the elicit record (G1) or of ``spend.json``
(G2) must leave every file readable, so the next run resumes and every call's dollars are counted
once: in ``spend.json`` and in the costed rows that the call-cost audit reads.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.benchmarks import cross_context as cc
from research.experiments import call_costs
from research.experiments import exp_0034 as drv
from tests.test_exp_0034_driver_part2 import DEV, Fakes, held, placeholders
from tests.test_exp_0034_driver_review import Kill, elicitor_class

KW = {"log": lambda s: None, "version": lambda: "fake", "pins": lambda: []}
REAL = Path.write_text


def cutter(name: str):
    """``Path.write_text`` that writes half of a file whose name starts with ``name`` (the file
    itself or its temporary copy), then raises ``Kill``."""
    def cut_write(self_, data, *a, **k):
        if self_.name.startswith(name):
            REAL(self_, data[: len(data) // 2], *a, **k)
            raise Kill()
        return REAL(self_, data, *a, **k)
    return cut_write


def audit_usd(out: Path) -> float:
    tot = 0.0
    for p in sorted(out.rglob("*.json")):
        tot += sum(call_costs.cost_of(r) or 0.0 for r in call_costs.rows_of(json.loads(p.read_text()), "rows[]"))
    return tot


def setup(out: Path):
    tasks = held(cc.load_tasks(DEV))
    placeholders(out, drv.DEV_CHUNKS)
    f = Fakes(tasks)
    for ph in ("senders", "writers", "gold"):
        drv.run_phase(ph, tasks, out, make_call=f.make_call, **KW)
    return tasks, f


class CutWrites(unittest.TestCase):
    def test_g1_a_cut_chunk_record_resumes(self):
        with tempfile.TemporaryDirectory() as dd:
            out = Path(dd)
            tasks, f = setup(out)
            with self.assertRaises(Kill), mock.patch.object(Path, "write_text", cutter("haiku_arm2.json")):
                drv.run_phase("heldout", tasks, out, make_call=f.make_call, **KW)
            drv.run_phase("heldout", tasks, out, make_call=f.make_call, **KW)
            self.assertEqual(len(drv.load_rows(out, "heldout")), 6 * 2 * len(tasks) * 2)
            spend = json.loads((out / "spend.json").read_text())["total_usd"]
            self.assertAlmostEqual(spend, 0.01 * len(f.calls), places=6)
            self.assertAlmostEqual(audit_usd(out), 0.01 * len(f.calls), places=6)
            self.assertEqual(list(out.rglob("*.tmp")), [])

    def test_g1_a_cut_elicit_record_resumes(self):
        with tempfile.TemporaryDirectory() as dd:
            out = Path(dd)
            tasks, f = setup(out)
            drv.run_phase("heldout", tasks, out, make_call=f.make_call, **KW)
            elicitor = elicitor_class(lambda own, n: own, lambda n: None)
            with self.assertRaises(Kill), mock.patch.object(Path, "write_text", cutter("elicit_tasks.json")):
                drv.run_phase("elicit", tasks, out, make_elicitor=elicitor, **KW)
            drv.run_phase("elicit", tasks, out, make_elicitor=elicitor, **KW)
            rec = json.loads((out / "elicit_tasks.json").read_text())
            self.assertEqual(len(rec["rows"]), len(tasks) * len(drv.ELICITOR_MODELS))
            self.assertEqual(len(rec["interrupted"]), 1)
            self.assertFalse((out / "elicit_tasks.calls.jsonl").exists())

    def test_g2_a_cut_spend_file_resumes(self):
        with tempfile.TemporaryDirectory() as dd:
            out = Path(dd)
            tasks, f = setup(out)
            before = json.loads((out / "spend.json").read_text())
            with self.assertRaises(Kill), mock.patch.object(Path, "write_text", cutter("spend.json")):
                drv.run_phase("heldout", tasks, out, make_call=f.make_call, **KW)
            kept = json.loads((out / "spend.json").read_text())        # still whole: the last saved state
            self.assertEqual(kept, before)
            drv.run_phase("heldout", tasks, out, make_call=f.make_call, **KW)
            spend = json.loads((out / "spend.json").read_text())["total_usd"]
            self.assertAlmostEqual(spend, 0.01 * len(f.calls), places=6)
            self.assertAlmostEqual(audit_usd(out), 0.01 * len(f.calls), places=6)


if __name__ == "__main__":
    unittest.main()
