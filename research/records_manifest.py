"""The records manifest (ADR-0006 §10): the git-ignored files the research records rest on, listed
by path, size and sha256, with no content.

Written by runner session 59 (2026-11-04). Some evidence lives only in git-ignored files under
``orchestrator/state/``:
- the runner's run state, its log and its per-session records, which EXP-0031, EXP-0038 and
  EXP-0043 read;
- the live handoff pair, its workspace and its backups, and the copies session 51 kept (EXP-0031,
  EXP-0043);
- the EXP-0044 authors' replies, which are held-out text until the gold verdicts (Amendment 1,
  P7): hashed here, never printed;
- the working files of the Reviewers and fact-checkers, which the records cite.

This module lists them so that a later copy can be checked against what the run had. Live files
(the run state, the log, the handoff pair) change every session; the manifest is a snapshot, dated
by ``built``. The final session rebuilds it. The transcripts are listed by
``orchestrator/token_ledger/cost_state_audit.json``, not here.

Nothing on a held-out path is read: no pattern reaches ``orchestrator/state/cc_v3/`` or
``research/benchmarks/cross_context_v3/``, and ``build`` refuses a path that would.

    python3 -m research.records_manifest build --session N   # writes research/records_manifest.json
    python3 -m research.records_manifest check               # listed files missing or changed now
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research/records_manifest.json"
SCHEMA = "tbs.records_manifest/0.1"
STATE = "orchestrator/state"
HELD_OUT = ("orchestrator/state/cc_v3", "research/benchmarks/cross_context_v3")

# (category, what it holds, glob patterns relative to the repository root). A pattern that matches
# a folder takes every file under it.
CATEGORIES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("runner", "the runner's run state, log and per-session records",
     (f"{STATE}/run_state.json", f"{STATE}/runner.log", f"{STATE}/sessions/session_*.json")),
    ("handoff", "the live handoff pair, its workspace and backups, and the copies session 51 kept",
     (f"{STATE}/handoff.json", f"{STATE}/handoff.md", f"{STATE}/handoff_ws*.json", f"{STATE}/s51_handoffs/*")),
    ("authoring", "EXP-0044's authors' replies: held-out text until the gold verdicts (P7), hashed only",
     (f"{STATE}/s55/author_replies.md",)),
    ("review", "the working files of Reviewers, plan Reviewers and fact-checkers, which records cite",
     (f"{STATE}/s[0-9]*_rev*", f"{STATE}/s[0-9]*_planrev*", f"{STATE}/s[0-9]*_fc*")),
)


def held_out(rel: str) -> bool:
    return any(rel == h or rel.startswith(h + "/") for h in HELD_OUT)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def listed(root: Path = ROOT) -> list[tuple[str, str]]:
    """(path, category) for every file the patterns reach, sorted by path; a file is listed once,
    under its first category. Refuses a held-out path."""
    seen: dict[str, str] = {}
    for cat, _what, patterns in CATEGORIES:
        for pat in patterns:
            for p in sorted(root.glob(pat)):
                files = sorted(q for q in p.rglob("*") if q.is_file()) if p.is_dir() else [p]
                for f in files:
                    rel = f.relative_to(root).as_posix()
                    if held_out(rel):
                        raise ValueError(f"{rel}: a held-out path is never listed")
                    if "__pycache__" in rel.split("/"):
                        continue
                    seen.setdefault(rel, cat)
    return sorted(seen.items())


def build(root: Path = ROOT, session: int | None = None, at: str | None = None) -> dict[str, Any]:
    files = []
    for rel, cat in listed(root):
        p = root / rel
        files.append({"path": rel, "category": cat, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    counts = {cat: sum(1 for f in files if f["category"] == cat) for cat, _w, _p in CATEGORIES}
    return {"schema": SCHEMA,
            "about": "ADR-0006 section 10: git-ignored files the research records rest on, by path, size and "
                     "sha256, with no content. Live files change every session; this is a snapshot.",
            "built": {"session": session, "at": at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
            "categories": {cat: what for cat, what, _p in CATEGORIES},
            "transcripts": "listed by orchestrator/token_ledger/cost_state_audit.json",
            "counts": counts, "files": files}


def check(manifest: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    """Which listed files are missing or changed now, and which files the patterns reach that the
    manifest does not list."""
    missing, changed, same = [], [], 0
    for f in manifest["files"]:
        p = root / f["path"]
        if not p.is_file():
            missing.append(f["path"])
        elif p.stat().st_size != f["bytes"] or sha256_file(p) != f["sha256"]:
            changed.append(f["path"])
        else:
            same += 1
    have = {f["path"] for f in manifest["files"]}
    new = [rel for rel, _c in listed(root) if rel not in have]
    return {"listed": len(manifest["files"]), "same": same, "changed": changed, "missing": missing, "new": new}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("build", "check"))
    ap.add_argument("--session", type=int)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if a.command == "build":
        m = build(ROOT, a.session)
        a.out.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        print(f"{a.out.relative_to(ROOT) if a.out.is_relative_to(ROOT) else a.out}: {len(m['files'])} files, "
              + ", ".join(f"{k} {v}" for k, v in m["counts"].items()))
        return 0
    m = json.loads(a.out.read_text(encoding="utf-8"))
    r = check(m, ROOT)
    print(f"listed {r['listed']}: same {r['same']}, changed {len(r['changed'])}, missing {len(r['missing'])}, "
          f"not listed {len(r['new'])} (built {m['built']})")
    for key in ("missing", "changed", "new"):
        for rel in r[key]:
            print(f"  {key}: {rel}")
    return 1 if r["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
