import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from research.experiments import handoff_fresh as hf
from tbs import Composer, Concept, Workspace

T37, T38 = 1_800_000_000.0, 1_800_003_600.0


def packet_json() -> str:
    ws = Workspace()
    ws.add(Concept.new("Next task", kind="goal", definition="Implement lexical scope."))
    return Composer(ws).compose("Continue", ["next-task"]).to_json()


class HandoffFreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        (self.state / "sessions").mkdir()
        for n, t in ((37, T37), (38, T38)):
            (self.state / "sessions" / f"session_{n:04d}.json").write_text(json.dumps({"ended_at": t}))
        # a gates file must not be taken for a session record, whatever its contents
        (self.state / "sessions" / "session_0039_gates.json").write_text(json.dumps({"ended_at": T38 + 9e6}))
        self.write("handoff.json", packet_json(), T38 + 60)
        self.write("handoff.md", "# Handoff\n\nNext: lexical scope.\n", T38 + 60)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str, mtime: float) -> None:
        path = self.state / name
        path.write_text(text, encoding="utf-8")
        os.utime(path, (mtime, mtime))

    def run_main(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = hf.main(["--state", str(self.state)])
        return rc, out.getvalue()

    def test_both_rewritten_after_the_previous_session_pass(self):
        r = hf.check(self.state)
        self.assertEqual(r["previous_session"], 38)
        self.assertTrue(r["ok"], r)
        rc, text = self.run_main()
        self.assertEqual(rc, 0)
        self.assertIn("handoff.json: ok (fresh)", text)
        self.assertIn("handoff.md: ok (fresh)", text)

    def test_session_38_case_a_json_older_than_the_previous_session_fails(self):
        # handoff.json written during session 37 (before session 38 ended), handoff.md rewritten
        self.write("handoff.json", packet_json(), T37 + 10)
        r = hf.check(self.state)
        self.assertFalse(r["ok"])
        self.assertEqual(r["files"]["handoff.json"], {"ok": False, "why": "not rewritten since session 38 ended"})
        self.assertTrue(r["files"]["handoff.md"]["ok"])
        rc, text = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("handoff.json: FAIL", text)

    def test_the_newest_record_by_number_decides(self):
        # newer than session 37's end but older than session 38's: stale
        self.write("handoff.md", "x\n", (T37 + T38) / 2)
        self.assertFalse(hf.check(self.state)["files"]["handoff.md"]["ok"])

    def test_equal_time_counts_as_not_rewritten(self):
        self.write("handoff.md", "x\n", T38)
        self.assertFalse(hf.check(self.state)["files"]["handoff.md"]["ok"])

    def test_a_packet_the_runner_cannot_load_fails(self):
        self.write("handoff.json", '{"schema": "nope"}', T38 + 60)
        row = hf.check(self.state)["files"]["handoff.json"]
        self.assertFalse(row["ok"])
        self.assertTrue(row["why"].startswith("does not load"), row)
        self.write("handoff.json", "not json", T38 + 60)
        self.assertFalse(hf.check(self.state)["files"]["handoff.json"]["ok"])

    def test_prose_empty_or_over_the_runner_cut_fails(self):
        self.write("handoff.md", "", T38 + 60)
        self.assertEqual(hf.check(self.state)["files"]["handoff.md"]["why"], "is empty")
        self.write("handoff.md", "a" * (hf.PROSE_CUT + 1), T38 + 60)
        self.assertIn("12000", hf.check(self.state)["files"]["handoff.md"]["why"])
        self.write("handoff.md", "a" * hf.PROSE_CUT, T38 + 60)
        self.assertTrue(hf.check(self.state)["files"]["handoff.md"]["ok"])

    def test_missing_files_fail(self):
        (self.state / "handoff.json").unlink()
        r = hf.check(self.state)
        self.assertEqual(r["files"]["handoff.json"], {"ok": False, "why": "missing"})
        self.assertFalse(r["ok"])

    def test_no_session_record_checks_content_only(self):
        for p in (self.state / "sessions").iterdir():
            p.unlink()
        r = hf.check(self.state)
        self.assertIsNone(r["previous_session"])
        self.assertTrue(r["ok"], r)


if __name__ == "__main__":
    unittest.main()
