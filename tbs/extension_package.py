"""Deterministic zip of the Chrome extension prototype: experimental, unpublished (Cycle 05).

    python3 -m tbs.extension_package OUT      # OUT: a directory, or a path ending in .zip

It writes ``tbs-extension-<version>-experimental-unpublished.zip`` (or OUT itself), and prints
each file it holds and the zip's sha256. Nothing is uploaded or published: publishing is an
owner decision (ADR-0004).

The zip holds exactly the files Chrome needs at runtime: ``manifest.json``, the files the
manifest names, the files the popup HTML references, and the ES-module imports of every script,
followed transitively (``runtime_files``). The owner checklist (``INSTALL.md``) and the local
fixture (``test_page.html``) stay out. Entries are stored uncompressed, in sorted order, with a
fixed timestamp and fixed permissions, so two builds of the same files are byte-identical on any
machine (no zlib version in the loop).

This lives in ``tbs/`` and not in ``extension/`` on purpose: importing a module from
``extension/`` would write ``extension/__pycache__``, and Chrome refuses to load an unpacked
folder holding a name that starts with "_".
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

EXT = Path(__file__).resolve().parent.parent / "extension"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)          # the earliest time a zip entry can hold
FILE_MODE = 0o100644                         # a regular file, rw-r--r--
#: Manifest keys that name files and that this packager does not follow yet. The prototype uses
#: none of them; meeting one is an error, so a later manifest cannot lose files silently.
UNFOLLOWED_KEYS = ("background", "content_scripts", "options_page", "options_ui", "side_panel",
                   "devtools_page", "chrome_url_overrides", "web_accessible_resources", "sandbox",
                   "declarative_net_request", "default_locale")
_HTML_REF = re.compile(r'(?:src|href)\s*=\s*"([^"]*)"')
#: Static module specifiers, one statement per line: ``import ... from "x"``, ``export ... from "x"``
#: and ``import "x"``. Dynamic ``import()`` is banned in the extension (tests/test_extension.py).
_JS_IMPORT = re.compile(r'^\s*(?:(?:import|export)\b[^"\'\n;]*?\bfrom\s*|import\s*)["\']([^"\']+)["\']', re.M)


def _local(ref: str, base: PurePosixPath, root: Path) -> str:
    """The folder-relative path of ``ref``, met in file ``base``; an error unless it is a local file."""
    if not ref or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", ref) or ref.startswith(("/", "#", "?")):
        raise ValueError(f"{base}: reference {ref!r} is not a relative local path")
    parts: list[str] = []
    for part in (base.parent / ref.split("#")[0].split("?")[0]).parts:
        if part == "..":
            if not parts:
                raise ValueError(f"{base}: reference {ref!r} leaves the extension folder")
            parts.pop()
        elif part not in (".", ""):
            parts.append(part)
    rel = "/".join(parts)
    if not (root / rel).is_file():
        raise ValueError(f"{base}: reference {ref!r} names no file ({rel})")
    return rel


def _manifest_refs(m: dict) -> list[str]:
    for key in UNFOLLOWED_KEYS:
        if key in m:
            raise ValueError(f"manifest key {key!r} names files this packager does not follow yet")
    refs = []
    action = m.get("action", {})
    if "default_popup" in action:
        refs.append(action["default_popup"])
    for icons in (m.get("icons"), action.get("default_icon")):
        if isinstance(icons, str):
            refs.append(icons)
        elif isinstance(icons, dict):
            refs.extend(icons[k] for k in sorted(icons))
    return refs


def runtime_files(ext: Path = EXT) -> list[str]:
    """Every file the extension needs at runtime, folder-relative, sorted."""
    ext = Path(ext)
    manifest = json.loads((ext / "manifest.json").read_text(encoding="utf-8"))
    seen = {"manifest.json"}
    todo = [_local(r, PurePosixPath("manifest.json"), ext) for r in _manifest_refs(manifest)]
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        base = PurePosixPath(rel)
        if rel.endswith(".html"):
            refs = _HTML_REF.findall((ext / rel).read_text(encoding="utf-8"))
        elif rel.endswith(".js"):
            refs = _JS_IMPORT.findall((ext / rel).read_text(encoding="utf-8"))
        else:
            refs = []
        todo.extend(_local(r, base, ext) for r in refs)
    return sorted(seen)


def package_name(ext: Path = EXT) -> str:
    version = json.loads((Path(ext) / "manifest.json").read_text(encoding="utf-8"))["version"]
    return f"tbs-extension-{version}-experimental-unpublished.zip"


def build(out: Path, ext: Path = EXT) -> str:
    """Write the zip to ``out`` (a .zip path) and return its sha256."""
    ext, out = Path(ext), Path(out)
    files = runtime_files(ext)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=".tbs-package-", suffix=".zip")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as z:
            for rel in files:
                info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
                info.compress_type = zipfile.ZIP_STORED
                info.create_system = 3               # Unix, whatever the host
                info.external_attr = FILE_MODE << 16
                z.writestr(info, (ext / rel).read_bytes())
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return hashlib.sha256(out.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="zip the extension prototype (experimental, unpublished)")
    ap.add_argument("out", help="a directory to write the zip into, or a path ending in .zip")
    ap.add_argument("--ext", default=str(EXT), help="the extension folder (default: extension/)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if out.suffix != ".zip":
        out = out / package_name(Path(args.ext))
    digest = build(out, Path(args.ext))
    for rel in runtime_files(Path(args.ext)):
        print(f"  {rel}")
    print(f"sha256 {digest}  {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
