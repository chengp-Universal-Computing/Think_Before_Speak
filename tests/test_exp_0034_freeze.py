"""EXP-0034's per-task freeze: counts only, exactly one task with the planned id, never overwrite."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.experiments import exp_0034_freeze as fz
from research.experiments.exp_0034_briefs import PLAN


def _doc(task_id: str, n: int = 1) -> dict:
    return {"schema": fz.SCHEMA, "tasks": [{"id": task_id, "context": [{"title": "t", "text": "secret words"}],
                                            "message": "m", "work_order": "w", "referents": [],
                                            "workspace": [], "checks": []} for _ in range(n)]}


class FreezeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = Path(self.tmp.name) / "src"
        self.dst = Path(self.tmp.name) / "dst"
        self.src.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, doc) -> None:
        (self.src / f"{name}.json").write_text(json.dumps(doc), encoding="utf-8")

    def run_main(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = fz.main(argv, src=self.src, dst=self.dst)
        return code, buf.getvalue()

    def test_missing_files_fail_and_nothing_is_frozen(self):
        code, out = self.run_main(["--write"])
        self.assertEqual(code, 1)
        self.assertIn(f"0 of {len(PLAN)} accepted", out)
        self.assertFalse(self.dst.exists())

    def test_accepted_task_is_copied_byte_for_byte_and_never_overwritten(self):
        tid = PLAN[0][0]
        self.write(tid, _doc(tid))
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            code, out = self.run_main(["--write"])
            self.assertEqual(code, 1)  # the other planned tasks are missing
            frozen = self.dst / f"{tid}.json"
            self.assertEqual(frozen.read_bytes(), (self.src / f"{tid}.json").read_bytes())
            self.assertIn(f"frozen {tid} ", out)
            self.assertNotIn("secret words", out)  # counts only, no content
            # The author's file changes later: the frozen copy stays, and the run says so.
            self.write(tid, _doc(tid) | {"note": "edited"})
            code, out = self.run_main(["--write"])
            self.assertIn(f"already frozen {tid}", out)
            self.assertIn("DIFFERS", out)
            self.assertNotIn(b"edited", frozen.read_bytes())

    def test_only_freezes_the_listed_tasks(self):
        a, b = PLAN[0][0], PLAN[1][0]
        self.write(a, _doc(a))
        self.write(b, _doc(b))
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            code, out = self.run_main(["--write", "--only", b])
        self.assertTrue((self.dst / f"{b}.json").exists())
        self.assertFalse((self.dst / f"{a}.json").exists())
        code, out = self.run_main(["--write", "--only", "Z99"])
        self.assertEqual(code, 2)
        self.assertIn("not in the plan", out)

    def test_merge_needs_every_task_and_never_overwrites(self):
        self.dst.mkdir()
        first = PLAN[0][0]
        (self.dst / f"{first}.json").write_text(json.dumps(_doc(first)), encoding="utf-8")
        m = fz.merge(self.dst)
        self.assertFalse(m["ok"])
        self.assertIn("not frozen yet", m["error"])
        for tid, _, _ in PLAN:
            (self.dst / f"{tid}.json").write_text(json.dumps(_doc(tid)), encoding="utf-8")
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            m = fz.merge(self.dst)
            self.assertTrue(m["ok"], m)
            dev = json.loads((self.dst.parent / "dev.json").read_text(encoding="utf-8"))
            held = json.loads((self.dst.parent / "heldout.json").read_text(encoding="utf-8"))
            self.assertEqual([t["id"] for t in dev["tasks"]], [t for t, _, _ in PLAN if t.startswith("D")])
            self.assertEqual([t["id"] for t in held["tasks"]], [t for t, _, _ in PLAN if t.startswith("H")])
            again = fz.merge(self.dst)
        self.assertFalse(again["ok"])
        self.assertIn("never overwritten", again["error"])

    def test_wrong_id_two_tasks_and_bad_json_are_rejected(self):
        a, b, c = PLAN[0][0], PLAN[1][0], PLAN[2][0]
        self.write(a, _doc("X99"))
        self.write(b, _doc(b, n=2))
        (self.src / f"{c}.json").write_text("{not json", encoding="utf-8")
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            rows = {r["id"]: r for r in (fz.inspect(t, self.src) for t in (a, b, c))}
        self.assertEqual(rows[a]["state"], "rejected")
        self.assertTrue(any("X99" in i for i in rows[a]["issues"]))
        self.assertEqual(rows[b]["state"], "rejected")
        self.assertEqual(rows[c]["state"], "rejected")

    def test_a_task_the_v2_check_rejects_is_not_frozen(self):
        tid = PLAN[0][0]
        self.write(tid, _doc(tid))
        with mock.patch.object(fz.v2, "validate_task", return_value=["context_words 120 not in 1800..2100"]):
            code, out = self.run_main(["--write"])
        self.assertEqual(code, 1)
        self.assertIn("issue: context_words", out)
        self.assertFalse((self.dst / f"{tid}.json").exists())

    def test_the_real_check_rejects_a_toy_task(self):
        tid = PLAN[0][0]
        self.write(tid, _doc(tid))
        row = fz.inspect(tid, self.src)
        self.assertEqual(row["state"], "rejected")
        self.assertTrue(row["issues"])


if __name__ == "__main__":
    unittest.main()
