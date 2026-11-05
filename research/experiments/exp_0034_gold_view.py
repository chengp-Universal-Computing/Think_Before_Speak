"""EXP-0034's gold check: everything the verdicts need, for each suspect check (session 44).

Prints, per task with a suspect check: the message, the work order, the reference artifact and
both gold artifacts; then, per suspect check, its item, tags, referent, patterns, evidence and
inputs, and each artifact's lines that share a word with the item or the evidence. Reading this
output is the first held-out reading of EXP-0034 (Amendment 2, item 1). The verdict rule is
EXP-0013's: ``kept`` when the check is right and the models are wrong; ``dropped`` when the value
cannot be derived, a correct artifact need not state it, or the pattern rejects a correct form.

No model calls.

    python3 -m research.experiments.exp_0034_gold_view > orchestrator/state/s44_gold_view.txt
"""

from __future__ import annotations

import re
from collections import defaultdict

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034 as drv
from research.experiments.exp_0024_report import worksheet

STOP = {"the", "a", "an", "of", "to", "and", "or", "in", "on", "for", "is", "be", "by", "at", "with", "from",
        "that", "this", "it", "as", "are", "was", "per", "goes", "new", "old"}


def words(*texts: str) -> set[str]:
    out = set()
    for t in texts:
        for w in re.findall(r"[a-z0-9]+", t.lower().replace("_", " ")):
            if len(w) > 2 and w not in STOP:
                out.add(w)
    return out


def main() -> int:
    for line in view(cc.load_tasks(drv.TASKS["heldout"]), drv.load_rows(drv.OUT, "gold")):
        print(line)
    return 0


def view(task_list: list[dict], rows: list[dict]) -> list[str]:
    out: list[str] = []

    def print(*parts: object) -> None:  # noqa: A001 (collect the lines)
        out.append(" ".join(str(p) for p in parts))

    tasks = {t["id"]: t for t in task_list}
    sheet = worksheet(task_list, rows)
    by_task = defaultdict(list)
    for w in sheet:
        by_task[w["check"].split(":", 1)[0]].append(w)
    print(f"suspect checks: {len(sheet)} on {len(by_task)} tasks")
    for tid in sorted(by_task):
        t = tasks[tid]
        arts = [("reference", t["reference_artifact"])] + [
            (r.get("key"), r.get("text") or f"<error: {r.get('error')}>") for r in rows if r["task"] == tid]
        print("=" * 100)
        print(f"TASK {tid}  domain: {t.get('domain')}")
        print("MESSAGE:", t["message"])
        print("WORK ORDER:", t["work_order"])
        for name, text in arts:
            print(f"---- ARTIFACT {name} ({len(text.split())} words)")
            print(text)
        for w in by_task[tid]:
            cid = w["check"].split(":", 1)[1]
            c = next(x for x in t["checks"] if x["id"] == cid)
            ref = next((r for r in t["referents"] if r["id"] == c.get("referent")), None)
            print("#" * 100)
            print(f"SUSPECT {w['check']}  item {c['item']}  tags {c.get('tags')}  referent {c.get('referent')}")
            if ref:
                print("  mention:", ref["mention"], "| defined:", ref["defined"], "| example:", ref.get("value_example"))
            print("  any_of:", c["any_of"])
            print("  evidence:", c.get("evidence"))
            if c.get("inputs"):
                print("  inputs:", c["inputs"])
            for run in w["runs"]:
                print("  run:", run)
            keys = words(c["item"], " ".join(c.get("evidence") or []))
            for name, text in arts:
                hits = [ln for ln in text.splitlines() if keys & words(ln)]
                print(f"  -- lines in {name} sharing a word with the item or evidence ({len(hits)}):")
                for ln in hits[:25]:
                    print("      " + ln[:220])
    return out


if __name__ == "__main__":
    raise SystemExit(main())
