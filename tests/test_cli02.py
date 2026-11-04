"""The TBS 0.2 commands of ``python -m tbs`` (``compile``, ``resolve``, ``pack``; ``verify`` and
``render`` on 0.2 packets and packages). 0.1 files keep their exact 0.1 behaviour."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tbs import packet02
from tbs.cli import main
from tbs.concept import Concept
from tbs.workspace import Workspace


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Cli02(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = Path(self.dir.name)
        self.ws = str(self.d / "ws.json")
        w = Workspace(name="t")
        rule = Concept.new("Retention rule", definition="Keep deleted rows 30 days.", kind="constraint")
        rule.relate("depends_on", "legal-hold")
        w.upsert(rule)
        w.upsert(Concept.new("Legal hold", definition="A hold stops deletion."))
        w.upsert(Concept.new("Shared rule", id="uses-std", definition="See [[std:rule]]."))
        w.save(self.ws)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name: str, text: str) -> str:
        p = self.d / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_pack_then_compile_verify_render(self):
        code, text, _ = run("--ws", self.ws, "pack", "std", "1.0.0", "--export", "retention-rule")
        self.assertEqual(code, 0)
        pkg = self.write("std.json", text)
        code, out, _ = run("--ws", self.ws, "verify", pkg)
        self.assertEqual((code, out.split()[0]), (0, "ok"))
        self.assertIn("package=std 1.0.0", out)

        code, text, _ = run("--ws", self.ws, "compile", "Apply the retention rule and the burst allowance "
                            "from the vendor contract.", "--json")
        self.assertEqual(code, 2)                              # an unresolved mention
        doc = packet02.load(text)
        self.assertEqual(doc["primary"], ["retention-rule"])
        self.assertEqual([c["id"] for c in doc["concepts"]], ["retention-rule", "legal-hold"])
        self.assertEqual(doc["mentions"][0]["kind"], "unresolved")
        path = self.write("p.json", text)
        code, out, _ = run("verify", path)
        self.assertEqual(out, f"ok {doc['hash']} status=needs_clarification\n")
        code, md, _ = run("render", path)
        self.assertEqual((code, md), (2, packet02.render_markdown(doc)))
        bad = self.write("bad.json", text.replace("Keep deleted rows 30 days.", "Keep deleted rows 3 days."))
        code, _, err = run("verify", bad)
        self.assertEqual(code, 1)
        self.assertIn("invalid:", err)

        code, text, _ = run("--ws", self.ws, "compile", "ship it", "--primary", "retention-rule", "--json")
        self.assertEqual((code, packet02.load(text)["status"]), (0, "ready"))

    def test_imports_self_contained_and_pinned(self):
        lib = Workspace(name="lib")
        lib.upsert(Concept.new("Rule", definition="The shared rule."))
        lib_ws = str(self.d / "lib.json")
        lib.save(lib_ws)
        code, text, _ = run("--ws", lib_ws, "pack", "std", "1.0.0", "--export", "rule")
        pkg = self.write("std.json", text)
        code, text, _ = run("--ws", self.ws, "compile", "go", "--primary", "uses-std", "--json", "--package", pkg)
        self.assertEqual(code, 0)
        doc = packet02.load(text)
        self.assertEqual([e["class"] for e in doc["resolution"]], ["resolved"])
        self.assertIn("concepts", doc["imports"][0])
        code, text, _ = run("--ws", self.ws, "compile", "go", "--primary", "uses-std", "--json", "--package", pkg,
                            "--pinned")
        path = self.write("pinned.json", text)
        self.assertEqual(run("verify", path)[0], 1)            # needs the package
        self.assertEqual(run("verify", path, "--package", pkg)[0], 0)

    def test_resolve(self):
        code, out, _ = run("--ws", self.ws, "resolve")
        self.assertEqual(code, 2)                              # std is not imported without --package
        self.assertIn("uses-std text `std:rule`", out)
        lib = Workspace(name="lib")
        lib.upsert(Concept.new("Rule", definition="The shared rule."))
        lib_ws = str(self.d / "lib.json")
        lib.save(lib_ws)
        pkg = self.write("std.json", run("--ws", lib_ws, "pack", "std", "1.0.0", "--export", "rule")[1])
        code, out, _ = run("--ws", self.ws, "resolve", "--json", "--package", pkg)
        self.assertEqual(code, 0)
        self.assertEqual({e["class"] for e in json.loads(out)["entries"]}, {"resolved"})

    def test_compile_reads_the_message_references(self):
        """Spec 9, packet choice 8 (draft 5): an accepted link is carried, an undefined one blocks."""
        code, text, _ = run("--ws", self.ws, "compile", "Apply [[retention-rule]] today.", "--json")
        self.assertEqual(code, 0)
        doc = packet02.load(text)
        self.assertEqual(doc["primary"], ["retention-rule"])
        self.assertEqual([c["id"] for c in doc["concepts"]], ["retention-rule", "legal-hold"])
        code, out, _ = run("--ws", self.ws, "compile", "Apply [[ghost]] today.")
        self.assertEqual(code, 2)
        self.assertIn("## Clarify before acting\n- [message] `ghost` is not defined in this packet\n", out)

    def test_01_files_unchanged(self):
        code, text, _ = run("--ws", self.ws, "compose", "go", "retention-rule", "--json")
        path = self.write("old.json", text)
        code, out, _ = run("verify", path)
        self.assertEqual(code, 0)
        self.assertRegex(out, r"^ok sha256:[0-9a-f]{16} status=ready\n$")


if __name__ == "__main__":
    unittest.main()
