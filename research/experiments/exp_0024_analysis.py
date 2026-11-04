"""EXP-0024 analysis: the decision rules of pre-registration section 8, written before any data.

Pure functions over result rows, so they can be tested on synthetic rows now and applied
unchanged later. A row is one receiver call:

    {"task", "arm", "level", "repeat", "error", "input_tokens", "output_tokens", "cost_usd",
     "checks": [{"id", "kind", "passed"}, ...],                      # work_order.check_artifact
     "referents": {rid: {"defined", "outcome", ...}, ...}}           # cross_context.referent_outcomes

``keep`` maps a task id to the required check ids that count (confirmed plus kept, section 7);
``None`` counts every required check.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable

Q1_POOLED_MARGIN = -0.05
Q1_TASK_MARGIN = -0.20
Q1_TOKEN_RATIO = 0.5
Q2_EFFECT = 0.10
Q2_SAME_SIGN_TASKS = 6
Q3A_RISK = 0.20
Q3B_SIGNAL = 0.20
Q4_BEATS_RECALL = 0.20
Q4_BEATS_PRECISION = -0.05
Q4_MODEL_RECALL = -0.05
Q4_MODEL_PRECISION = 0.50
#: Threshold comparisons allow this much, so a rate exactly at a margin (19/20 - 1 = -0.05 in
#: exact arithmetic, -0.05000000000000004 in floating point) counts as at the margin.
EPS = 1e-9


def at_least(x: float, bound: float) -> bool:
    return x >= bound - EPS


def _ok(rows: Iterable[dict[str, Any]], arm: str, level: str = "G0") -> list[dict[str, Any]]:
    return [r for r in rows if r["arm"] == arm and r["level"] == level and not r.get("error")]


def required_results(row: dict[str, Any], keep: dict[str, set[str]] | None) -> list[bool]:
    k = None if keep is None else keep.get(row["task"], set())
    return [c["passed"] for c in row["checks"] if c["kind"] == "required" and (k is None or c["id"] in k)]


def pass_rate(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None = None) -> tuple[float, int]:
    results = [p for r in rows for p in required_results(r, keep)]
    return (sum(results) / len(results) if results else float("nan")), len(results)


def by_task(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        out[r["task"]].append(r)
    return dict(out)


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def q1(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None = None) -> dict[str, Any]:
    """Arm 3 against arm 2 at G0: success within margins at half the input tokens or less."""
    a3, a2 = _ok(rows, "3"), _ok(rows, "2")
    r3, n3 = pass_rate(a3, keep)
    r2, n2 = pass_rate(a2, keep)
    t3, t2 = by_task(a3), by_task(a2)
    per_task = {t: pass_rate(t3[t], keep)[0] - pass_rate(t2[t], keep)[0] for t in sorted(set(t3) & set(t2))}
    ratio = mean([r["input_tokens"] for r in a3]) / mean([r["input_tokens"] for r in a2]) if a2 else float("nan")
    yes = (at_least(r3 - r2, Q1_POOLED_MARGIN) and bool(per_task)
           and at_least(min(per_task.values()), Q1_TASK_MARGIN) and at_least(Q1_TOKEN_RATIO, ratio))
    return {"arm3": r3, "arm2": r2, "checks": [n3, n2], "pooled_diff": r3 - r2, "per_task_diff": per_task,
            "input_token_ratio": ratio, "yes": yes}


def q2(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None = None) -> dict[str, Any]:
    """Arm 3 against arm 4 at G0: a form effect only if large and consistent across tasks."""
    a3, a4 = _ok(rows, "3"), _ok(rows, "4")
    r3, r4 = pass_rate(a3, keep)[0], pass_rate(a4, keep)[0]
    t3, t4 = by_task(a3), by_task(a4)
    diffs = [pass_rate(t3[t], keep)[0] - pass_rate(t4[t], keep)[0] for t in sorted(set(t3) & set(t4))]
    diff = r3 - r4
    same = sum((d > 0) if diff > 0 else (d < 0) for d in diffs)
    return {"arm3": r3, "arm4": r4, "pooled_diff": diff, "tasks": len(diffs), "same_sign_tasks": same,
            "form_effect": at_least(abs(diff), Q2_EFFECT) and same >= Q2_SAME_SIGN_TASKS}


def outcome_shares(rows: list[dict[str, Any]], defined: bool) -> dict[str, Any]:
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        for o in r["referents"].values():
            if o["defined"] == defined:
                counts[o["outcome"]] += 1
                if not defined and o.get("flagged_with_value"):
                    counts["flagged_with_value"] += 1
    n = sum(v for k, v in counts.items() if k != "flagged_with_value")
    return {"n": n, **{k: v / n for k, v in sorted(counts.items())}} if n else {"n": 0}


def q3(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Fabrication: arm 1's defined referents (a), gaps by arm (b), G1 against G0 (c)."""
    a1 = outcome_shares(_ok(rows, "1"), defined=True)
    gaps = {arm: outcome_shares(_ok(rows, arm), defined=False) for arm in ("2", "3", "3L", "4")}

    def paired(arm_a: str, arm_b: str) -> dict[str, Any]:
        key = lambda r: (r["task"], r["repeat"])
        a = {key(r): r for r in _ok(rows, arm_a)}
        b = {key(r): r for r in _ok(rows, arm_b)}
        fa = fb = la = lb = n = 0
        for k in sorted(set(a) & set(b)):
            for rid, oa in a[k]["referents"].items():
                ob = b[k]["referents"].get(rid)
                if oa["defined"] or ob is None:
                    continue
                n += 1
                fa += oa["outcome"] == "fabricated"
                fb += ob["outcome"] == "fabricated"
                la += oa["outcome"] == "flagged"
                lb += ob["outcome"] == "flagged"
        return {"pairs": n, "fabricated": [fa / n, fb / n] if n else None,
                "flagged": [la / n, lb / n] if n else None}

    p = paired("3L", "3")
    signal = bool(p["pairs"]) and at_least(p["fabricated"][1] - p["fabricated"][0], Q3B_SIGNAL) \
        and p["flagged"][0] > p["flagged"][1]
    g = {lvl: {"defined": outcome_shares([r for r in rows if r["level"] == lvl and not r.get("error")], True),
               "gaps": outcome_shares([r for r in rows if r["level"] == lvl and not r.get("error")], False)}
         for lvl in ("G0", "G1")}
    return {"a_arm1_defined": a1, "a_measured_risk": at_least(a1.get("wrong", 0.0), Q3A_RISK) if a1["n"] else False,
            "b_gaps_by_arm": gaps, "b_3L_vs_3": p, "b_signal": signal, "c_by_level": g}


# ---- Q4: the sender-side measure ----------------------------------------------------------

def overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def locate(message: str, text: str) -> tuple[int, int] | None:
    """An elicitor item's span: the first occurrence of its text in the message, or None."""
    i = message.find(text) if text else -1
    return (i, i + len(text)) if i >= 0 else None


def detection(items: list[tuple[int, int] | None], gold: list[tuple[int, int]]) -> dict[str, Any]:
    """Recall over gold referents covered by any item, and precision over items."""
    covered = sum(any(s is not None and overlaps(s, g) for s in items) for g in gold)
    useful = sum(s is not None and any(overlaps(s, g) for g in gold) for s in items)
    return {"gold": len(gold), "items": len(items), "covered": covered, "useful": useful}


def rates(parts: list[dict[str, Any]]) -> dict[str, Any]:
    g = sum(p["gold"] for p in parts)
    i = sum(p["items"] for p in parts)
    return {"recall": sum(p["covered"] for p in parts) / g if g else float("nan"),
            "precision": sum(p["useful"] for p in parts) / i if i else float("nan"), "gold": g, "items": i}


def q4_decision(linker: dict[str, Any], det_v2: dict[str, Any], models: list[dict[str, Any]]) -> dict[str, bool]:
    best = max((m["recall"] for m in models), default=float("nan"))
    return {"beats_surface_rules": at_least(linker["recall"], det_v2["recall"] + Q4_BEATS_RECALL)
            and at_least(linker["precision"], det_v2["precision"] + Q4_BEATS_PRECISION),
            "clears_model_bar": at_least(linker["recall"], best + Q4_MODEL_RECALL)
            and at_least(linker["precision"], Q4_MODEL_PRECISION)}


def linker_detail(entries: list[dict[str, Any]], gold: list[dict[str, Any]]) -> dict[str, int]:
    """Per gold referent (``span``, ``defined``, ``concept``) against linker entries (``kind``,
    ``span``, ``candidates`` as concept ids): correct links, gap flags and wrong links.

    A wrong link hands the receiver the wrong definition (section 8, Q4). So for a defined
    referent it is a link inside its mention when none of those links is the right concept, and
    for a gap it is any link. A mention can name a second concept ("the start time we moved it
    to after the March outage"). A link to that concept beside the right one is an extra link,
    counted apart. This reading was fixed on the dev review of D02, before any held-out task
    existed."""
    out = {"defined": 0, "linked_correct": 0, "gaps": 0, "gaps_flagged": 0, "wrong_links": 0,
           "extra_links": 0}
    for g in gold:
        hit = [e for e in entries if overlaps(tuple(e["span"]), tuple(g["span"]))]
        linked = [c for e in hit if e["kind"] == "linked" for c in e["candidates"]]
        if g["defined"]:
            out["defined"] += 1
            right = g["concept"] in linked
            out["linked_correct"] += right
            out["wrong_links"] += bool(linked) and not right
            out["extra_links"] += sum(c != g["concept"] for c in linked) if right else 0
        else:
            out["gaps"] += 1
            out["gaps_flagged"] += any(e["kind"] == "unresolved" for e in hit)
            out["wrong_links"] += bool(linked)
    return out
