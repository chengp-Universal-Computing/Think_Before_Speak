"""cross_context_v2's task spec: v1's spec narrowed to v1's realised sizes, through v1's own validator."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from research.benchmarks import cross_context as v1
from research.benchmarks import cross_context_v2 as v2

DATA = Path(__file__).resolve().parent.parent / "research" / "benchmarks" / "cross_context_v1"


class SpecTest(unittest.TestCase):
    def test_only_the_two_sizes_change(self):
        changed = {k for k in v1.SPEC if v1.SPEC[k] != v2.V2_SPEC[k]}
        self.assertEqual(changed, {"context_words", "defined"})
        self.assertEqual(v2.V2_SPEC["context_words"], (1800, 2100))
        self.assertEqual(v2.V2_SPEC["defined"], (5, 5))
        self.assertEqual(set(v1.SPEC), set(v2.V2_SPEC))

    def test_every_v1_task_meets_the_v2_spec(self):
        for name in ("dev.json", "heldout.json"):
            for t in v1.load_tasks(DATA / name):
                with self.subTest(t["id"]):
                    self.assertEqual(v2.validate_task(t), [])

    def test_a_longer_context_passes_v1_and_fails_v2(self):
        t = copy.deepcopy(v1.load_tasks(DATA / "dev.json")[0])
        words = v1.task_stats(t)["context_words"]
        t["context"][0]["text"] += " filler" * (2150 - words)
        self.assertEqual(v1.validate_task(t), [])
        self.assertTrue(any("context words, want 1800 to 2100" in i for i in v2.validate_task(t)))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.json"
            p.write_text(json.dumps({"schema": "tbs.cross-context-tasks/0.1",
                                     "tasks": v1.load_tasks(DATA / "dev.json")}), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = v2.main(["--tasks", str(p), "--check"])
            out = json.loads(buf.getvalue())
            self.assertEqual((code, out["ok"], out["spec"]["defined"]), (0, True, [5, 5]))


if __name__ == "__main__":
    unittest.main()
