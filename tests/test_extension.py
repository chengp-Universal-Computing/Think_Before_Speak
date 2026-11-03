"""Structural checks of the Chrome MV3 extension prototype (ADR-0004 section 4).

Sessions cannot run JavaScript, so these check what can be checked statically: the manifest and
its permissions, that the bundle has no network or remote-code APIs, that every referenced file
exists, and that the generated data equals the Python export. Behaviour is the owner checklist in
``extension/INSTALL.md``.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from tbs import extension_export
from tbs.model_elicitor import KINDS

EXT = Path(__file__).resolve().parent.parent / "extension"
ALLOWED_PERMISSIONS = {"activeTab", "scripting", "storage"}
FORBIDDEN_KEYS = ("host_permissions", "optional_host_permissions", "content_scripts",
                  "externally_connectable", "web_accessible_resources", "optional_permissions")
FORBIDDEN_CODE = {
    "fetch": re.compile(r"\bfetch\s*\("),
    "XMLHttpRequest": re.compile(r"XMLHttpRequest"),
    "WebSocket": re.compile(r"WebSocket"),
    "EventSource": re.compile(r"EventSource"),
    "sendBeacon": re.compile(r"sendBeacon"),
    "eval": re.compile(r"\beval\s*\("),
    "Function constructor": re.compile(r"\bnew\s+Function\s*\("),
    "importScripts": re.compile(r"importScripts"),
    "dynamic import": re.compile(r"\bimport\s*\("),
    "remote URL": re.compile(r"(?i)\b(?:https?|wss?):"),
    "string timer": re.compile(r"set(?:Timeout|Interval)\s*\(\s*['\"`]"),
}


def manifest() -> dict:
    return json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))


class Manifest(unittest.TestCase):
    def test_mv3_and_least_privilege(self):
        m = manifest()
        self.assertEqual(m["manifest_version"], 3)
        self.assertLessEqual(set(m.get("permissions", [])), ALLOWED_PERMISSIONS)
        self.assertIn("activeTab", m["permissions"])
        for key in FORBIDDEN_KEYS:
            self.assertNotIn(key, m, key)
        self.assertNotIn("content_security_policy", m)        # the MV3 default, which forbids remote code
        self.assertNotIn("background", m)
        self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")

    def test_referenced_files_exist(self):
        m = manifest()
        self.assertTrue((EXT / m["action"]["default_popup"]).is_file())
        html = (EXT / m["action"]["default_popup"]).read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|href)="([^"]+)"', html)
        self.assertTrue(refs)
        for ref in refs:
            self.assertNotRegex(ref, r"^[a-z]+:", ref)            # local files only
            self.assertTrue((EXT / ref).is_file(), ref)
        self.assertIn('<script type="module" src="popup.js"></script>', html)
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)[^>]*>", "inline scripts are blocked in MV3")
        for path in EXT.rglob("*.js"):
            for spec in re.findall(r'from\s+"([^"]+)"', path.read_text(encoding="utf-8")):
                self.assertTrue(spec.startswith("./"), spec)
                self.assertTrue((path.parent / spec).resolve().is_file(), spec)


class Bundle(unittest.TestCase):
    def test_no_network_or_remote_code(self):
        files = [p for p in EXT.rglob("*") if p.suffix in (".js", ".html", ".json", ".css")
                 and p.name != "test_page.html"]
        self.assertTrue(files)
        for path in files:
            text = path.read_text(encoding="utf-8")
            for name, rx in FORBIDDEN_CODE.items():
                self.assertIsNone(rx.search(text), f"{path.relative_to(EXT)}: {name}")

    def test_scanner_catches_each_pattern(self):
        samples = {"fetch": "fetch(url)", "XMLHttpRequest": "new XMLHttpRequest()",
                   "WebSocket": "new WebSocket(u)", "EventSource": "new EventSource(u)",
                   "sendBeacon": "navigator.sendBeacon(u)", "eval": "eval(code)",
                   "Function constructor": "new Function('x')", "importScripts": "importScripts('a')",
                   "dynamic import": "import('./x.js')", "remote URL": "'https://example.com/x.js'",
                   "string timer": "setTimeout('x()', 1)"}
        self.assertEqual(set(samples), set(FORBIDDEN_CODE))
        for name, sample in samples.items():
            self.assertIsNotNone(FORBIDDEN_CODE[name].search(sample), name)
        self.assertIsNone(FORBIDDEN_CODE["eval"].search("retrieval(x) and evaluate(y)"))
        self.assertIsNone(FORBIDDEN_CODE["fetch"].search("prefetched"))


class GeneratedData(unittest.TestCase):
    def test_equals_the_python_export(self):
        committed = (EXT / "generated" / "tbs_data.js").read_text(encoding="utf-8")
        self.assertEqual(committed, extension_export.render())
        self.assertTrue(committed.isascii())     # U+2028 and the other spaces stay escaped

    def test_clarify_instruction_covers_every_guideline_kind(self):
        d = extension_export.data()
        self.assertEqual(d["clarify"]["kinds"], list(KINDS))
        bullets = [ln for ln in d["clarify"]["instruction"].splitlines() if ln.startswith("- ")]
        self.assertEqual(len(bullets), len(KINDS))
        self.assertIn("untested", d["clarify"]["note"])
        self.assertIn("do not answer yet", d["clarify"]["instruction"])

    def test_offline_checker_is_wired_to_the_exported_rules(self):
        from tbs.candidates import elicitation_det_v2p as det_v2p
        js = (EXT / "popup.js").read_text(encoding="utf-8")
        html = (EXT / "popup.html").read_text(encoding="utf-8")
        self.assertIn('import { makeChecker } from "./det_v2p.js";', js)
        self.assertIn("makeChecker(TBS_DATA.elicit)", js)
        self.assertIn("TBS_DATA.elicit_note", js)
        self.assertNotRegex(html, r'id="elicit"[^>]*disabled')
        d = extension_export.data()
        self.assertEqual(d["elicit"], det_v2p.RULES)
        self.assertIn("weak offline baseline", d["elicit_note"])

    def test_answers_go_back_through_the_same_insert_function(self):
        js = (EXT / "popup.js").read_text(encoding="utf-8")
        html = (EXT / "popup.html").read_text(encoding="utf-8")
        self.assertIn('<button id="insert-answers" type="button" hidden>', html)
        self.assertIn('["Clarifications:", ...lines]', js)
        # Both writes to the page use appendToFocusedBox, and the read matches the boxes it writes.
        self.assertEqual(js.count("func: appendToFocusedBox"), 2)
        self.assertEqual(js.count("func: readFocusedBox"), 1)
        reader = js[js.index("function readFocusedBox"):js.index("function clearQuestions")]
        self.assertIn("HTMLTextAreaElement", reader)
        self.assertIn("isContentEditable", reader)
        self.assertNotIn("HTMLInputElement", reader)
        # Every element the popup looks up exists in the page.
        for el_id in re.findall(r'getElementById\("([^"]+)"\)', js):
            self.assertIn(f'id="{el_id}"', html, el_id)

    def test_popup_uses_the_data_and_says_what_is_untested(self):
        js = (EXT / "popup.js").read_text(encoding="utf-8")
        self.assertIn("TBS_DATA.clarify.instruction", js)
        self.assertIn("TBS_DATA.clarify.note", js)
        self.assertIn("chrome.scripting.executeScript", js)


if __name__ == "__main__":
    unittest.main()
