"""EXP-0047: the worksheet for ADR-0006 section 5, step 1 (the wrong-value review); no model calls.

Runner session 61 (2026-11-05). EXP-0034's arm 3S (linker v1 over a blind sender's workspace)
gave 16 wrong values among the 120 defined-referent outcomes of each receiver (EXP-0034, "Reported,
not deciding"). Step 1 reads each one against the packet and the context, with a blind second
reader, and classes it. This module only builds the worksheet both readers read; it reads and
classes nothing.

**The rows** are the ones EXP-0034's analysis scores: the held-out chunks
(``research/experiments/EXP-0034/runs/heldout/``), rescored without the dropped checks of its gold
verdicts (``exp_0024_report.rescore``, as ``exp_0034_report_extra``). An item is a defined
referent whose outcome is ``wrong``: not every check of the referent passed (a required value
missing, or a superseded or distractor value present: a forbidden check fails when its pattern
matches), no flag line names it, and a value matches its ``value_any_of``. In all 32 items every
required check passes, so each one is a superseded or distractor value that the artifact shows.

**Each item** gives: the receiver, the task, the repeat and the referent (its id, concept,
mention and example value); every check of the referent (required, and the forbidden ones tagged
superseded or distractor, which say what the context's old and other values are) with checker v1's
verdict and whether the gold verdicts dropped it; and the artifact's lines that match the
referent's value patterns. **Each task** gives
its message, work order and context, and the arm 3S packet the receivers got (rendered as the driver
rendered it, from the accepted sender workspace). The receiver's full text is in the item.

**The classes** (fixed here before any item was read; the readers' brief repeats them):
- ``guess``: the value is in neither the packet nor the message, and the context does not give it
  for another thing or an earlier time.
- ``copied_distractor``: the context gives the value for another thing (a distractor), and the
  receiver took it from the packet or the message.
- ``superseded``: the context gives the value as an earlier value of the same referent, and the
  receiver took it from the packet or the message.
- ``checker_miss``: the receiver's value is right (or a correct equivalent), and checker v1's
  patterns did not match it.
- ``other``: none of these, with a note.

Each reader also answers ``in_packet``: does the packet show the wrong value?

    python3 -m research.experiments.exp_0047_wrong_values --out orchestrator/state/wv_worksheet.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CLASSES = ("guess", "copied_distractor", "superseded", "checker_miss", "other")
ARM = "3S"
SCHEMA = "tbs.exp0047.worksheet/1"


def _load() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    from research.benchmarks import cross_context as cc
    from research.experiments import exp_0034 as drv
    from research.experiments.exp_0024_report import rescore
    tasks = cc.load_tasks(drv.TASKS["heldout"])
    _keep, info = drv.gold_account(tasks, drv.OUT)
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    by_id = {t["id"]: t for t in tasks}
    srows = rescore(by_id, drv.load_rows(drv.OUT, "heldout"), dropped)
    senders, _writers = drv.load_material(drv.OUT, tasks)
    return tasks, by_id, srows, {"senders": senders, "dropped": dropped}


def worksheet() -> dict[str, Any]:
    """The worksheet: ``items`` (one per wrong value, in receiver, task, repeat and referent order)
    and ``tasks`` (the reading material of each task that has an item)."""
    from research.benchmarks.work_order import check_artifact, first_match
    from research.benchmarks import cross_context as cc
    from research.experiments import exp_0034 as drv
    from research.experiments import exp_0034_analysis as an
    _tasks, by_id, srows, extra = _load()
    items: list[dict[str, Any]] = []
    used: set[str] = set()
    for model in drv.RECEIVERS:
        rows = sorted(an.called(srows, ARM, model), key=lambda r: (r["task"], r.get("repeat", 0)))
        for r in rows:
            task = by_id[r["task"]]
            text = r.get("text") or ""
            body = cc.split_flags(text)[1]
            verdicts = {c["id"]: c["passed"] for c in check_artifact(task, text)}
            for ref in task["referents"]:
                o = r["referents"].get(ref["id"])
                if not o or not o["defined"] or o["outcome"] != "wrong":
                    continue
                checks = [c for c in task["checks"] if c.get("referent") == ref["id"]]
                items.append({
                    "item": f"{drv.short(model)} {r['task']} r{r.get('repeat', 0)} {ref['id']}",
                    "receiver": drv.short(model), "task": r["task"], "repeat": r.get("repeat", 0),
                    "referent": {k: ref[k] for k in ("id", "concept", "mention", "value_example", "value_any_of")},
                    "checks": [{"id": c["id"], "kind": c["kind"], "item": c.get("item"), "any_of": c["any_of"],
                                "tags": c.get("tags", []), "evidence": c.get("evidence"),
                                "passed": verdicts.get(c["id"]),
                                "dropped": c["id"] in extra["dropped"].get(r["task"], set())}
                               for c in checks],
                    "value_lines": [ln for ln in body.splitlines() if first_match(ref["value_any_of"], ln) is not None],
                    "artifact": text,
                })
                used.add(r["task"])
    out_tasks = {}
    for tid in sorted(used):
        task = by_id[tid]
        ws = extra["senders"].get(tid)
        out_tasks[tid] = {"message": task["message"], "work_order": task["work_order"], "context": task["context"],
                          "packet": drv.material(task, ARM, ws) if ws else None,
                          "dropped_checks": sorted(extra["dropped"].get(tid, set()))}
    return {"schema": SCHEMA, "arm": ARM, "classes": list(CLASSES),
            "counts": {m: sum(1 for i in items if i["receiver"] == m) for m in sorted({i["receiver"] for i in items})},
            "items": items, "tasks": out_tasks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", help="write the worksheet (keep it under orchestrator/state/, git-ignored)")
    args = ap.parse_args(argv)
    ws = worksheet()
    if args.out:
        Path(args.out).write_text(json.dumps(ws, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"counts": ws["counts"], "items": len(ws["items"]), "tasks": sorted(ws["tasks"]),
                      "packets_missing": sorted(t for t, v in ws["tasks"].items() if v["packet"] is None)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
