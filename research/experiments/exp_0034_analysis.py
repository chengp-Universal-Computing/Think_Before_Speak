"""EXP-0034 analysis: Q1, Q1s, Q5, Q6 and M*, as the analysis plan and its Amendment 2 fix them.

Written by runner session 42 before any held-out task text was read and before any receiver
call (Amendment 2, item 3, the plan Reviewer's P3). Version 2 (session 42, 08:38Z) fixes the 11
code-review findings C1 to C7 and C9 to C12 (``research/experiments/EXP-0034/code_review.md``),
before any held-out reading. Pure functions over result rows, tested on synthetic rows. EXP-0024's
frozen analysis functions are reused by import (``pass_rate``: micro pooling over check results;
``at_least`` with ``EPS``).

A row is one receiver job, as in EXP-0024, plus the receiver's model id:

    {"task", "arm", "level", "repeat", "model", "error", "input_tokens", "cost_usd",
     "checks": [{"id", "kind", "passed"}, ...]}

- Only held-out rows count: task ids starting with ``H`` (dev is never pooled; C9).
- A row whose ``error`` is ``"missing_material"`` (arm 3S's or arm 5's material failed both
  attempts) counts as **every counted required check failed** (Amendment 2, item 4), whatever its
  own ``checks`` hold (C7). The counted ids are ``keep[task]``, or, without ``keep``, the task's
  required ids seen in any row. It made no receiver call, so it is left out of token and dollar
  means.
- A row with any other error (a CLI error after the retry) is left out of success and tokens and
  counted (item 2). Its dollars were spent, so they count in the receiver dollars (C6; Amendment
  4: "every attempt's dollars count").
- A task with no counted required check in an arm has no difference: it is left out of the
  per-task condition and listed in ``tasks_without_checks`` (C1), never compared through NaN.
- ``keep`` maps a task id to the required check ids that count (confirmed and kept, by the gold
  check); ``None`` counts every required check.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Any, Iterable

from research.experiments.exp_0024_analysis import EPS, at_least, by_task, mean, pass_rate

POOLED_MARGIN = -0.05
TASK_MARGIN = -0.20
TOKEN_RATIO = 0.5
MATCH = 0.05
M_STATED = 10
MIN_TASKS = 10          # Amendment 2, item 23 (P25): fewer held-out tasks make a verdict indicative
NO_COST_DIFF_USD = 0.0001
BOOTSTRAP = (10_000, 34)
MISSING = "missing_material"
HELDOUT_PREFIX = "H"


def _nan(*xs: float) -> bool:
    return any(isinstance(x, float) and math.isnan(x) for x in xs)


def rows_for(rows: Iterable[dict[str, Any]], arm: str, receiver: str) -> list[dict[str, Any]]:
    """Every held-out G0 job of this arm and receiver."""
    return [r for r in rows if r["arm"] == arm and r.get("level", "G0") == "G0" and r.get("model") == receiver
            and str(r.get("task", "")).startswith(HELDOUT_PREFIX)]


def scored(rows: list[dict[str, Any]], arm: str, receiver: str) -> list[dict[str, Any]]:
    """Rows that count for success: no error, or missing material (scored as failed)."""
    return [r for r in rows_for(rows, arm, receiver) if not r.get("error") or r.get("error") == MISSING]


def called(rows: list[dict[str, Any]], arm: str, receiver: str) -> list[dict[str, Any]]:
    """Rows with a successful receiver call (for token means)."""
    return [r for r in rows_for(rows, arm, receiver) if not r.get("error")]


def spent(rows: list[dict[str, Any]], arm: str, receiver: str) -> list[dict[str, Any]]:
    """Rows that made at least one receiver call, errored ones included (for dollar means)."""
    return [r for r in rows_for(rows, arm, receiver) if r.get("error") != MISSING]


def errors(rows: list[dict[str, Any]], arm: str, receiver: str) -> int:
    return sum(1 for r in rows_for(rows, arm, receiver) if r.get("error") and r.get("error") != MISSING)


def _required_ids(rows: Iterable[dict[str, Any]]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        for c in r.get("checks") or []:
            if c.get("kind") == "required":
                out[r["task"]].add(c["id"])
    return out


def _forced(subset: list[dict[str, Any]], all_rows: list[dict[str, Any]],
            keep: dict[str, set[str]] | None) -> list[dict[str, Any]]:
    """``subset`` with every missing-material row replaced by one that fails every counted check."""
    ids = _required_ids(all_rows)
    out = []
    for r in subset:
        if r.get("error") == MISSING:
            counted = sorted(keep.get(r["task"], set()) if keep is not None else ids.get(r["task"], set()))
            r = {**r, "checks": [{"id": i, "kind": "required", "passed": False} for i in counted]}
        out.append(r)
    return out


def success(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> float:
    return pass_rate(rows, keep)[0]


def compare(rows: list[dict[str, Any]], a: str, b: str, receiver: str,
            keep: dict[str, set[str]] | None, exclude: Iterable[str] = ()) -> dict[str, Any]:
    """Arm ``a`` against arm ``b``: pooled (micro) success difference and per-task differences."""
    ex = set(exclude)
    ra = _forced([r for r in scored(rows, a, receiver) if r["task"] not in ex], rows, keep)
    rb = _forced([r for r in scored(rows, b, receiver) if r["task"] not in ex], rows, keep)
    ta, tb = by_task(ra), by_task(rb)
    per_task: dict[str, float] = {}
    without: list[str] = []
    for t in sorted(set(ta) & set(tb)):
        (sa, na), (sb, nb) = pass_rate(ta[t], keep), pass_rate(tb[t], keep)
        if na == 0 or nb == 0:
            without.append(t)
        else:
            per_task[t] = sa - sb
    s_a, s_b = success(ra, keep), success(rb, keep)
    return {"a": a, "b": b, "receiver": receiver, "success_a": s_a, "success_b": s_b,
            "pooled_diff": s_a - s_b, "per_task_diff": per_task, "tasks": len(per_task),
            "tasks_without_checks": without,
            "errors": {a: errors(rows, a, receiver), b: errors(rows, b, receiver)},
            "missing": {a: sum(r.get("error") == MISSING for r in ra), b: sum(r.get("error") == MISSING for r in rb)}}


def success_conditions(c: dict[str, Any]) -> dict[str, bool]:
    per = list(c["per_task_diff"].values())
    return {"pooled": (not _nan(c["pooled_diff"])) and at_least(c["pooled_diff"], POOLED_MARGIN),
            "every_task": bool(per) and at_least(min(per), TASK_MARGIN)}


def _missing_tasks(rows: list[dict[str, Any]], arms: tuple[str, ...], receiver: str) -> set[str]:
    return {r["task"] for a in arms for r in rows_for(rows, a, receiver) if r.get("error") == MISSING}


def paired_only(rows: list[dict[str, Any]], a: str, b: str, receiver: str,
                keep: dict[str, set[str]] | None, exclude: Iterable[str] = ()) -> dict[str, Any]:
    """The comparison on tasks where neither arm is missing (reported apart; item 4)."""
    ex = set(exclude) | _missing_tasks(rows, (a, b), receiver)
    c = compare(rows, a, b, receiver, keep, exclude=ex)
    return {"left_out": sorted(ex), "pooled_diff": c["pooled_diff"], "per_task_diff": c["per_task_diff"],
            "conditions": success_conditions(c), "tasks": c["tasks"]}


def break_even(s: float, target: float, r: float) -> int | None:
    """The smallest integer M >= 1 with ``at_least(target, r + s / M)``; None when the
    denominator ``target - r`` is not positive or an input is NaN (C4, C5)."""
    if _nan(s, target, r):
        return None
    room = target - r
    if room <= 0:
        return None
    m = max(1, math.ceil(s / room))
    while m > 1 and at_least(target, r + s / (m - 1)):
        m -= 1
    while not at_least(target, r + s / m):
        m += 1
    return m


def _mean(xs: list[float]) -> float:
    return mean(xs) if xs else float("nan")


def q1(rows: list[dict[str, Any]], receiver: str, keep: dict[str, set[str]] | None = None) -> dict[str, Any]:
    """Arm 3 against arm 2 (EXP-0024's rule). Q1 with haiku; Q1s with sonnet."""
    c = compare(rows, "3", "2", receiver, keep)
    cond = success_conditions(c)
    t3 = _mean([r["input_tokens"] for r in called(rows, "3", receiver)])
    t2 = _mean([r["input_tokens"] for r in called(rows, "2", receiver)])
    ratio = t3 / t2 if t2 and not _nan(t2) else float("nan")
    cond["tokens"] = (not _nan(ratio)) and at_least(TOKEN_RATIO, ratio)
    return {**c, "token_ratio": ratio, "conditions": cond, "yes": all(cond.values()),
            "decides": c["tasks"] >= MIN_TASKS}


def q5(rows: list[dict[str, Any]], receiver: str, sender_tokens: float, sender_usd: float,
       keep: dict[str, set[str]] | None = None, m: int = M_STATED) -> dict[str, Any]:
    """Arm 3S against arm 2: Q1's success conditions, and R3S + S/M <= 0.5 R2 in tokens (tokens
    decide; dollars reported). ``sender_tokens`` and ``sender_usd`` are means over tasks of each
    sender's input (cache included) plus output tokens, and dollars, summed over its attempts."""
    c = compare(rows, "3S", "2", receiver, keep)
    cond = success_conditions(c)
    r3s = _mean([r["input_tokens"] for r in called(rows, "3S", receiver)])
    r2 = _mean([r["input_tokens"] for r in called(rows, "2", receiver)])
    u3s = _mean([r["cost_usd"] for r in spent(rows, "3S", receiver)])
    u2 = _mean([r["cost_usd"] for r in spent(rows, "2", receiver)])
    cost_tokens = r3s + sender_tokens / m
    cond["tokens"] = (not _nan(cost_tokens, r2)) and at_least(TOKEN_RATIO * r2, cost_tokens)

    def ok(target: float, cost: float) -> bool:
        return (not _nan(target, cost)) and at_least(target, cost)

    return {**c, "conditions": cond, "yes": all(cond.values()), "decides": c["tasks"] >= MIN_TASKS,
            "m": m, "cost_tokens": cost_tokens, "arm2_tokens": r2, "receiver_tokens": r3s,
            "cost_tokens_m1": r3s + sender_tokens, "tokens_ok_m1": ok(TOKEN_RATIO * r2, r3s + sender_tokens),
            "m_star_tokens": break_even(sender_tokens, TOKEN_RATIO * r2, r3s),
            "cost_usd": u3s + sender_usd / m, "arm2_usd": u2, "receiver_usd": u3s,
            "usd_ok": ok(TOKEN_RATIO * u2, u3s + sender_usd / m),
            "usd_ok_m1": ok(TOKEN_RATIO * u2, u3s + sender_usd),
            "m_star_usd": break_even(sender_usd, TOKEN_RATIO * u2, u3s),
            "paired_only": paired_only(rows, "3S", "2", receiver, keep)}


def bootstrap_diff(rows: list[dict[str, Any]], a: str, b: str, receiver: str,
                   keep: dict[str, set[str]] | None, n: int = BOOTSTRAP[0], seed: int = BOOTSTRAP[1],
                   exclude: Iterable[str] = ()) -> tuple[float, float]:
    """A task-level bootstrap 95% interval of the pooled difference (reported, not deciding)."""
    ex = set(exclude)
    ta = by_task(_forced([r for r in scored(rows, a, receiver) if r["task"] not in ex], rows, keep))
    tb = by_task(_forced([r for r in scored(rows, b, receiver) if r["task"] not in ex], rows, keep))
    tasks = sorted(set(ta) & set(tb))
    if not tasks:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        pick = [rng.choice(tasks) for _ in tasks]
        d = success([r for t in pick for r in ta[t]], keep) - success([r for t in pick for r in tb[t]], keep)
        if not _nan(d):
            diffs.append(d)
    if not diffs:
        return (float("nan"), float("nan"))
    diffs.sort()
    k = len(diffs)
    return (diffs[int(0.025 * k)], diffs[min(k - 1, int(0.975 * k))])


def q6(rows: list[dict[str, Any]], receiver: str, sender_usd: float, writer_usd: float,
       keep: dict[str, set[str]] | None = None, m: int = M_STATED, bootstrap: bool = True,
       apart: Iterable[str] = ()) -> dict[str, Any]:
    """Arm 3S against arm 5: matched if |diff| <= 0.05; if matched, the cheaper per message wins.
    ``sender_usd`` and ``writer_usd`` are means over all tasks, every attempt's dollars counted.
    ``apart``: tasks whose sender and writer report different models (item 10), reported apart."""
    ap = sorted(set(apart))
    c = compare(rows, "3S", "5", receiver, keep, exclude=ap)
    d = c["pooled_diff"]
    matched = (not _nan(d)) and at_least(MATCH, abs(d))
    r3s = _mean([r["cost_usd"] for r in spent(rows, "3S", receiver) if r["task"] not in ap])
    r5 = _mean([r["cost_usd"] for r in spent(rows, "5", receiver) if r["task"] not in ap])

    def verdict(mm: int) -> dict[str, Any]:
        tbs, nl = sender_usd / mm + r3s, writer_usd + r5
        if _nan(tbs, nl):
            cheaper = None
        elif not at_least(abs(tbs - nl), NO_COST_DIFF_USD):
            cheaper = "no cost difference"
        else:
            cheaper = "3S" if tbs < nl else "5"
        return {"m": mm, "usd_3S": tbs, "usd_5": nl, "cheaper": cheaper}

    out = {**c, "matched": matched, "decides": c["tasks"] >= MIN_TASKS, "apart": ap,
           "receiver_usd": {"3S": r3s, "5": r5},
           "per_task_beyond_0_20": [t for t, x in c["per_task_diff"].items() if not at_least(-TASK_MARGIN, abs(x))],
           "m_star_usd": break_even(sender_usd, writer_usd + r5, r3s),
           "paired_only": paired_only(rows, "3S", "5", receiver, keep, exclude=ap)}
    if matched:
        out["cost"] = verdict(m)
        out["cost_m1"] = verdict(1)
    else:
        out["higher_success"] = None if _nan(d) else ("3S" if d > 0 else "5")
    if bootstrap:
        out["bootstrap_95"] = bootstrap_diff(rows, "3S", "5", receiver, keep, exclude=ap)
    return out
