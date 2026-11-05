"""EXP-0039: the compact and values-only 0.2 renderings, measured deterministically (ADR-0005 §6).

Two new rendering candidates (runner session 46), frozen before this driver first ran:

- ``values``: ``tbs.candidates.render02_values.render_values`` (pool ``render02_values_0_1``);
- ``compact``: ``tbs.candidates.render02_compact.render_compact`` (pool ``render02_compact_0_1``);

each against the control ``md``, ``tbs.packet02.render_markdown`` (EXP-0024's arms 3 and 3L,
EXP-0034's 3, 3L and 3S). EXP-0036 measured the existing renderings on EXP-0024's tasks only;
this driver measures the new ones on both frozen task sets (ADR-0005 §6, "on both frozen task
sets"):

- ``v1``: ``research/benchmarks/cross_context_v1/{dev,heldout}.json`` (EXP-0024, 10 tasks), arms
  3 and 3L, built by the frozen ``exp_0024_runs.packet_for``;
- ``v2``: ``research/benchmarks/cross_context_v2/{dev,heldout}.json`` (EXP-0034, 14 tasks), arms
  3 and 3L as above and arm 3S (``exp_0034.packet_3s`` over the accepted sender workspace,
  rebuilt by ``exp_0034.load_material`` and checked against its recorded sha256).

Measured per packet and rendering: characters, words, estimated tokens (characters / 4,
EXP-0024's estimate), the required checks whose patterns match (``exp_0024_runs.carried``), the
derived checks with an input missing (``inputs_missing``), and the characters of the whole G0
receiver prompt with that rendering as the material (``exp_0024.build_prompt``, or
``exp_0034.build_prompt`` for v2, which puts 3S in 3L's slot). "Survives" is EXP-0036's rule: no
required check the control carries is lost, and no derived check's inputs are newly missing;
extra matches are listed apart. For ``values`` the driver also reports whether the rendering
equals EXP-0036's estimate (``exp_0036_renderings.values_view`` of the control, plus the final
newline). No model calls; nothing is rescored.

    python3 -m research.experiments.exp_0039_renderings [--json OUT]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as e34
from research.experiments.exp_0036_renderings import values_view
from tbs import packet02
from tbs.candidates.render02_compact import render_compact
from tbs.candidates.render02_values import render_values

ROOT = Path(__file__).resolve().parent.parent.parent
SETS = {"v1": (ROOT / "research/benchmarks/cross_context_v1/dev.json",
               ROOT / "research/benchmarks/cross_context_v1/heldout.json"),
        "v2": (ROOT / "research/benchmarks/cross_context_v2/dev.json",
               ROOT / "research/benchmarks/cross_context_v2/heldout.json")}
ARMS = {"v1": ("3", "3L"), "v2": ("3", "3L", "3S")}
CONTROL = "md"
RENDERINGS: dict[str, Callable[[dict[str, Any]], str]] = {
    "md": lambda doc: packet02.render_markdown(doc),
    "compact": lambda doc: render_compact(doc),
    "values": lambda doc: render_values(doc),
}
FILES = ("tbs/packet02.py", "tbs/candidates/render02_compact.py", "tbs/candidates/render02_values.py",
         "research/experiments/exp_0036_renderings.py")
SENDERS_OUT = ROOT / "research/experiments/EXP-0034/runs"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prompt_chars(set_name: str, task: dict[str, Any], arm: str, text: str) -> int:
    if set_name == "v1":
        return len(part1.build_prompt(task, arm, "G0", text))
    return len(e34.build_prompt(task, arm, text))


def measure(set_name: str, task: dict[str, Any], arm: str, doc: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"set": set_name, "task": task["id"], "arm": arm, "status": doc["status"],
                           "concepts": len(doc["concepts"]), "renderings": {}}
    for name, render in RENDERINGS.items():
        text = render(doc)
        out["renderings"][name] = {
            "chars": len(text), "words": len(text.split()), "est_tokens": round(len(text) / 4),
            "prompt_chars": prompt_chars(set_name, task, arm, text),
            "carried": runs.carried(task, text), "inputs_missing": runs.inputs_missing(task, text),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}
    ctrl = out["renderings"][CONTROL]
    for r in out["renderings"].values():
        r["survives"] = (set(ctrl["carried"]) <= set(r["carried"])
                         and set(r["inputs_missing"]) <= set(ctrl["inputs_missing"]))
        r["lost"] = sorted(set(ctrl["carried"]) - set(r["carried"]))
        r["extra"] = sorted(set(r["carried"]) - set(ctrl["carried"]))
        r["vs_control_chars"] = round(r["chars"] / ctrl["chars"], 4)
        r["vs_control_prompt_chars"] = round(r["prompt_chars"] / ctrl["prompt_chars"], 4)
    md = RENDERINGS[CONTROL](doc)
    out["values_equals_exp_0036_estimate"] = RENDERINGS["values"](doc) == values_view(md) + "\n"
    return out


def packets(set_name: str) -> list[tuple[dict[str, Any], str, dict[str, Any]]]:
    out = []
    for f in SETS[set_name]:
        tasks = cc.load_tasks(f)
        senders = e34.load_material(SENDERS_OUT, tasks)[0] if set_name == "v2" else {}
        for t in tasks:
            for arm in ARMS[set_name]:
                if arm == "3S":
                    ws = senders.get(t["id"])
                    if ws:
                        out.append((t, arm, e34.packet_3s(t, ws)))
                else:
                    out.append((t, arm, runs.packet_for(t, arm)))
    return out


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    s: dict[str, Any] = {"packets": len(rows)}
    ctrl_chars = sum(r["renderings"][CONTROL]["chars"] for r in rows)
    ctrl_prompt = sum(r["renderings"][CONTROL]["prompt_chars"] for r in rows)
    for name in RENDERINGS:
        chars = sum(r["renderings"][name]["chars"] for r in rows)
        prompt = sum(r["renderings"][name]["prompt_chars"] for r in rows)
        ratios = [r["renderings"][name]["vs_control_chars"] for r in rows]
        s[name] = {"chars": chars, "est_tokens": round(chars / 4),
                   "vs_control_chars": round(chars / ctrl_chars, 4),
                   "min_ratio": min(ratios), "max_ratio": max(ratios),
                   "prompt_chars": prompt, "vs_control_prompt_chars": round(prompt / ctrl_prompt, 4),
                   "survive": sum(r["renderings"][name]["survives"] for r in rows),
                   "lost": [f"{r['task']}:{r['arm']}:{k}" for r in rows for k in r["renderings"][name]["lost"]],
                   "extra": [f"{r['task']}:{r['arm']}:{k}" for r in rows for k in r["renderings"][name]["extra"]]}
    s["values_equals_estimate"] = sum(r["values_equals_exp_0036_estimate"] for r in rows)
    return s


def run() -> dict[str, Any]:
    rows = [measure(set_name, t, arm, doc) for set_name in SETS for t, arm, doc in packets(set_name)]
    summary: dict[str, Any] = {}
    for set_name in SETS:
        for arm in ARMS[set_name]:
            sub = [r for r in rows if r["set"] == set_name and r["arm"] == arm]
            if sub:
                summary[f"{set_name}/{arm}"] = summarise(sub)
        summary[f"{set_name}/all"] = summarise([r for r in rows if r["set"] == set_name])
    summary["all"] = summarise(rows)
    task_files = {str(f.relative_to(ROOT)): sha256(f) for fs in SETS.values() for f in fs}
    return {"schema": "tbs.exp-0039-renderings/0.1", "control": CONTROL,
            "files": {rel: sha256(ROOT / rel) for rel in FILES}, "task_files": task_files,
            "summary": summary, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    rep = run()
    for rel, h in {**rep["files"], **rep["task_files"]}.items():
        print(f"{rel} {h[:12]}")
    for key, s in rep["summary"].items():
        for name in RENDERINGS:
            v = s[name]
            print(f"{key:<8} {name:<8} packets {s['packets']:>2}  chars {v['chars']:>6}  est_tokens {v['est_tokens']:>5}  "
                  f"x{v['vs_control_chars']:.3f} (per packet {v['min_ratio']:.3f} to {v['max_ratio']:.3f})  "
                  f"prompt x{v['vs_control_prompt_chars']:.3f}  survive {v['survive']}/{s['packets']}  "
                  f"lost {', '.join(v['lost']) or 'none'}  extra {', '.join(v['extra']) or 'none'}")
        print(f"{key:<8} values equals the EXP-0036 estimate on {s['values_equals_estimate']}/{s['packets']}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
