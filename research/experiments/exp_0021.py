"""EXP-0021: does a coverage-oriented elicitor recover values a tight handoff lost? (H-0004, candidate)

Implements EXP-0021-coverage-elicitor.md (ADR-0003 addendum 4). EXP-0020's design with one change:
the questions come from a coverage guideline (``GUIDELINE``) instead of the product's request
guideline. The candidate runs through the product's ``ModelElicitor`` class (haiku, the class's
system prompt and template) with only the guideline replaced. It sees the draft and the work order,
never the thread. Drafts, the revision prompt, the concurrent control, the repeats and the rules
are EXP-0020's (``exp_0020``), unchanged.

    python3 -m research.experiments.exp_0021 elicit  --sha256 H
    python3 -m research.experiments.exp_0021 revise  --sha256 H
    python3 -m research.experiments.exp_0021 analyze --sha256 H
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from research.benchmarks import blind_sender as bs
from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0018 as e18
from research.experiments import exp_0020 as e20
from tbs.model_elicitor import ModelElicitor

DIR = Path(__file__).parent / "EXP-0021"

GUIDELINE = """# Coverage guideline for handoffs (candidate)

The text below is a handoff: a note a sender wrote for a colleague, followed by the work order the
colleague must carry out. The colleague will do the work using only this text. They cannot ask the
sender, cannot see the conversation the note was written from, and cannot look anything up.

Your job is to find what the colleague would still need. For each deliverable the work order asks
for:

1. Think about what a correct, complete deliverable of that kind must contain: the specific names,
   identifiers, numbers, times and other concrete values that someone would have to write into it.
2. Check whether the note states each of those values.
3. For each value the deliverable needs that the note does not state, ask one question that names
   exactly the value needed. Ask first about the values whose absence would most likely make the
   deliverable wrong.

Ask about values the work needs, not about wording. Do not ask about anything the note already
states, about choices the work order leaves to the colleague, or about general practice that a
professional would know. Do not guess the answers.

Give each question the kind `missing_information`. For the span, copy verbatim the shortest part of
the text the missing value belongs to: a phrase from the note, or the deliverable's name in the
work order.
"""


def elicitor() -> ModelElicitor:
    return ModelElicitor(model=e20.MODEL, guideline=GUIDELINE)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("elicit", "revise", "analyze"))
    ap.add_argument("--tasks", type=Path, default=e18.TASKS)
    ap.add_argument("--out", type=Path, default=DIR)
    ap.add_argument("--sha256", default=None, help="refuse to run unless the task file has this sha256")
    a = ap.parse_args(argv)
    if a.sha256 and hashlib.sha256(a.tasks.read_bytes()).hexdigest() != a.sha256:
        raise SystemExit(f"{a.tasks} does not match the frozen sha256 {a.sha256}")
    tasks = wo.load_tasks(a.tasks)
    issues = [i for t in tasks for i in ma.validate_merged(t)]
    if issues or len(tasks) != 1:
        print(json.dumps({"issues": issues, "tasks": len(tasks)}, indent=1))
        return 2
    task, drafts = tasks[0], e20.load_drafts()
    elicit_f, revise_f = a.out / "elicitor.json", a.out / "revisions.json"
    if a.cmd == "elicit":
        if elicit_f.exists():
            raise SystemExit(f"{elicit_f} exists; the elicitor runs once")
        el = elicitor()
        t0 = time.time()
        res = e20.elicit_all(task, drafts, el)
        ex._dump(elicit_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                     "model": e20.MODEL, "prompt_hash": el.prompt_hash, "attempts": el.attempts,
                                     "guideline": GUIDELINE}, "rows": res})
        print(json.dumps({"drafts": len(res), "ready": sum(r["issues"] == [] for r in res),
                          "failed": sum(r["issues"] is None for r in res)}))
        return 0
    elicited = ex._load(elicit_f)["rows"]
    if a.cmd == "revise":
        if revise_f.exists():
            raise SystemExit(f"{revise_f} exists; revisions run once")
        t0 = time.time()
        rows = ex.run_calls(e20.revision_jobs(task, drafts, elicited),
                            lambda j: ex.claude_call(e20.MODEL, bs.SENDER_SYSTEM))
        ex._dump(revise_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                     "model": e20.MODEL, "system_prompt": bs.SENDER_SYSTEM,
                                     "repeats": e20.REPEATS}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    res = e20.analyze(task, drafts, elicited, ex._load(revise_f)["rows"])
    ex._dump(a.out / "analysis.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "per_draft"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
