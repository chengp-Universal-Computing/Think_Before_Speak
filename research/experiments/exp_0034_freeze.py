"""EXP-0034: check the authors' task files and freeze them, one file per task (``cross_context_v2``).

    python3 -m research.experiments.exp_0034_freeze [--write]

For every task in ``exp_0034_briefs.PLAN`` it reads ``orchestrator/state/cc_v2/<ID>.json``, the
author's output (git-ignored). A file must hold exactly one task, whose id is the planned id, and
the task must pass ``cross_context_v2.validate_task``: v1's frozen validator at v2's sizes. It
prints one line of counts per task and **no task content**, so the Developer can check the
held-out tasks before the freeze without reading them (EXP-0024's rule).

With ``--write``, each accepted task not yet frozen (with ``--only ID ...``, only those whose
authors have reported, so a file an author may still be editing is never frozen) is copied byte for byte to
``research/benchmarks/cross_context_v2/tasks/<ID>.json``, a valid ``tbs.cross-context-tasks/0.1``
file of one task, and its sha256 is printed. A frozen file is never overwritten, so tasks can be
frozen as their authors finish, across sessions. A rejected or missing task is listed and not
frozen.

Exit 0 when every planned task is accepted (and, with ``--write``, frozen); 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as v1
from research.benchmarks import cross_context_v2 as v2
from research.experiments.exp_0034_briefs import PLAN

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "orchestrator" / "state" / "cc_v2"
DST = ROOT / "research" / "benchmarks" / "cross_context_v2" / "tasks"
SCHEMA = "tbs.cross-context-tasks/0.1"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect(task_id: str, src: Path = SRC) -> dict[str, Any]:
    """The author's file for ``task_id``: ``state`` is missing, rejected or accepted, with counts."""
    p = src / f"{task_id}.json"
    row: dict[str, Any] = {"id": task_id, "file": str(p)}
    if not p.is_file():
        return {**row, "state": "missing", "issues": ["no file"]}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return {**row, "state": "rejected", "issues": [f"not readable JSON ({type(exc).__name__})"]}
    tasks = doc.get("tasks") if isinstance(doc, dict) else None
    issues = []
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        issues.append(f"schema is not {SCHEMA}")
    if not isinstance(tasks, list) or len(tasks) != 1 or not isinstance(tasks[0], dict):
        return {**row, "state": "rejected", "issues": issues + ["the file must hold exactly one task"]}
    task = tasks[0]
    if task.get("id") != task_id:
        issues.append(f"task id is {task.get('id')!r}, not {task_id!r}")
    issues += v2.validate_task(task)
    row["stats"] = v1.task_stats(task)
    row["sha256"] = sha256(p)
    return {**row, "state": "rejected" if issues else "accepted", "issues": issues}


def freeze(row: dict[str, Any], dst: Path = DST) -> dict[str, Any]:
    """Copy an accepted file to ``dst/<ID>.json`` unless a frozen copy exists; never overwrite."""
    out = dst / f"{row['id']}.json"
    if out.exists():
        return {"id": row["id"], "frozen": str(out), "sha256": sha256(out), "new": False,
                "same_as_source": sha256(out) == row.get("sha256")}
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(row["file"], out)
    return {"id": row["id"], "frozen": str(out), "sha256": sha256(out), "new": True,
            "same_as_source": sha256(out) == row.get("sha256")}


def merge(dst: Path = DST, out_dir: Path | None = None) -> dict[str, Any]:
    """Build ``dev.json`` (D*) and ``heldout.json`` (H*) from the frozen per-task files, in plan
    order (Amendment 1). Every planned task must be frozen, and neither file may exist yet."""
    out_dir = dst.parent if out_dir is None else out_dir
    planned = [tid for tid, _, _ in PLAN]
    missing = [tid for tid in planned if not (dst / f"{tid}.json").is_file()]
    if missing:
        return {"ok": False, "error": f"not frozen yet: {', '.join(missing)}"}
    files = {"dev.json": [t for t in planned if t.startswith("D")],
             "heldout.json": [t for t in planned if t.startswith("H")]}
    clash = [n for n in files if (out_dir / n).exists()]
    if clash:
        return {"ok": False, "error": f"exists, never overwritten: {', '.join(clash)}"}
    out: dict[str, Any] = {"ok": True, "files": {}}
    for name, ids in files.items():
        tasks = []
        for tid in ids:
            found = v1.load_tasks(dst / f"{tid}.json")
            if len(found) != 1 or found[0].get("id") != tid or v2.validate_task(found[0]):
                return {"ok": False, "error": f"{tid}: the frozen file no longer holds one accepted task"}
            tasks.append(found[0])
        text = json.dumps({"schema": SCHEMA, "tasks": tasks}, indent=1, ensure_ascii=False) + "\n"
        (out_dir / name).write_text(text, encoding="utf-8")
        out["files"][name] = {"tasks": ids, "sha256": sha256(out_dir / name)}
    return out


def main(argv: list[str] | None = None, src: Path = SRC, dst: Path = DST) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--write", action="store_true", help="freeze each accepted task not yet frozen")
    ap.add_argument("--only", nargs="+", metavar="ID",
                    help="freeze only these tasks (those whose authors have reported); all are still checked")
    ap.add_argument("--merge", action="store_true",
                    help="build dev.json and heldout.json from the frozen per-task files (all must be frozen)")
    a = ap.parse_args(argv)
    if a.merge:
        m = merge(dst)
        if not m["ok"]:
            print(f"merge refused: {m['error']}")
            return 1
        for name, f in m["files"].items():
            print(f"merged {name} {f['sha256']} ({len(f['tasks'])} tasks: {', '.join(f['tasks'])})")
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
        for i in r["issues"] if r["state"] != "accepted" else []:
            print(f"  issue: {i}")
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
