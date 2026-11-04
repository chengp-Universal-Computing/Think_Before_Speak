"""EXP-0008 analysis: prose_digest control vs tbs_md and prose.

Implements the pre-registered analysis in EXP-0008-prose-digest-control.md:
per-task input-token comparisons with sign tests over tasks, clarification errors
against the relabelled v2b gold, and accuracy, each per model.

    python3 -m research.experiments.exp_0008 [--out research/experiments/EXP-0008/analysis.json]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from research.benchmarks.clar_relabel import GOLD, LABELS, load_labels, rescore
from research.benchmarks.paired_handoff import sign_test, summarize

DIR = Path(__file__).parent / "EXP-0008"
EXP4 = Path(__file__).parent / "EXP-0004"
MODELS = ("opus", "haiku")
COMPARISONS = (("tbs_md", "prose_digest"), ("prose_digest", "prose"), ("tbs_md", "prose"))


def bad_pairs(rows: list[dict[str, Any]], arms: tuple[str, ...]) -> set[tuple[str, int]]:
    """(task, repeat) pairs where any of ``arms`` errored or failed to parse."""
    return {(r["task"], r["repeat"]) for r in rows if r["arm"] in arms and (r["error"] or not r["parsed"])}


def per_task_mean(rows: list[dict[str, Any]], arm: str, key: str) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for r in rows:
        if r["arm"] == arm and not r["error"]:
            acc.setdefault(r["task"], []).append(r[key])
    return {t: sum(v) / len(v) for t, v in acc.items()}


def token_comparison(rows: list[dict[str, Any]], a: str, b: str) -> dict[str, Any]:
    """Per-task mean input tokens of arm a vs arm b; sign test over tasks."""
    ma, mb = per_task_mean(rows, a, "input_tokens"), per_task_mean(rows, b, "input_tokens")
    tasks = sorted(set(ma) & set(mb))
    diffs = {t: ma[t] - mb[t] for t in tasks}
    more = sum(d > 0 for d in diffs.values())
    less = sum(d < 0 for d in diffs.values())
    return {"tasks": len(tasks), f"{a}_more": more, f"{a}_less": less, "ties": len(tasks) - more - less,
            "sign_test_p": round(sign_test(more, less), 4),
            "mean_diff_tokens": round(sum(diffs.values()) / max(1, len(tasks)), 1),
            "mean_rel_diff": round(sum(diffs[t] / mb[t] for t in tasks) / max(1, len(tasks)), 4),
            "per_task_diff": {t: round(d, 1) for t, d in diffs.items()}}


def unneeded_by_item(rows: list[dict[str, Any]], gold: dict[str, Any]) -> dict[str, dict[str, int]]:
    out: dict[str, Counter] = {}
    for r in rows:
        notreq = set(gold[r["task"]]["not_required"])
        c = out.setdefault(r["arm"], Counter())
        for cid in r.get("clarify") or []:
            if cid in notreq:
                c[f"{r['task'].split('-')[0]}:{cid}"] += 1
    return {arm: dict(sorted(c.items())) for arm, c in out.items()}


def analyse(rows: list[dict[str, Any]], gold: dict[str, Any]) -> dict[str, Any]:
    arms = tuple(dict.fromkeys(r["arm"] for r in rows))
    summ = summarize(rows, baseline="prose")
    clar_all = rescore(rows, gold)["arms"]
    out: dict[str, Any] = {
        "runs": len(rows),
        "errors": sum(bool(r["error"]) for r in rows),
        "parse_failures": sum(not r["parsed"] for r in rows),
        "arms": {arm: {**{k: summ["arms"][arm][k] for k in (
                     "runs", "accuracy", "known_accuracy", "fabrication_rate", "false_unknowns",
                     "accuracy_by_kind", "handoff_chars_mean", "input_tokens_mean",
                     "output_tokens_mean", "seconds_mean", "cost_usd_total")},
                     "clar_v2b": clar_all[arm]} for arm in arms},
        "unneeded_by_item": unneeded_by_item(rows, gold),
        "comparisons": {},
    }
    for a, b in COMPARISONS:
        if a not in arms or b not in arms:
            continue
        drop = bad_pairs(rows, (a, b))
        sub = [r for r in rows if r["arm"] in (a, b) and (r["task"], r["repeat"]) not in drop]
        acc = summarize(sub, baseline=b)["paired"][f"{a}_vs_{b}"]
        clar = rescore(sub, gold, baseline=b)["paired"][f"{a}_vs_{b}"]
        out["comparisons"][f"{a}_vs_{b}"] = {
            "dropped_pairs": sorted(f"{t}#{k}" for t, k in drop),
            "input_tokens": token_comparison(sub, a, b),
            "accuracy_paired": acc,
            "clarification_errors_paired_v2b": clar,
        }
    return out


def overask_labels(rows: list[dict[str, Any]], gold: dict[str, Any], la: dict, lb: dict) -> dict[str, int]:
    """How the two blind labellers labelled each unneeded ask: ``answered`` items were
    overlooked by the receiver; ``not_needed`` items are absent from the handoff and the thread."""
    out: Counter = Counter()
    for r in rows:
        for cid in r.get("clarify") or []:
            if cid in gold[r["task"]]["not_required"]:
                out[f"{la[r['task']][cid]}/{lb[r['task']][cid]}"] += 1
    return dict(sorted(out.items()))


def markdown(res: dict[str, Any]) -> str:
    """The record's tables, rendered from the analysis result (no hand transcription)."""
    lines = ["| Model | Arm | Accuracy | Fabrication | Input tok. (mean) | Handoff chars | v2b required asked "
             "| v2b unneeded | v2b precision | Seconds (mean) | Cost USD |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in MODELS:
        for arm, s in res.get(m, {}).get("arms", {}).items():
            c = s["clar_v2b"]
            lines.append(f"| {m} | {arm} | {s['accuracy']:.3f} | {s['fabrication_rate']:.3f} | "
                         f"{s['input_tokens_mean']:.1f} | {s['handoff_chars_mean']:.0f} | "
                         f"{c['tp']}/{c['tp'] + c['missed']} | {c['unneeded']} | {c['precision']:.3f} | "
                         f"{s['seconds_mean']:.2f} | {s['cost_usd_total']:.4f} |")
    lines += ["", "| Model | Comparison | Input tokens: A more / A less (tasks), p | Mean diff (tok) "
              "| Mean rel. diff | Accuracy W/L/T, p | Clarification errors W/L/T, p |",
              "|---|---|---|---|---|---|---|"]
    for m in MODELS:
        for name, c in res.get(m, {}).get("comparisons", {}).items():
            t, acc, cl = c["input_tokens"], c["accuracy_paired"], c["clarification_errors_paired_v2b"]
            a = name.split("_vs_")[0]
            lines.append(f"| {m} | {name.replace('_vs_', ' vs ')} | {t[a + '_more']} / {t[a + '_less']}, "
                         f"p={t['sign_test_p']} | {t['mean_diff_tokens']:+.1f} | {t['mean_rel_diff']:+.2%} | "
                         f"{acc['wins']}/{acc['losses']}/{acc['ties']}, p={acc['sign_test_p']} | "
                         f"{cl['wins']}/{cl['losses']}/{cl['ties']}, p={cl['sign_test_p']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DIR / "analysis.json")
    ap.add_argument("--md", action="store_true", help="print the record's markdown tables instead of JSON")
    a = ap.parse_args(argv)
    gold = json.loads(GOLD.read_text(encoding="utf-8"))["tasks"]
    la, lb = load_labels(LABELS["a"]), load_labels(LABELS["b"])
    res: dict[str, Any] = {"overask_labels": {}}
    # H-0004 headroom: what kind of item do receivers over-ask? (EXP-0004 rows and this run's rows)
    for m in MODELS:
        for src in (EXP4 / f"{m}.json", DIR / f"{m}.json"):
            if src.exists():
                rows = json.loads(src.read_text(encoding="utf-8"))["rows"]
                res["overask_labels"][f"{src.parent.name}/{m}"] = overask_labels(rows, gold, la, lb)
    for m in MODELS:
        p = DIR / f"{m}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            res[m] = {"meta": {k: d["meta"].get(k) for k in ("model", "repeats", "arms", "wall_seconds",
                                                              "digests_sha256")},
                      **analyse(d["rows"], gold)}
    print(markdown(res) if a.md else json.dumps(res, indent=1))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
