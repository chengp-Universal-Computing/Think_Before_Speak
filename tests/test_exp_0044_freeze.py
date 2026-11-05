"""EXP-0044's per-task freeze: EXP-0034's rules on H31 to H38, and a held-out-only merge."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.experiments import exp_0044_freeze as fz
from research.experiments.exp_0044_briefs import PLAN

IDS = [t for t, _, _ in PLAN]


def _doc(task_id: str, n: int = 1) -> dict:
    return {"schema": fz.SCHEMA, "tasks": [{"id": task_id, "context": [{"title": "t", "text": "secret words"}],
                                            "message": "m", "work_order": "w", "referents": [],
                                            "workspace": [], "checks": []} for _ in range(n)]}


class FreezeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = Path(self.tmp.name) / "src"
        self.dst = Path(self.tmp.name) / "bench" / "tasks"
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

    def test_paths_are_v3s(self):
        self.assertEqual(fz.SRC.parts[-3:], ("orchestrator", "state", "cc_v3"))
        self.assertEqual(fz.DST.parts[-4:], ("research", "benchmarks", "cross_context_v3", "tasks"))
        self.assertEqual(IDS, [f"H{n}" for n in range(31, 39)])

    def test_missing_files_fail_and_nothing_is_frozen(self):
        code, out = self.run_main(["--write"])
        self.assertEqual(code, 1)
        self.assertIn("0 of 8 accepted", out)
        self.assertFalse(self.dst.exists())

    def test_accepted_task_is_copied_byte_for_byte_and_never_overwritten(self):
        tid = IDS[0]
        self.write(tid, _doc(tid))
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            code, out = self.run_main(["--write", "--only", tid])
            self.assertEqual(code, 1)  # the other planned tasks are missing
            frozen = self.dst / f"{tid}.json"
            self.assertEqual(frozen.read_bytes(), (self.src / f"{tid}.json").read_bytes())
            self.assertIn(f"frozen {tid} ", out)
            self.assertNotIn("secret words", out)  # counts only, no content
            self.write(tid, _doc(tid) | {"note": "edited"})
            code, out = self.run_main(["--write", "--only", tid])
            self.assertIn(f"already frozen {tid}", out)
            self.assertIn("DIFFERS", out)
            self.assertNotIn(b"edited", frozen.read_bytes())

    def test_only_freezes_the_listed_tasks_and_refuses_unknown_ids(self):
        a, b = IDS[0], IDS[1]
        self.write(a, _doc(a))
        self.write(b, _doc(b))
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            self.run_main(["--write", "--only", b])
        self.assertTrue((self.dst / f"{b}.json").exists())
        self.assertFalse((self.dst / f"{a}.json").exists())
        code, out = self.run_main(["--write", "--only", "H11"])  # an EXP-0034 id
        self.assertEqual(code, 2)
        self.assertIn("not in the plan", out)

    def test_a_task_the_check_rejects_is_not_frozen_and_its_issues_are_counted_not_shown(self):
        tid = IDS[0]
        self.write(tid, _doc(tid))
        issues = ["concept secret-id: relation target missing-id not found", "context_words 120 not in 1800..2100"]
        with mock.patch.object(fz.v2, "validate_task", return_value=issues):
            code, out = self.run_main(["--write"])
            self.assertEqual(code, 1)
            self.assertIn(f"{tid} rejected", out)
            self.assertIn("  issues: 2", out)
            self.assertNotIn("secret-id", out)  # issue lines can quote held-out ids (plan review P8)
            self.assertNotIn("not in 1800..2100", out)
            self.assertFalse((self.dst / f"{tid}.json").exists())
            code, out = self.run_main(["--show-issues"])
        self.assertIn("issue: concept secret-id", out)

    def test_the_real_check_rejects_a_toy_task(self):
        tid = IDS[0]
        self.write(tid, _doc(tid))
        row = fz.inspect(tid, self.src)
        self.assertEqual(row["state"], "rejected")
        self.assertTrue(row["issues"])

    def test_merge_needs_every_task_unless_allowed_and_never_overwrites(self):
        self.dst.mkdir(parents=True)
        for tid in IDS[:7]:
            (self.dst / f"{tid}.json").write_text(json.dumps(_doc(tid)), encoding="utf-8")
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            m = fz.merge(self.dst)
            self.assertFalse(m["ok"])
            self.assertIn("not frozen yet: H38", m["error"])
            m = fz.merge(self.dst, allow_missing=True)
            self.assertTrue(m["ok"], m)
            self.assertEqual(m["left_out"], ["H38"])
            held = json.loads((self.dst.parent / "merged" / "heldout.json").read_text(encoding="utf-8"))
            self.assertEqual([t["id"] for t in held["tasks"]], IDS[:7])
            self.assertFalse((self.dst.parent / "dev.json").exists())
            self.assertFalse((self.dst.parent / "heldout.json").exists())  # in merged/, not beside tasks/
            again = fz.merge(self.dst, allow_missing=True)
        self.assertFalse(again["ok"])
        self.assertIn("never overwritten", again["error"])

    def test_merge_refuses_a_frozen_file_the_check_now_rejects(self):
        self.dst.mkdir(parents=True)
        for tid in IDS:
            (self.dst / f"{tid}.json").write_text(json.dumps(_doc(tid)), encoding="utf-8")
        with mock.patch.object(fz.v2, "validate_task", return_value=["bad"]):
            m = fz.merge(self.dst)
        self.assertFalse(m["ok"])
        self.assertIn("no longer holds one accepted task", m["error"])
        self.assertFalse((self.dst.parent / "merged" / "heldout.json").exists())

    def test_cli_merge(self):
        self.dst.mkdir(parents=True)
        for tid in IDS:
            (self.dst / f"{tid}.json").write_text(json.dumps(_doc(tid)), encoding="utf-8")
        with mock.patch.object(fz.v2, "validate_task", return_value=[]):
            code, out = self.run_main(["--merge"])
        self.assertEqual(code, 0, out)
        self.assertIn("merged heldout.json ", out)
        self.assertIn("(8 tasks: H31, H32", out)


if __name__ == "__main__":
    unittest.main()
