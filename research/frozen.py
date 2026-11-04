"""The frozen-file registry (ADR-0005 §3): every frozen evaluator, data file and analysis module.

``research/frozen.json`` (schema ``tbs.frozen/0.1``) lists each file with its sha256 and the
records that state that hash. ``tests/test_frozen_registry.py`` runs this check, and the
``unit_tests`` gate runs the whole suite, so an in-place edit of a listed file fails a gate.

    python3 -m research.frozen check [--registry research/frozen.json]

Exit 0 when every entry holds; 1 with one line per problem. An entry is checked for:
- a relative path inside the repository that exists, with the listed sha256;
- a known ``kind`` and a ``frozen_by`` text;
- each ``stated`` record exists and contains the first ``digits`` (8 to 64) hex digits of the
  hash (``line_at_build`` is where it was found when the entry was written; it is not checked,
  because records grow);
- an entry with no ``stated`` record carries a ``note`` saying why.

Limit: an edit of a listed file together with this list still passes. Until the owner pins the
registry in the trusted manifest, the Reviewer checks for that (ADR-0005 §3).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA = "tbs.frozen/0.1"
KINDS = ("evaluator", "module", "data", "brief", "runs", "analysis", "test", "batch")
ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "research" / "frozen.json"
_HEX64 = re.compile(r"[0-9a-f]{64}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path: Path = REGISTRY) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _inside(root: Path, rel: Any) -> Path | None:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel or "\x00" in rel:
        return None
    try:
        p = (root / rel).resolve()
        p.relative_to(root.resolve())
    except (ValueError, OSError):
        return None
    return p


def problems(registry: dict[str, Any], root: Path = ROOT) -> list[str]:
    """Every way ``registry`` fails to hold on the tree at ``root``; empty when it holds."""
    out: list[str] = []
    if not isinstance(registry, dict) or registry.get("schema") != SCHEMA:
        got = registry.get("schema") if isinstance(registry, dict) else type(registry).__name__
        return [f"schema is {got!r}, not {SCHEMA!r}"]
    entries = registry.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["entries: missing or empty"]
    seen: set[Path] = set()
    for i, e in enumerate(entries):
        rel = e.get("path") if isinstance(e, dict) else None
        tag = f"entry {i} ({rel!r})"
        if not isinstance(e, dict):
            out.append(f"{tag}: not an object")
            continue
        p = _inside(root, rel)
        if p is None:
            out.append(f"{tag}: path must be relative and inside the repository")
            continue
        if p in seen:
            out.append(f"{tag}: duplicate path")
        seen.add(p)
        digest = e.get("sha256")
        if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
            out.append(f"{tag}: sha256 must be 64 lowercase hex digits")
            digest = None
        if e.get("kind") not in KINDS:
            out.append(f"{tag}: kind {e.get('kind')!r} is not one of {', '.join(KINDS)}")
        if not isinstance(e.get("frozen_by"), str) or not e["frozen_by"].strip():
            out.append(f"{tag}: frozen_by is missing")
        if not p.is_file():
            out.append(f"{tag}: file is missing")
        elif digest and sha256_file(p) != digest:
            out.append(f"{tag}: sha256 mismatch: listed {digest[:12]}..., file {sha256_file(p)[:12]}...")
        stated = e.get("stated")
        if not isinstance(stated, list):
            out.append(f"{tag}: stated must be a list")
            continue
        if not stated and not (isinstance(e.get("note"), str) and e["note"].strip()):
            out.append(f"{tag}: no record states the hash and there is no note saying why")
        for s in stated:
            rp = _inside(root, s.get("record")) if isinstance(s, dict) else None
            k = s.get("digits") if isinstance(s, dict) else None
            if rp is None or not rp.is_file():
                out.append(f"{tag}: stated record {s!r} is missing")
                continue
            if not isinstance(k, int) or isinstance(k, bool) or not 8 <= k <= 64:
                out.append(f"{tag}: digits must be an integer from 8 to 64")
                continue
            if digest and digest[:k] not in rp.read_bytes().decode("utf-8", errors="replace"):
                out.append(f"{tag}: {s['record']} does not state {digest[:k]}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("command", choices=["check"])
    ap.add_argument("--registry", type=Path, default=REGISTRY)
    a = ap.parse_args(argv)
    try:
        reg = load(a.registry)
    except (OSError, ValueError) as exc:  # missing, non-UTF-8 or non-JSON
        print(f"cannot read {a.registry} ({type(exc).__name__})")
        print("FAIL: 0 entries, 1 problems")
        return 1
    found = problems(reg, ROOT)
    for line in found:
        print(line)
    n = len(reg["entries"]) if isinstance(reg, dict) and isinstance(reg.get("entries"), list) else 0
    print(f"{'FAIL' if found else 'ok'}: {n} entries, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
