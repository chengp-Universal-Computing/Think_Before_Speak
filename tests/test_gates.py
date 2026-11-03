import json
import tempfile
import unittest
from pathlib import Path

from gates.gates import (MANIFEST, PROTECTED, build_manifest, gate_benchmark, gate_file_size,
                         gate_integrity, gate_secrets, manifest_hash)

REPO = Path(__file__).resolve().parent.parent


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel in PROTECTED:
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f"content of {rel}\n")
        (self.root / MANIFEST).write_text(json.dumps(build_manifest(self.root)))
        self.mh = manifest_hash(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_integrity_passes_when_pinned(self):
        self.assertTrue(gate_integrity(self.root, self.mh).passed)

    def test_integrity_fails_on_evaluator_edit(self):
        (self.root / PROTECTED[2]).write_text("weakened gate\n")
        r = gate_integrity(self.root, self.mh)
        self.assertFalse(r.passed)
        self.assertIn(PROTECTED[2], r.data["changed"])

    def test_integrity_fails_when_manifest_repinned_mid_run(self):
        (self.root / PROTECTED[2]).write_text("weakened gate\n")
        (self.root / MANIFEST).write_text(json.dumps(build_manifest(self.root)))
        self.assertFalse(gate_integrity(self.root, self.mh).passed)

    def test_integrity_fails_without_manifest(self):
        (self.root / MANIFEST).unlink()
        self.assertFalse(gate_integrity(self.root, None).passed)

    def test_secrets(self):
        (self.root / "ok.py").write_text("x = 1\n")
        (self.root / "leak.py").write_text("KEY = 'sk-ant-api03-" + "A" * 40 + "'\n")
        (self.root / ".env").write_text("X=1\n")
        r = gate_secrets(self.root, ["ok.py", "leak.py", ".env"])
        self.assertFalse(r.passed)
        names = {f for f, _ in r.data["hits"]}
        self.assertEqual(names, {"leak.py", ".env"})
        self.assertTrue(gate_secrets(self.root, ["ok.py"]).passed)

    def test_file_size(self):
        (self.root / "big.bin").write_bytes(b"0" * 2048)
        self.assertFalse(gate_file_size(self.root, ["big.bin"], limit=1024).passed)
        self.assertTrue(gate_file_size(self.root, ["big.bin"], limit=4096).passed)

    def test_benchmark_regression_detected(self):
        ok = gate_benchmark(REPO, None)
        self.assertTrue(ok.passed, ok.detail)
        self.assertGreater(ok.data["f1"], 0)
        self.assertTrue(gate_benchmark(REPO, {"f1": ok.data["f1"]}).passed)
        self.assertFalse(gate_benchmark(REPO, {"f1": min(1.0, ok.data["f1"] + 0.01) + 0.001}).passed)

    def test_repo_manifest_matches_protected_files(self):
        """The committed pin must match the committed evaluator files."""
        self.assertTrue(gate_integrity(REPO, None).passed, gate_integrity(REPO, None).detail)


if __name__ == "__main__":
    unittest.main()
