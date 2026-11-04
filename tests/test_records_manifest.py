"""The records manifest (``research/records_manifest.py``, ADR-0006 §10; runner session 59)."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from research import records_manifest as rm

PLANTED = {
    "orchestrator/state/run_state.json": ("runner", "{}"),
    "orchestrator/state/runner.log": ("runner", "started\n"),
    "orchestrator/state/sessions/session_0001.json": ("runner", '{"session": 1}'),
    "orchestrator/state/sessions/session_0001_gates.json": ("runner", "[]"),
    "orchestrator/state/handoff.json": ("handoff", "{}"),
    "orchestrator/state/handoff.md": ("handoff", "# h\n"),
    "orchestrator/state/handoff_ws.json": ("handoff", "{}"),
    "orchestrator/state/handoff_ws.s20.bak.json": ("handoff", "{}"),
    "orchestrator/state/s51_handoffs/handoff.md": ("handoff", "# old\n"),
    "orchestrator/state/s55/author_replies.md": ("authoring", "replies\n"),
    "orchestrator/state/s58_rev_driver.md": ("review", "notes\n"),
    "orchestrator/state/s59_rev_pipe_out/dev/haiku.json": ("review", "{}"),
    "orchestrator/state/s55_planrev.md": ("review", "plan notes\n"),
    "orchestrator/state/s39_fc_a.py": ("review", "print(1)\n"),
}
DECOYS = ("orchestrator/state/cc_v3/H31.json", "orchestrator/state/s55/freeze_1.txt", "orchestrator/state/x.py",
          "orchestrator/state/s58/build_handoff.py", "orchestrator/state/sessions/notes.txt",
          "orchestrator/state/__pycache__/s1_rev_x.pyc", "research/benchmarks/cross_context_v3/tasks/H31.json")


class Planted(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        for rel, (_cat, text) in PLANTED.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8")
        for rel in DECOYS:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("held-out or unrelated text", encoding="utf-8")

    def tearDown(self):
        self.dir.cleanup()

    def test_lists_exactly_the_categories_files_with_size_and_hash_only(self):
        m = rm.build(self.root, session=59, at="2026-11-04T22:00:00Z")
        self.assertEqual(m["schema"], rm.SCHEMA)
        self.assertEqual(m["built"], {"session": 59, "at": "2026-11-04T22:00:00Z"})
        got = {f["path"]: f["category"] for f in m["files"]}
        self.assertEqual(got, {rel: cat for rel, (cat, _t) in PLANTED.items()})
        self.assertEqual([f["path"] for f in m["files"]], sorted(got))
        for f in m["files"]:
            data = (self.root / f["path"]).read_bytes()
            self.assertEqual(set(f), {"path", "category", "bytes", "sha256"})
            self.assertEqual((f["bytes"], f["sha256"]), (len(data), hashlib.sha256(data).hexdigest()))
        self.assertNotIn("held-out or unrelated text", json.dumps(m))
        self.assertEqual(m["counts"], {"runner": 4, "handoff": 5, "authoring": 1, "review": 4})

    def test_a_held_out_path_is_refused(self):
        self.assertTrue(rm.held_out("orchestrator/state/cc_v3/H31.json"))
        self.assertTrue(rm.held_out("research/benchmarks/cross_context_v3/merged/heldout.json"))
        self.assertFalse(rm.held_out("orchestrator/state/cc_v30.json"))
        bad = self.root / "orchestrator/state/cc_v3"
        with mock.patch.object(rm, "CATEGORIES", (("x", "x", ("orchestrator/state/cc_v3",)),)):
            with self.assertRaises(ValueError):
                rm.listed(self.root)
        self.assertTrue(bad.is_dir())

    def test_check_reports_changed_missing_and_new_files(self):
        m = rm.build(self.root, session=59)
        (self.root / "orchestrator/state/handoff.md").write_text("# changed\n", encoding="utf-8")
        (self.root / "orchestrator/state/runner.log").unlink()
        (self.root / "orchestrator/state/s60_rev_x.md").write_text("new\n", encoding="utf-8")
        r = rm.check(m, self.root)
        self.assertEqual(r["changed"], ["orchestrator/state/handoff.md"])
        self.assertEqual(r["missing"], ["orchestrator/state/runner.log"])
        self.assertEqual(r["new"], ["orchestrator/state/s60_rev_x.md"])
        self.assertEqual(r["same"], len(PLANTED) - 2)


class Committed(unittest.TestCase):
    """The committed manifest: its form, its categories, no held-out path, and (in a checkout) only
    git-ignored files."""

    @classmethod
    def setUpClass(cls):
        cls.m = json.loads(rm.OUT.read_text(encoding="utf-8"))

    def test_form(self):
        m = self.m
        self.assertEqual(m["schema"], rm.SCHEMA)
        self.assertEqual(set(m["categories"]), {c for c, _w, _p in rm.CATEGORIES})
        self.assertTrue(m["files"])
        self.assertEqual([f["path"] for f in m["files"]], sorted({f["path"] for f in m["files"]}))
        for f in m["files"]:
            self.assertEqual(set(f), {"path", "category", "bytes", "sha256"})
            self.assertIn(f["category"], m["categories"])
            self.assertFalse(rm.held_out(f["path"]), f["path"])
            self.assertTrue(f["path"].startswith(rm.STATE + "/"), f["path"])
            self.assertRegex(f["sha256"], r"^[0-9a-f]{64}\Z")
        self.assertEqual(m["counts"], {c: sum(1 for f in m["files"] if f["category"] == c) for c in m["categories"]})
        self.assertLess(rm.OUT.stat().st_size, 1_000_000)        # the file_size gate

    @unittest.skipUnless((rm.ROOT / ".git").exists(), "needs git: an export has no .git")
    def test_every_listed_file_is_git_ignored(self):
        paths = "\n".join(f["path"] for f in self.m["files"]) + "\n"
        # without --no-index, a tracked file is never reported as ignored, so it would fail here
        cp = subprocess.run(["git", "-C", str(rm.ROOT), "check-ignore", "--stdin"], input=paths,
                            capture_output=True, text=True, timeout=60)
        self.assertEqual(sorted(cp.stdout.split()), sorted(f["path"] for f in self.m["files"]), cp.stderr)

    def test_cli_check_runs(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = rm.main(["check"])
        self.assertIn(code, (0, 1))
        self.assertIn("listed", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
