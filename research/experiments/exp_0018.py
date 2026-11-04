"""EXP-0018 pilot: four-artifact (49-value) handoffs at natural length and at 150 words.

Implements EXP-0018-large-content-pilot.md (ADR-0003). One merged task
(``research/benchmarks/multi_artifact_pilot/tasks.json``, built by ``multi_artifact --build``):

- ``senders``: 2 budget arms (``free``: no word budget; ``b150``) x 2 forms x 2 sender models x 4
  repeats, each one isolated ``claude -p`` call on ``blind_sender``'s prompt. The free arm's
  brief is the same brief without its budget line.
- ``receivers``: haiku x 3 per valid handoff, seeing only the handoff and the combined work order,
  plus whole-thread controls (haiku x 3, opus x 1, sonnet x 1). Each source task's checks are
  scored only on its own ``=== ARTIFACT n ===`` block.
- ``analyze``: fidelity over the checks a whole handoff can attribute (the task file's
  ``fidelity_excluded`` is left out), the pre-registered rules per budget arm, and the
  reported-only analyses, including receiver input plus output tokens and dollar cost.

    python3 -m research.experiments.exp_0018 senders   --sha256 H
    python3 -m research.experiments.exp_0018 receivers --sha256 H
    python3 -m research.experiments.exp_0018 analyze
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import blind_sender as bs
from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0016 as e16

DIR = Path(__file__).parent / "EXP-0018"
TASKS = ma.PILOT_FILE
BUDGETS: dict[str, int | None] = {"free": None, "b150": 150}
SENDER_MODELS = ex.SENDER_MODELS            # opus (CLI default) and haiku
SENDER_REPEATS = 4
RECEIVER_MODEL, RECEIVER_REPEATS = "haiku", 3
CONTROLS = ex.CONTROLS                      # whole merged thread: haiku x 3, opus x 1, sonnet x 1
CEILING = 0.95
ARMS = ex.ARMS                              # ("nl", "tbs")
NO_BUDGET = 10 ** 9

# Fidelity only (receiver artifacts are scored by the unchanged checkers). The normalised form applies
# EXP-0016's hyphen rule, and drops a period right after a digit that ends a sentence ("max 24." ->
# "max 24"), because many checks' number patterns forbid a following period. A line-leading list
# marker ("12. ") is kept, so list numbering cannot match a bare-number pattern. A value counts as
# stated if its patterns match the text as written OR its normalised form: the hyphen rule alone
# would break host names such as inv-pg12-a1 (W02.k1, W02.k2).
_FINAL_PERIOD = re.compile(r"(?m)(^[ \t]*\d+\.(?=\s))|(?<=\d)\.(?=\s|$)")
_SEP = "\n\n#####\n\n"   # no check pattern can match across it


def normalized_form(text: str) -> str:
    return _FINAL_PERIOD.sub(lambda m: m.group(1) or "", e16.normalize(text))


def normalize(text: str) -> str:
    norm = normalized_form(text)
    return text if norm == text else text + _SEP + norm


# ---- senders -------------------------------------------------------------------------------------

def sender_prompt(task: dict[str, Any], form: str, budget: int | None) -> str:
    """``blind_sender.sender_prompt``; with no budget, the same brief without its budget line."""
    if budget is not None:
        return bs.sender_prompt(task, form, budget)
    if form not in bs.FORMS:
        raise ValueError(f"unknown form {form!r}")
    brief = bs.BRIEF_COMMON + (bs.FORMAT_TBS if form == "tbs" else bs.FORMAT_NL)
    m = bs.materials(task)
    return bs.SENDER_PROMPT.format(brief=brief.strip() + "\n", thread=m["thread"], work_order=m["work_order"])


def sender_jobs(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"key": f"{arm}.{form}.{name}.r{rep}", "task": t["id"], "arm": arm, "budget": b, "form": form,
             "sender": name, "repeat": rep, "prompt": sender_prompt(t, form, b)}
            for t in tasks for arm, b in BUDGETS.items() for form in bs.FORMS for name in SENDER_MODELS
            for rep in range(SENDER_REPEATS)]


def excluded(task: dict[str, Any]) -> frozenset[str]:
    return frozenset(task.get("fidelity_excluded") or {})


def build_handoff(task: dict[str, Any], row: dict[str, Any], drop: frozenset[str] | None = None,
                  norm: Callable[[str], str] = normalize) -> dict[str, Any]:
    h = ex.build_handoff(task, row, excluded(task) if drop is None else drop,
                         row["budget"] or NO_BUDGET, norm)
    h["arm"] = row["arm"]
    return h


# ---- receivers -----------------------------------------------------------------------------------

def receiver_jobs(task: dict[str, Any], handoffs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    jobs = []
    for h in handoffs:
        if not h["valid"]:
            continue
        prompt = wo.WORK_PROMPT.format(handoff=h["receiver_text"], work_order=task["work_order"].strip())
        for rep in range(RECEIVER_REPEATS):
            jobs.append({"key": f"{h['key']}~{RECEIVER_MODEL}{rep}", "task": task["id"], "arm": h["arm"],
                         "form": h["form"], "handoff": h["key"], "receiver": RECEIVER_MODEL,
                         "model": RECEIVER_MODEL, "repeat": rep, "prompt": prompt})
    for name, model, n in CONTROLS:
        for rep in range(n):
            jobs.append({"key": f"thread~{name}{rep}", "task": task["id"], "arm": "thread", "form": "thread",
                         "handoff": None, "receiver": name, "model": model, "repeat": rep,
                         "prompt": wo.build_prompt(task)})
    return jobs


def score_run(task: dict[str, Any], text: str, whole_text: bool = False) -> dict[str, Any]:
    """Per-block checks. An unsplittable reply is a format failure: every required check fails and
    forbidden checks are not counted (primary); ``whole_text`` scores it on the whole reply."""
    res, seg = ma.check_reply(task, text)
    if not seg and not whole_text:
        res = [{**c, "passed": False, "match": None} for c in res if c["kind"] == "required"]
    return {"checks": res, "segmented": seg}


# ---- analysis ------------------------------------------------------------------------------------

def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def _cost(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"calls": len(rows),
            "input_tokens_mean": _mean([r["input_tokens"] for r in rows]),
            "output_tokens_mean": _mean([r["output_tokens"] for r in rows]),
            "in_plus_out_mean": _mean([r["input_tokens"] + r["output_tokens"] for r in rows]),
            "cost_usd_mean": _mean([r["cost_usd"] for r in rows]),
            "cost_usd_total": round(sum(r["cost_usd"] for r in rows), 4)}


def analyze_arm(task: dict[str, Any], sender_rows: list[dict[str, Any]], receiver_rows: list[dict[str, Any]],
                drop: frozenset[str] | None = None, norm: Callable[[str], str] = normalize,
                whole_text: bool = False) -> dict[str, Any]:
    """The pre-registered rules and reported measures for one budget arm's senders and receivers."""
    handoffs = [build_handoff(task, r, drop, norm) for r in sender_rows]
    hk = {h["key"]: h for h in handoffs}
    rec = [r | score_run(task, r["text"], whole_text) for r in receiver_rows
           if r["handoff"] in hk and not r["error"]]
    req_all = [c["id"] for c in task["checks"] if c["kind"] == "required"]
    scored = set(req_all) - (excluded(task) if drop is None else drop)
    tags = {c["id"]: c.get("tags", []) for c in task["checks"]}
    out: dict[str, Any] = {"handoffs": len(handoffs), "fidelity_scored": len(scored)}

    share = {a: [h["fidelity"]["carried_share"] for h in handoffs if h["form"] == a] for a in ARMS}
    mean_share = {a: _mean(v) for a, v in share.items()}
    loss = any(m is not None and m < CEILING for m in mean_share.values())
    out["rule1_loss"] = {"mean_carried_share": mean_share, "threshold": CEILING, "loss": loss,
                         "mean_strict_share": {a: _mean([h["fidelity"]["required_share"] for h in handoffs
                                                         if h["form"] == a]) for a in ARMS},
                         "by_sender": {f"{a}.{s}": _mean([h["fidelity"]["carried_share"] for h in handoffs
                                                          if h["form"] == a and h["sender"] == s])
                                       for a in ARMS for s in SENDER_MODELS}}
    sp: dict[tuple[str, str, int], dict[str, float]] = {}
    for h in handoffs:
        sp.setdefault(ex._pair_key(h), {})[h["form"]] = h["fidelity"]["carried"]
    out["rule2_sender_pairs"] = ex.paired(sp, "higher")

    rp: dict[tuple[str, str, int], dict[str, float]] = {}
    cost_pairs: dict[tuple[str, str, int], dict[str, float]] = {}
    tok_pairs: dict[tuple[str, str, int], dict[str, float]] = {}
    per_handoff = []
    for h in handoffs:
        runs = [r for r in rec if r["handoff"] == h["key"]]
        if not h["valid"]:
            fails = [len(req_all)] * RECEIVER_REPEATS
        else:
            fails = [sum(not c["passed"] for c in r["checks"] if c["kind"] == "required") for r in runs]
        mf = sum(fails) / len(fails) if fails else None
        if mf is not None:
            rp.setdefault(ex._pair_key(h), {})[h["form"]] = mf
        if runs:
            cost_pairs.setdefault(ex._pair_key(h), {})[h["form"]] = sum(r["cost_usd"] for r in runs) / len(runs)
            tok_pairs.setdefault(ex._pair_key(h), {})[h["form"]] = sum(
                r["input_tokens"] + r["output_tokens"] for r in runs) / len(runs)
        f = h["fidelity"]
        per_handoff.append({k: h.get(k) for k in ("key", "valid", "words", "budget_words", "concepts", "over_budget")}
                           | {"carried": f["carried"], "required": f["required"], "strict": f["required_stated"],
                              "lost": f["lost"], "derivable": f["derivable"], "issues": h["issues"],
                              "mean_required_failed": mf, "runs": len(runs),
                              "unsegmented_runs": sum(not r["segmented"] for r in runs)})
    out["rule3_receiver_pairs"] = ex.paired(rp, "lower")
    out["failed_handoffs"] = {a: sum(not h["valid"] for h in handoffs if h["form"] == a) for a in ARMS}
    out["over_budget"] = {a: sum(h["over_budget"] for h in handoffs if h["form"] == a) for a in ARMS}

    def rates(rows: list[dict[str, Any]]) -> dict[str, Any]:
        o: dict[str, Any] = {"runs": len(rows), "unsegmented": sum(not r["segmented"] for r in rows)}
        for kind in ("required", "forbidden"):
            cs = [c for r in rows for c in r["checks"] if c["kind"] == kind]
            o[kind] = ex._rate(sum(not c["passed"] for c in cs), len(cs))
        o["required_by_source"] = {}
        for s in task["sources"]:
            cs = [c for r in rows for c in r["checks"] if c["kind"] == "required" and c["source"] == s]
            o["required_by_source"][s] = ex._rate(sum(not c["passed"] for c in cs), len(cs))
        return o | _cost(rows)

    out["receiver_rates"] = {a: rates([r for r in rec if r["form"] == a]) for a in ARMS}
    out["receiver_cost_pairs"] = {"in_plus_out_tokens": ex.paired(tok_pairs, "lower"),
                                  "cost_usd": ex.paired(cost_pairs, "lower")}
    out["sender_cost"] = {a: _cost([r for r in sender_rows if r["form"] == a and not r["error"]]) for a in ARMS}
    out["sizes"] = {a: {"words": [h.get("words") for h in handoffs if h["form"] == a],
                        "budget_words": [h.get("budget_words") for h in handoffs if h["form"] == a],
                        "concepts": [h.get("concepts") for h in handoffs if h["form"] == a]} for a in ARMS}

    link = {a: {"carried": [0, 0], "not_carried": [0, 0]} for a in ARMS}
    for r in rec:
        f = hk[r["handoff"]]["fidelity"]
        carried = scored - set(f["lost"])
        for c in r["checks"]:
            if c["kind"] == "required" and c["id"] in scored and r["segmented"]:
                acc = link[r["form"]]["carried" if c["id"] in carried else "not_carried"]
                acc[0], acc[1] = acc[0] + c["passed"], acc[1] + 1
    out["fidelity_link"] = {a: {k: {"passed": p, "total": n, "pass_rate": round(p / n, 4) if n else None}
                                for k, (p, n) in v.items()} for a, v in link.items()}
    lost: dict[str, dict[str, int]] = {a: {} for a in ARMS}
    for h in handoffs:
        for cid in h["fidelity"]["lost"]:
            for key in [cid.split(".")[0], *tags[cid]]:
                lost[h["form"]][key] = lost[h["form"]].get(key, 0) + 1
    out["lost_by_source_and_tag"] = lost
    out["per_handoff"] = per_handoff
    return out


def analyze(task: dict[str, Any], sender_rows: list[dict[str, Any]], receiver_rows: list[dict[str, Any]]) -> dict[str, Any]:
    res: dict[str, Any] = {}
    value_colliding = frozenset(c for c, why in (task.get("fidelity_excluded") or {}).items()
                                if any(w.startswith("value") for w in why))
    for arm in BUDGETS:
        s = [r for r in sender_rows if r["arm"] == arm]
        keys = {r["key"] for r in s}
        rr = [r for r in receiver_rows if r["handoff"] in keys]
        res[arm] = {"main": analyze_arm(task, s, rr),
                    "sens_all_49_values": analyze_arm(task, s, rr, drop=frozenset()),
                    "sens_value_collisions_only": analyze_arm(task, s, rr, drop=value_colliding),
                    "sens_unnormalized": analyze_arm(task, s, rr, norm=ex._same),
                    "sens_whole_text_unsegmented": analyze_arm(task, s, rr, whole_text=True)}
    ctrl = [r | score_run(task, r["text"]) for r in receiver_rows if r["arm"] == "thread" and not r["error"]]
    res["thread_controls"] = {
        name: {"runs": len(rows), "unsegmented": sum(not r["segmented"] for r in rows),
               "required_failed": [sum(not c["passed"] for c in r["checks"] if c["kind"] == "required") for r in rows],
               "forbidden_failed": [sum(not c["passed"] for c in r["checks"] if c["kind"] == "forbidden") for r in rows],
               "failed_ids": [sorted(c["id"] for c in r["checks"] if not c["passed"]) for r in rows]} | _cost(rows)
        for name in {r["receiver"] for r in ctrl} for rows in [[r for r in ctrl if r["receiver"] == name]]}
    res["gold_suspects"] = sorted(
        c["id"] for c in task["checks"] if c["kind"] == "required"
        and all(not x["passed"] for r in ctrl if r["receiver"] in ("opus", "sonnet") and r["segmented"]
                for x in r["checks"] if x["id"] == c["id"])
        and any(r["receiver"] in ("opus", "sonnet") and r["segmented"] for r in ctrl))
    res["errors"] = {"senders": sum(bool(r["error"]) for r in sender_rows),
                     "receivers": sum(bool(r["error"]) for r in receiver_rows)}
    return res


SUMMARY = ("handoffs", "fidelity_scored", "failed_handoffs", "over_budget", "rule1_loss", "rule2_sender_pairs",
           "rule3_receiver_pairs", "receiver_cost_pairs", "lost_by_source_and_tag")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("senders", "receivers", "analyze"))
    ap.add_argument("--tasks", type=Path, default=TASKS)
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
    task = tasks[0]
    senders_f, receivers_f = a.out / "senders.json", a.out / "receivers.json"
    if a.cmd == "senders":
        if senders_f.exists():
            raise SystemExit(f"{senders_f} exists; senders run once")
        t0 = time.time()
        rows = ex.run_calls(sender_jobs(tasks), lambda j: ex.claude_call(SENDER_MODELS[j["sender"]], bs.SENDER_SYSTEM))
        ex._dump(senders_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                      "budgets": BUDGETS, "system_prompt": bs.SENDER_SYSTEM,
                                      "models": SENDER_MODELS}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    if a.cmd == "receivers":
        if receivers_f.exists():
            raise SystemExit(f"{receivers_f} exists; receivers run once")
        handoffs = [build_handoff(task, r) for r in ex._load(senders_f)["rows"]]
        t0 = time.time()
        rows = ex.run_calls(receiver_jobs(task, handoffs), lambda j: ex.claude_call(j["model"], wo.RECEIVER_SYSTEM))
        ex._dump(receivers_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                        "system_prompt": wo.RECEIVER_SYSTEM}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    res = analyze(task, ex._load(senders_f)["rows"], ex._load(receivers_f)["rows"])
    ex._dump(a.out / "analysis.json", res)
    print(json.dumps({arm: {k: res[arm]["main"][k] for k in SUMMARY} for arm in BUDGETS}
                     | {k: res[k] for k in ("thread_controls", "gold_suspects", "errors")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
