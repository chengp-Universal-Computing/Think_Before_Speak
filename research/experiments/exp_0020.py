"""EXP-0020: does elicitation before sending recover values a tight handoff lost? (H-0004)

Implements EXP-0020-elicitation-before-sending.md. The drafts are EXP-0019's 12 ``nl150`` haiku
notes (150-word budget, frozen EXP-0018 merged task); they lose 6 to 11 of 37 scored values.

- ``elicit``: the product's model elicitor (``tbs.model_elicitor.ModelElicitor``, haiku, its
  guideline and prompts unchanged) reads only what the colleague will get: the draft and the work
  order. Never the thread.
- ``revise``: per draft, ``REPEATS`` isolated haiku revision calls per arm. Each call gets the exact
  EXP-0019 sender prompt (brief with the 150-word budget, the thread, the work order) plus the
  draft and a request to revise it within the same budget.
  - ``elicitor`` arm: the request also lists the elicitor's questions. A draft the elicitor finds
    ready (no issues) is sent unchanged, as the product would send it.
  - ``control`` arm: the same request with no questions.
- ``analyze``: EXP-0018 fidelity (37 scored values, text as written or normalised), words, and the
  pre-registered paired rules (exact one-sided sign-flip test over drafts).

    python3 -m research.experiments.exp_0020 elicit  --sha256 H
    python3 -m research.experiments.exp_0020 revise  --sha256 H
    python3 -m research.experiments.exp_0020 analyze --sha256 H
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import blind_sender as bs
from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0018 as e18
from tbs.model_elicitor import Asked, ModelElicitor

DIR = Path(__file__).parent / "EXP-0020"
DRAFTS_FILE = Path(__file__).parent / "EXP-0019" / "senders.json"
DRAFT_ARM = "nl150"
BUDGET = 150
MODEL = "haiku"
REPEATS = 3
ARMS = ("elicitor", "control")
ALPHA = 0.05

QUESTIONS_INTRO = (" A reviewer who sees only what your colleague will see (the draft and the work order) "
                   "asked these questions:\n")
REVISION_TAIL = """
You already wrote this draft handoff:
=== DRAFT START ===
{draft}
=== DRAFT END ===

Before it is sent, check the draft against the thread.{questions}
Revise the draft into your final handoff. The word limit above still applies. Reply with only the revised note.
"""


# ---- drafts and elicitation ----------------------------------------------------------------------

def load_drafts(path: Path = DRAFTS_FILE) -> list[dict[str, Any]]:
    """EXP-0019's ``nl150`` rows, in repeat order."""
    rows = ex._load(path)["rows"]
    return sorted((r for r in rows if r["arm"] == DRAFT_ARM and not r["error"] and r["text"].strip()),
                  key=lambda r: r["repeat"])


def elicitor_text(draft: str, work_order: str) -> str:
    """What the colleague will get, and all the elicitor sees: the handoff and the work order."""
    return f"{draft.strip()}\n\nWork order: {work_order.strip()}"


def questions(issues: list[dict[str, Any]]) -> list[str]:
    """The questions the product surfaces (``model_elicitor.to_result``'s default for a blank one)."""
    return [it.get("question") or f'What exactly is meant by "{it["span"]}"?' for it in issues]


def revision_prompt(task: dict[str, Any], draft: str, issues: list[dict[str, Any]] | None) -> str:
    qs = ""
    if issues:
        qs = QUESTIONS_INTRO + "\n".join(f"{i}. {q}" for i, q in enumerate(questions(issues), 1))
    return bs.sender_prompt(task, "nl", BUDGET) + REVISION_TAIL.format(draft=draft.strip(), questions=qs)


def elicit_all(task: dict[str, Any], drafts: list[dict[str, Any]], elicitor: ModelElicitor,
               max_parallel: int = 12) -> list[dict[str, Any]]:
    def one(d: dict[str, Any]) -> dict[str, Any]:
        asked: Asked = elicitor.ask(elicitor_text(d["text"], task["work_order"]))
        print(f"{d['key']:<12} issues={None if asked.issues is None else len(asked.issues)} "
              f"calls={len(asked.replies)} err={asked.error or '-'}", flush=True)
        return {"draft": d["key"], "issues": asked.issues, "error": asked.error,
                "replies": [r.to_dict() for r in asked.replies]}

    with ThreadPoolExecutor(max_workers=max_parallel) as pool:
        return list(pool.map(one, drafts))


def revision_jobs(task: dict[str, Any], drafts: list[dict[str, Any]],
                  elicited: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Both arms interleaved by draft and repeat. A ready draft gets no elicitor-arm call (it is sent
    unchanged); a draft whose elicitation failed gets no call in either arm (it leaves the analysis)."""
    by_draft = {e["draft"]: e for e in elicited}
    jobs = []
    for d in drafts:
        e = by_draft[d["key"]]
        if e["issues"] is None:
            continue
        for rep in range(REPEATS):
            for arm in ARMS:
                if arm == "elicitor" and not e["issues"]:
                    continue
                jobs.append({"key": f"{arm}.{d['key']}.r{rep}", "task": task["id"], "arm": arm, "draft": d["key"],
                             "form": "nl", "budget": BUDGET, "sender": MODEL, "repeat": rep,
                             "prompt": revision_prompt(task, d["text"], e["issues"] if arm == "elicitor" else None)})
    return jobs


# ---- analysis ------------------------------------------------------------------------------------

def signflip_p(d: list[float]) -> float:
    """One-sided exact p for mean(d) > 0 over all 2^n sign assignments (no seed needed)."""
    n = len(d)
    if n == 0:
        return 1.0
    obs, hits = sum(d), 0
    for mask in range(2 ** n):
        if sum(-x if (mask >> i) & 1 else x for i, x in enumerate(d)) >= obs - 1e-9:
            hits += 1
    return round(hits / 2 ** n, 4)


def _stats(xs: list[float]) -> dict[str, Any]:
    return {"n": len(xs), "mean": round(statistics.fmean(xs), 3) if xs else None,
            "sd": round(statistics.stdev(xs), 3) if len(xs) > 1 else None,
            "min": round(min(xs), 3) if xs else None, "max": round(max(xs), 3) if xs else None}


def handoffs(task: dict[str, Any], drafts: list[dict[str, Any]], elicited: list[dict[str, Any]],
             rows: list[dict[str, Any]], drop: frozenset[str] | None = None) -> list[dict[str, Any]]:
    """Every scored handoff: the drafts (arm ``draft``), the revisions, and ready drafts sent unchanged
    in the elicitor arm. Elicitor failures leave both arms (a validity count, not content)."""
    failed = {e["draft"] for e in elicited if e["issues"] is None}
    ready = {e["draft"] for e in elicited if e["issues"] == []}
    out = []
    for d in drafts:
        base = d | {"budget": BUDGET, "draft": d["key"]}
        out.append(e18.build_handoff(task, base | {"arm": "draft"}, drop) | {"draft": d["key"]})
        if d["key"] in ready:
            out.append(e18.build_handoff(task, base | {"arm": "elicitor", "key": f"elicitor.{d['key']}.ready"}, drop)
                       | {"draft": d["key"], "ready": True})
    for r in rows:
        if r["draft"] in failed or r["error"]:
            continue
        out.append(e18.build_handoff(task, r, drop) | {"draft": r["draft"]})
    return out


def _per100(h: dict[str, Any]) -> float:
    return 100.0 * h["fidelity"]["carried"] / h["words"] if h.get("words") else 0.0


def per_draft(hs: list[dict[str, Any]], arm: str, metric: Callable[[dict[str, Any]], float]) -> dict[str, float]:
    vals: dict[str, list[float]] = {}
    for h in hs:
        if h["arm"] == arm and h["valid"]:
            vals.setdefault(h["draft"], []).append(metric(h))
    return {k: statistics.fmean(v) for k, v in vals.items()}


def paired_rule(hs: list[dict[str, Any]], a: str, b: str, metric: Callable[[dict[str, Any]], float]) -> dict[str, Any]:
    pa, pb = per_draft(hs, a, metric), per_draft(hs, b, metric)
    keys = sorted(set(pa) & set(pb))
    d = [pa[k] - pb[k] for k in keys]
    p = signflip_p(d)
    return {"compare": f"{a} > {b}", "pairs": len(d), "mean_diff": round(statistics.fmean(d), 3) if d else None,
            "wins": sum(x > 0 for x in d), "losses": sum(x < 0 for x in d), "ties": sum(x == 0 for x in d),
            "p": p, "pass": p < ALPHA}


def _carried(h: dict[str, Any]) -> float:
    return float(h["fidelity"]["carried"])


def analyze(task: dict[str, Any], drafts: list[dict[str, Any]], elicited: list[dict[str, Any]],
            rows: list[dict[str, Any]]) -> dict[str, Any]:
    hs = handoffs(task, drafts, elicited, rows)
    lost_draft = {h["draft"]: set(h["fidelity"]["lost"]) for h in hs if h["arm"] == "draft"}
    out: dict[str, Any] = {"drafts": len(drafts)}
    kinds: dict[str, int] = {}
    for e in elicited:
        for it in e["issues"] or []:
            kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    out["elicitor"] = {
        "ready": sorted(e["draft"] for e in elicited if e["issues"] == []),
        "failed": sorted(e["draft"] for e in elicited if e["issues"] is None),
        "issues_per_draft": _stats([len(e["issues"]) for e in elicited if e["issues"] is not None]),
        "kinds": dict(sorted(kinds.items(), key=lambda kv: -kv[1])),
        "verbatim_share": round(statistics.fmean([it["verbatim"] for e in elicited for it in e["issues"] or []]), 3)
        if any(e["issues"] for e in elicited) else None,
        "calls": sum(len(e["replies"]) for e in elicited)}
    out["arms"] = {}
    for arm in ("draft", *ARMS):
        mine = [h for h in hs if h["arm"] == arm and h["valid"]]
        lost: dict[str, int] = {}
        for h in mine:
            for cid in h["fidelity"]["lost"]:
                lost[cid] = lost.get(cid, 0) + 1
        rec = [len(lost_draft[h["draft"]] - set(h["fidelity"]["lost"])) for h in mine]
        drp = [len(set(h["fidelity"]["lost"]) - lost_draft[h["draft"]]) for h in mine]
        out["arms"][arm] = {"handoffs": len(mine), "carried": _stats([_carried(h) for h in mine]),
                            "carried_per_100_words": _stats([_per100(h) for h in mine]),
                            "words": _stats([h["words"] for h in mine]),
                            "over_budget": sum(h["over_budget"] for h in mine),
                            "recovered_vs_draft": _stats(rec), "dropped_vs_draft": _stats(drp),
                            "lost_by_check": dict(sorted(lost.items(), key=lambda kv: (-kv[1], kv[0])))}
    out["rule1_values"] = paired_rule(hs, "elicitor", "control", _carried)
    out["rule2_values_per_word"] = paired_rule(hs, "elicitor", "control", _per100)
    r1, r2 = out["rule1_values"]["pass"], out["rule2_values_per_word"]["pass"]
    out["decision"] = ("H-0004 supported on this dev task: elicitor-guided revision carries more values, also per "
                       "word, than a plain revision pass (fresh tasks and receivers next)" if r1 and r2 else
                       "more values but not per word (length): H-0004 not supported" if r1 else
                       "no more values than a plain revision pass: H-0004 not supported")
    out["reported"] = {
        "control_vs_draft_values": paired_rule(hs, "control", "draft", _carried),
        "elicitor_vs_draft_values": paired_rule(hs, "elicitor", "draft", _carried),
        "control_vs_elicitor_values": paired_rule(hs, "control", "elicitor", _carried),
        "words_elicitor_vs_control": paired_rule(hs, "elicitor", "control", lambda h: float(h["words"])),
        "all_49_values": paired_rule(handoffs(task, drafts, elicited, rows, frozenset()), "elicitor", "control",
                                     _carried)}
    means = {arm: per_draft(hs, arm, _carried) for arm in ("draft", *ARMS)}
    n_issues = {e["draft"]: None if e["issues"] is None else len(e["issues"]) for e in elicited}
    out["per_draft"] = [{"draft": d["key"], "issues": n_issues.get(d["key"]),
                         **{arm: round(means[arm][d["key"]], 3) if d["key"] in means[arm] else None
                            for arm in means}} for d in drafts]
    out["errors"] = {"revisions": sum(bool(r["error"]) for r in rows),
                     "elicitor_failed_replies": sum(bool(x["error"]) for e in elicited for x in e["replies"])}
    el_replies = [x for e in elicited for x in e["replies"]]
    out["cost"] = {
        "elicitor_calls": {"calls": len(el_replies),
                           "input_tokens_mean": round(statistics.fmean([x["input_tokens"] for x in el_replies]), 1)
                           if el_replies else None,
                           "output_tokens_mean": round(statistics.fmean([x["output_tokens"] for x in el_replies]), 1)
                           if el_replies else None,
                           "cost_usd_total": round(sum(x["cost_usd"] for x in el_replies), 4),
                           "seconds_mean": round(statistics.fmean([x["seconds"] for x in el_replies]), 1)
                           if el_replies else None},
        "revision_calls": {arm: e18._cost([r for r in rows if r["arm"] == arm and not r["error"]]) for arm in ARMS}}
    return out


# ---- CLI -----------------------------------------------------------------------------------------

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
    task, drafts = tasks[0], load_drafts()
    elicit_f, revise_f = a.out / "elicitor.json", a.out / "revisions.json"
    if a.cmd == "elicit":
        if elicit_f.exists():
            raise SystemExit(f"{elicit_f} exists; the elicitor runs once")
        el = ModelElicitor(model=MODEL)
        t0 = time.time()
        res = elicit_all(task, drafts, el)
        ex._dump(elicit_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1), "model": MODEL,
                                     "prompt_hash": el.prompt_hash, "attempts": el.attempts}, "rows": res})
        print(json.dumps({"drafts": len(res), "ready": sum(r["issues"] == [] for r in res),
                          "failed": sum(r["issues"] is None for r in res)}))
        return 0
    elicited = ex._load(elicit_f)["rows"]
    if a.cmd == "revise":
        if revise_f.exists():
            raise SystemExit(f"{revise_f} exists; revisions run once")
        t0 = time.time()
        rows = ex.run_calls(revision_jobs(task, drafts, elicited), lambda j: ex.claude_call(MODEL, bs.SENDER_SYSTEM))
        ex._dump(revise_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1), "model": MODEL,
                                     "system_prompt": bs.SENDER_SYSTEM, "repeats": REPEATS}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    res = analyze(task, drafts, elicited, ex._load(revise_f)["rows"])
    ex._dump(a.out / "analysis.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "per_draft"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
