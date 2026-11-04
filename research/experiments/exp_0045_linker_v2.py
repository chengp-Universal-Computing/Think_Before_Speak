"""EXP-0045: linker v2 against linker v1 on development data (no model calls).

    python3 -m research.experiments.exp_0045_linker_v2 [--out research/experiments/EXP-0045/measure.json]

For each of three groups (EXP-0024's 10 tasks over the authors' workspaces, EXP-0034's 14 over
the authors' workspaces, EXP-0034's 14 over the blind senders' workspaces), and for each linker:
the carried count (``exp_0024_runs.carried`` on the rendered packet), the pooled rendered
characters, and the packets' concepts and mentions. On the 24 labelled tasks (the authors'
workspaces): ``exp_0024_analysis.linker_detail`` with each linker's entries, on the labellers'
gold (held-out tasks) or the authors' referents (dev tasks). The record's rule (EXP-0045 §1):
v2 is better on development data when, on every group, its carried count is greater than v1's
and its pooled size is at most ``BOUND`` times v1's, and its wrong links on the labelled tasks
are no more than v1's.

Reads only ``research/benchmarks/cross_context_v1/``, ``research/benchmarks/cross_context_v2/``,
the two labels files and EXP-0034's stored sender replies. It opens no ``cross_context_v3`` file.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_analysis as an
from research.experiments import exp_0024_report as rep
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as e34
from tbs import linker as linker_v1
from tbs import packet02
from tbs.candidates import linker_v2
from tbs.candidates import packet02_linker_v2
from tbs.resolver import Unit

ROOT = Path(__file__).resolve().parent.parent.parent
BOUND = 1.25
V1_SETS = {"dev": ROOT / "research/benchmarks/cross_context_v1/dev.json",
           "heldout": ROOT / "research/benchmarks/cross_context_v1/heldout.json"}
LABELS = {"EXP-0024": ROOT / "research/experiments/EXP-0024/labels.json",
          "EXP-0034": ROOT / "research/experiments/EXP-0034/labels.json"}
LINKERS: dict[str, tuple[Callable[..., Any], Callable[..., dict[str, Any]]]] = {
    "v1": (linker_v1.link, packet02.compile_message),
    "v2": (linker_v2.link, packet02_linker_v2.compile_message),
}


def load_groups() -> dict[str, list[tuple[dict[str, Any], list[dict[str, Any]], str]]]:
    """``group -> [(task, workspace, gold source)]``; gold source is ``labels`` or ``authors``."""
    groups: dict[str, list[tuple[dict[str, Any], list[dict[str, Any]], str]]] = {
        "EXP-0024 authors": [], "EXP-0034 authors": [], "EXP-0034 senders": []}
    for set_name, path in V1_SETS.items():
        for t in cc.load_tasks(path):
            groups["EXP-0024 authors"].append((t, t["workspace"], "labels" if set_name == "heldout" else "authors"))
    for set_name in ("dev", "heldout"):
        tasks = cc.load_tasks(e34.TASKS[set_name])
        senders, _writers = e34.load_material(e34.OUT, tasks)
        for t in tasks:
            gold = "labels" if set_name == "heldout" else "authors"
            groups["EXP-0034 authors"].append((t, t["workspace"], gold))
            if senders.get(t["id"]) is None:
                raise LookupError(f"{t['id']}: no accepted sender workspace")
            groups["EXP-0034 senders"].append((t, senders[t["id"]], ""))
    return groups


def entries_of(link: Callable[..., Any], task: dict[str, Any], workspace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unit = Unit(workspace)
    return [{"kind": e.kind, "text": e.text, "span": [e.start, e.end], "candidates": [c[1] for c in e.candidates]}
            for e in link(task["message"], [unit.concepts[k] for k in unit.keys()])]


def task_row(task: dict[str, Any], workspace: list[dict[str, Any]], name: str) -> dict[str, Any]:
    _link, compile_ = LINKERS[name]
    doc = compile_(task["message"], Unit(workspace))
    text = packet02.render_markdown(doc)
    return {"task": task["id"], "chars": len(text), "carried": len(runs.carried(task, text)),
            "concepts": len(doc["concepts"]), "primaries": len(doc["primary"]), "mentions": len(doc["mentions"]),
            "status": doc["status"]}


def measure() -> dict[str, Any]:
    labels = {k: json.loads(p.read_text(encoding="utf-8"))["labels"] for k, p in LABELS.items()}
    groups = load_groups()
    out: dict[str, Any] = {"bound": BOUND, "groups": {}, "wrong_links": {}}
    for g, items in groups.items():
        per = {name: [task_row(t, ws, name) for t, ws, _src in items] for name in LINKERS}
        tot = {name: {"tasks": len(rows), "chars": sum(r["chars"] for r in rows),
                      "carried": sum(r["carried"] for r in rows),
                      "concepts": sum(r["concepts"] for r in rows), "mentions": sum(r["mentions"] for r in rows)}
               for name, rows in per.items()}
        ratio = tot["v2"]["chars"] / tot["v1"]["chars"]
        out["groups"][g] = {"totals": tot, "size_ratio": round(ratio, 4),
                            "within_bound": ratio <= BOUND + an.EPS,
                            "carried_rises": tot["v2"]["carried"] > tot["v1"]["carried"],
                            "per_task": per}
    detail = {name: {} for name in LINKERS}
    per_task_wrong: dict[str, dict[str, int]] = {}
    for g, key in (("EXP-0024 authors", "EXP-0024"), ("EXP-0034 authors", "EXP-0034")):
        for t, ws, src in groups[g]:
            gold = rep.gold_from_labels(t, labels[key])[0] if src == "labels" else rep.gold_from_authors(t)[0]
            for name, (link, _c) in LINKERS.items():
                d = an.linker_detail(entries_of(link, t, ws), gold)
                for k, v in d.items():
                    detail[name][k] = detail[name].get(k, 0) + v
                per_task_wrong.setdefault(t["id"], {})[name] = d["wrong_links"]
    out["wrong_links"] = {"detail": detail, "per_task": per_task_wrong,
                          "no_more_than_v1": detail["v2"]["wrong_links"] <= detail["v1"]["wrong_links"]}
    out["better_on_development_data"] = (all(x["within_bound"] and x["carried_rises"] for x in out["groups"].values())
                                         and out["wrong_links"]["no_more_than_v1"])
    return out


def summary_lines(result: dict[str, Any]) -> list[str]:
    lines = []
    for g, x in result["groups"].items():
        t1, t2 = x["totals"]["v1"], x["totals"]["v2"]
        lines.append(f"{g}: carried v1 {t1['carried']} v2 {t2['carried']}; chars v1 {t1['chars']} v2 {t2['chars']} "
                     f"(x{x['size_ratio']}, within bound {x['within_bound']}); concepts v1 {t1['concepts']} "
                     f"v2 {t2['concepts']}; mentions v1 {t1['mentions']} v2 {t2['mentions']}")
    d = result["wrong_links"]["detail"]
    for name in LINKERS:
        lines.append(f"labelled tasks, {name}: " + ", ".join(f"{k} {v}" for k, v in d[name].items()))
    lines.append(f"better on development data: {result['better_on_development_data']}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    result = measure()
    for line in summary_lines(result):
        print(line)
    if a.out:
        a.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
