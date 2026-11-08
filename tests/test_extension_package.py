"""The extension packager (tbs/extension_package.py): deterministic, complete, nothing extra."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path, PurePosixPath

from tbs import extension_package as pkg

EXT = Path(__file__).resolve().parent.parent / "extension"
EXPECTED = ["det_v2p.js", "generated/tbs_data.js", "manifest.json", "popup.css", "popup.html", "popup.js"]


def _zip_refs(z: zipfile.ZipFile) -> set[str]:
    """Every file the zipped manifest, HTML and JS refer to, read from the zip alone."""
    m = json.loads(z.read("manifest.json"))
    refs = {m["action"]["default_popup"]}
    for name in z.namelist():
        text = z.read(name).decode("utf-8")
        base = PurePosixPath(name).parent
        if name.endswith(".html"):
            found = re.findall(r'(?:src|href)="([^"]+)"', text)
        elif name.endswith(".js"):
            found = re.findall(r'^\s*import\b[^"\n]*"([^"]+)"', text, re.M)
        else:
            found = []
        refs |= {(base / f).as_posix().removeprefix("./") for f in found}
    return {PurePosixPath(r).as_posix() for r in refs}


class Package(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_runtime_files_are_exactly_what_the_popup_needs(self):
        self.assertEqual(pkg.runtime_files(), EXPECTED)

    def test_name_says_experimental_and_unpublished(self):
        version = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))["version"]
        self.assertEqual(pkg.package_name(), f"tbs-extension-{version}-experimental-unpublished.zip")

    def test_two_builds_are_byte_identical_and_ignore_file_times(self):
        a = pkg.build(self.tmp / "a.zip")
        copy = self.tmp / "ext"
        shutil.copytree(EXT, copy)
        for p in copy.rglob("*"):
            os.utime(p, (1_900_000_000, 1_900_000_000))
        b = pkg.build(self.tmp / "b.zip", copy)
        self.assertEqual((self.tmp / "a.zip").read_bytes(), (self.tmp / "b.zip").read_bytes())
        self.assertEqual(a, b)
        self.assertEqual(a, hashlib.sha256((self.tmp / "a.zip").read_bytes()).hexdigest())

    def test_contents_entries_and_manifest(self):
        pkg.build(self.tmp / "p.zip")
        with zipfile.ZipFile(self.tmp / "p.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), EXPECTED)
            for info in z.infolist():
                self.assertEqual(info.date_time, pkg.FIXED_TIME)
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.external_attr >> 16, 0o100644)
                self.assertEqual(z.read(info.filename), (EXT / info.filename).read_bytes(), info.filename)
            for left_out in ("INSTALL.md", "test_page.html"):
                self.assertNotIn(left_out, z.namelist())
            self.assertFalse([n for n in z.namelist() if n.startswith(("/", "_")) or ".." in n])
            m = json.loads(z.read("manifest.json"))
            self.assertEqual(m["manifest_version"], 3)
            self.assertEqual(m["permissions"], ["activeTab", "scripting"])
            refs = _zip_refs(z)
            self.assertEqual(refs - set(z.namelist()), set())
            self.assertEqual(set(z.namelist()) - refs, {"manifest.json"})   # nothing unreferenced

    def test_cli_writes_the_named_zip_and_prints_its_sha256(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(pkg.main([str(self.tmp)]), 0)
        z = self.tmp / pkg.package_name()
        digest = hashlib.sha256(z.read_bytes()).hexdigest()
        self.assertIn(f"sha256 {digest}  {z}", out.getvalue())
        self.assertEqual([p.name for p in self.tmp.iterdir()], [z.name])     # no temporary file left

    def _ext_with(self, popup_html: str, js: str = "") -> Path:
        d = self.tmp / "bad"
        d.mkdir()
        (d / "manifest.json").write_text(json.dumps({"manifest_version": 3, "name": "x", "version": "1.0.0",
                                                     "action": {"default_popup": "p.html"}}))
        (d / "p.html").write_text(popup_html)
        (d / "a.js").write_text(js)
        return d

    def test_bad_references_are_errors(self):
        cases = {
            "missing file": ('<script type="module" src="a.js"></script>', 'import { x } from "./nope.js";'),
            "remote script": ('<script src="https://example.com/x.js"></script>', ""),
            "leaves the folder": ('<script type="module" src="../a.js"></script>', ""),
            "absolute path": ('<link rel="stylesheet" href="/p.css">', ""),
        }
        for name, (html, js) in cases.items():
            with self.subTest(case=name):
                d = self._ext_with(html, js)
                with self.assertRaises(ValueError):
                    pkg.runtime_files(d)
                shutil.rmtree(d)

    def test_unfollowed_manifest_keys_are_errors(self):
        d = self._ext_with('<script type="module" src="a.js"></script>')
        m = json.loads((d / "manifest.json").read_text())
        m["background"] = {"service_worker": "sw.js"}
        (d / "manifest.json").write_text(json.dumps(m))
        with self.assertRaises(ValueError):
            pkg.runtime_files(d)

    def test_imports_are_followed_but_string_exports_are_not_imports(self):
        d = self._ext_with('<script type="module" src="a.js"></script>',
                           'import { b } from "./sub/b.js";\nexport const s = "not-a-file.js";\n')
        (d / "sub").mkdir()
        (d / "sub" / "b.js").write_text('export { c } from "../c.js";\nimport "./d.js";\n')
        (d / "sub" / "d.js").write_text("")
        (d / "c.js").write_text("export const c = 1;\n")
        (d / "unused.js").write_text("")
        self.assertEqual(pkg.runtime_files(d), ["a.js", "c.js", "manifest.json", "p.html", "sub/b.js", "sub/d.js"])


if __name__ == "__main__":
    unittest.main()
