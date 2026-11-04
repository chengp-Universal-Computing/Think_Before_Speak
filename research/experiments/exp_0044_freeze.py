"""EXP-0044: check the cross_context_v3 authors' task files and freeze them, one file per task.

    python3 -m research.experiments.exp_0044_freeze [--write [--only ID ...]] [--merge]

The same rules as ``exp_0034_freeze`` (EXP-0034's Amendment 1), whose ``inspect`` and ``freeze``
it imports unchanged. For every task in ``exp_0044_briefs.PLAN`` (H31 to H38) it reads
``orchestrator/state/cc_v3/<ID>.json``, the author's output (git-ignored). A file must hold
exactly one task, whose id is the planned id, and the task must pass
``cross_context_v2.validate_task``, the frozen task check the authors ran. It prints one line of
counts per task and **no task content**, so the Developer checks the held-out tasks without reading
them (EXP-0044's analysis plan §2). A rejected or unfinished file gets only its number of issues:
the check's issue lines can quote concept ids, referent ids and item names, which are held-out text
(EXP-0044's plan review, P8). ``--show-issues`` prints them, and the record must say why.

With ``--write``, each accepted task not yet frozen (with ``--only ID ...``, only those whose
authors have reported) is copied byte for byte to
``research/benchmarks/cross_context_v3/tasks/<ID>.json``, and its sha256 is printed. A frozen file
is never overwritten. ``--merge`` builds ``research/benchmarks/cross_context_v3/merged/heldout.json``
from the frozen files in plan order; with ``--allow-missing`` it leaves out planned tasks that
were never frozen (the plan's rule for a missing author) and names them. Neither ever overwrites
``heldout.json``.

Exit 0 when every planned task is accepted (and, with ``--write``, frozen); 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as v1
from research.benchmarks import cross_context_v2 as v2
from research.experiments.exp_0034_freeze import SCHEMA, freeze, inspect
from research.experiments.exp_0044_briefs import PLAN

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "orchestrator" / "state" / "cc_v3"
DST = ROOT / "research" / "benchmarks" / "cross_context_v3" / "tasks"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def merge(dst: Path = DST, out_dir: Path | None = None, allow_missing: bool = False) -> dict[str, Any]:
    """Build ``merged/heldout.json`` from the frozen per-task files, in plan order; never overwrite it.

    The file goes in a subfolder, not beside ``tasks/`` (EXP-0044 Amendment 3): a search whose
    explicit glob matches a file name overrides the folder's ``.ignore`` for files directly in
    it, but does not enter an ignored subfolder."""
    out_dir = dst.parent / "merged" if out_dir is None else out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    planned = [tid for tid, _, _ in PLAN]
    missing = [tid for tid in planned if not (dst / f"{tid}.json").is_file()]
    if missing and not allow_missing:
        return {"ok": False, "error": f"not frozen yet: {', '.join(missing)}"}
    target = out_dir / "heldout.json"
    if target.exists():
        return {"ok": False, "error": "heldout.json exists, never overwritten"}
    ids = [tid for tid in planned if tid not in missing]
    if not ids:
        return {"ok": False, "error": "no frozen task"}
    tasks = []
    for tid in ids:
        found = v1.load_tasks(dst / f"{tid}.json")
        if len(found) != 1 or found[0].get("id") != tid or v2.validate_task(found[0]):
            return {"ok": False, "error": f"{tid}: the frozen file no longer holds one accepted task"}
        tasks.append(found[0])
    text = json.dumps({"schema": SCHEMA, "tasks": tasks}, indent=1, ensure_ascii=False) + "\n"
    target.write_text(text, encoding="utf-8")
    return {"ok": True, "tasks": ids, "left_out": missing, "sha256": sha256(target)}


def main(argv: list[str] | None = None, src: Path = SRC, dst: Path = DST) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--write", action="store_true", help="freeze each accepted task not yet frozen")
    ap.add_argument("--only", nargs="+", metavar="ID",
                    help="freeze only these tasks (those whose authors have reported); all are still checked")
    ap.add_argument("--merge", action="store_true", help="build heldout.json from the frozen per-task files")
    ap.add_argument("--allow-missing", action="store_true",
                    help="with --merge: leave out planned tasks that were never frozen, and name them")
    ap.add_argument("--show-issues", action="store_true",
                    help="print the check's issue lines, which can quote concept ids and item names "
                         "(held-out text; EXP-0044 Amendment 1, P8): the record must say why")
    a = ap.parse_args(argv)
    if a.merge:
        m = merge(dst, allow_missing=a.allow_missing)
        if not m["ok"]:
            print(f"merge refused: {m['error']}")
            return 1
        left = f"; left out: {', '.join(m['left_out'])}" if m["left_out"] else ""
        print(f"merged heldout.json {m['sha256']} ({len(m['tasks'])} tasks: {', '.join(m['tasks'])}{left})")
        return 0
    planned = [tid for tid, _, _ in PLAN]
    unknown = sorted(set(a.only or []) - set(planned))
    if unknown:
        print(f"not in the plan: {', '.join(unknown)}")
        return 2
    rows = [inspect(tid, src) for tid in planned]
    ok = True
    for r in rows:
        s = r.get("stats") or {}
        counts = " ".join(f"{k}={s[k]}" for k in sorted(s)) if s else ""
        print(f"{r['id']} {r['state']} {counts}".rstrip())
        if r["state"] != "accepted":
            if a.show_issues:
                for i in r["issues"]:
                    print(f"  issue: {i}")
            else:  # counts only: issue lines can quote held-out ids and names
                print(f"  issues: {len(r['issues'])}")
        ok = ok and r["state"] == "accepted"
    if a.write:
        for r in rows:
            if r["state"] == "accepted" and (not a.only or r["id"] in a.only):
                f = freeze(r, dst)
                tag = "frozen" if f["new"] else "already frozen"
                same = "" if f["same_as_source"] else " (DIFFERS from the author's current file)"
                print(f"{tag} {f['id']} {f['sha256']}{same}")
                ok = ok and f["same_as_source"]
    print(f"{sum(r['state'] == 'accepted' for r in rows)} of {len(rows)} accepted")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
