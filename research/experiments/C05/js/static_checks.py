"""Static checks of the Chrome extension (Cycle 05, JS/browser validation). Inspection only.

    python3 research/experiments/C05/js/static_checks.py [--node PATH_TO_NODE]

Prints a plain-text report and exits 1 if a check fails. It reads the working tree and writes
only to a temporary directory. None of this runs the extension in a browser: that is
chrome_smoke.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXT = ROOT / "extension"
sys.path.insert(0, str(ROOT))

from tbs import extension_export  # noqa: E402
from tbs.extension_package import runtime_files  # noqa: E402

PATTERNS = {
    "http(s)/ws(s) URL": r"(?i)\b(?:https?|wss?)://",
    "eval(": r"\beval\s*\(",
    "new Function(": r"\bnew\s+Function\s*\(",
    "fetch(": r"\bfetch\s*\(",
    "XMLHttpRequest": r"XMLHttpRequest",
    "WebSocket": r"WebSocket",
    "EventSource": r"EventSource",
    "sendBeacon": r"sendBeacon",
    "importScripts": r"importScripts",
    "dynamic import(": r"\bimport\s*\(",
    "string timer": r"set(?:Timeout|Interval)\s*\(\s*['\"`]",
    "chrome.runtime messaging": r"chrome\.runtime\.(?:sendMessage|connect)",
    "<script> inline": r"<script(?![^>]*\bsrc=)[^>]*>",
}
MV3_ALLOWED_TOP = {"manifest_version", "name", "version", "description", "minimum_chrome_version",
                   "action", "commands", "permissions", "icons"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", help="node binary for the ES-module syntax check")
    args = ap.parse_args(argv)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("PASS " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    js_files = sorted([*EXT.rglob("*.js"), *(ROOT / "tests" / "js").glob("*.js")])
    print("== 1. JavaScript syntax (each file parsed as an ES module by node --check on a .mjs copy)")
    if args.node:
        print("node:", subprocess.run([args.node, "--version"], capture_output=True, text=True).stdout.strip())
        with tempfile.TemporaryDirectory() as tmp:
            for f in js_files:
                m = Path(tmp) / (f.relative_to(ROOT).as_posix().replace("/", "_")[:-3] + ".mjs")
                shutil.copyfile(f, m)
                r = subprocess.run([args.node, "--check", str(m)], capture_output=True, text=True)
                check(r.returncode == 0, f"syntax {f.relative_to(ROOT)} (exit {r.returncode}) {r.stderr.strip()[:300]}")
            bad = Path(tmp) / "negative_control.mjs"
            bad.write_text("const = 1;\n")
            r = subprocess.run([args.node, "--check", str(bad)], capture_output=True, text=True)
            check(r.returncode != 0, f"negative control: a deliberate syntax error is rejected (exit {r.returncode})")
    else:
        print("SKIP no --node given")

    print("== 2. manifest.json")
    m = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))
    print("keys:", sorted(m))
    check(m.get("manifest_version") == 3, "manifest_version is 3")
    check(set(m) <= MV3_ALLOWED_TOP, f"only expected top-level keys (extra: {sorted(set(m) - MV3_ALLOWED_TOP)})")
    check(bool(re.fullmatch(r"\d+(\.\d+){0,3}", m.get("version", ""))), f"version {m.get('version')!r} is 1-4 dot-separated integers")
    check(isinstance(m.get("name"), str) and 0 < len(m["name"]) <= 75, f"name {m.get('name')!r} (<= 75 chars)")
    check(len(m.get("description", "")) <= 132, f"description length {len(m.get('description', ''))} (<= 132 chars, Web Store limit)")
    check(bool(re.fullmatch(r"\d+(\.\d+)*", m.get("minimum_chrome_version", ""))),
          f"minimum_chrome_version {m.get('minimum_chrome_version')!r}")
    check(m.get("permissions") == ["activeTab", "scripting"], f"permissions {m.get('permissions')}")
    for key in ("host_permissions", "optional_host_permissions", "optional_permissions", "content_scripts",
                "background", "web_accessible_resources", "externally_connectable", "content_security_policy",
                "update_url", "key"):
        check(key not in m, f"no {key}")
    cmds = m.get("commands", {})
    print("commands:", json.dumps(cmds))
    for name, c in cmds.items():
        for plat, key in c.get("suggested_key", {}).items():
            ok = re.fullmatch(r"(Ctrl|Command|Alt|MacCtrl)\+(Shift\+)?[A-Z0-9]", key) is not None
            check(ok and plat in {"default", "mac", "windows", "linux", "chromeos"}, f"command {name} {plat}={key}")
    print("icons:", m.get("icons"), "action.default_icon:", m.get("action", {}).get("default_icon"),
          "(none declared: Chrome draws a default letter icon; cosmetic, not an error)")

    print("== 3. files the extension needs at runtime (manifest -> popup.html -> imports)")
    files = runtime_files(EXT)
    for rel in files:
        p = EXT / rel
        check(p.is_file(), f"present {rel} sha256={sha(p) if p.is_file() else '-'}")
    print("not shipped:", sorted(p.relative_to(EXT).as_posix() for p in EXT.rglob("*")
                                 if p.is_file() and p.relative_to(EXT).as_posix() not in files))

    print("== 4. no remote code or network APIs (every file in extension/ except INSTALL.md and test_page.html)")
    scanned = sorted(p for p in EXT.rglob("*") if p.is_file() and p.suffix in (".js", ".html", ".json", ".css")
                     and p.name != "test_page.html")
    for p in scanned:
        text = p.read_text(encoding="utf-8")
        hits = {name: len(re.findall(rx, text)) for name, rx in PATTERNS.items()}
        hits = {k: v for k, v in hits.items() if v}
        check(not hits, f"scan {p.relative_to(EXT)}: {hits or 'no matches'}")
    tp = (EXT / "test_page.html").read_text(encoding="utf-8")
    print("test_page.html (fixture, not shipped):",
          {k: len(re.findall(rx, tp)) for k, rx in PATTERNS.items() if re.search(rx, tp)} or "no matches")

    print("== 5. generated/tbs_data.js equals a fresh export")
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "tbs_data.js"
        fresh.write_text(extension_export.render(), encoding="utf-8")
        committed = EXT / "generated" / "tbs_data.js"
        print("fresh export sha256:", sha(fresh))
        print("committed    sha256:", sha(committed))
        check(sha(fresh) == sha(committed), "committed data equals the fresh export")
    r = subprocess.run([sys.executable, "-m", "tbs.extension_export", "--check"], cwd=ROOT,
                       capture_output=True, text=True)
    check(r.returncode == 0, f"python3 -m tbs.extension_export --check -> exit {r.returncode}: {r.stdout.strip()}")

    print(f"== {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
