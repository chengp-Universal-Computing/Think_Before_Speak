"""EXP-0036: alternative renderings of the same closure, measured deterministically (ADR-0005 §6).

ADR-0005 §6 asks, before any receiver test, for each rendering of the same closure: the
characters and estimated tokens a receiver reads, and whether every required value survives. This
script measures the renderings that exist for ``tbs.packet/0.2`` packets today (ADR-0005 Review,
§6):

- ``md``: ``tbs.packet02.render_markdown(doc)``, the 0.2 markdown, the **control** (EXP-0024's
  arms 3 and 3L);
- ``md_inline1`` and ``md_inline2``: the same with in-text references inlined to depth 1 and 2;
- ``json``: ``tbs.canonical.canonical_json(doc)``, the authoritative form.

The compact and values-only renderings do not exist for 0.2 packets, so they are not measured;
each would be new code and enter the candidate pool with ``md`` as its control (ADR-0005 §4).

Data: the frozen EXP-0024 task sets (``research/benchmarks/cross_context_v1/dev.json`` and
``heldout.json``), and the packets of arms 3 (the author's primaries) and 3L (linker v1), built
by the frozen ``exp_0024_runs.packet_for``. No model calls. "Survives" means: the set of required
checks whose patterns match the rendering (``exp_0024_runs.carried``) equals the control's, and
no derived check's inputs are newly missing (``inputs_missing``). Tokens are estimated as
characters / 4, EXP-0024's estimate.

    python3 -m research.experiments.exp_0036_renderings [--json OUT]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_runs as runs
from tbs import packet02
from tbs.canonical import canonical_json

ROOT = Path(__file__).resolve().parent.parent.parent
TASK_FILES = (ROOT / "research/benchmarks/cross_context_v1/dev.json",
              ROOT / "research/benchmarks/cross_context_v1/heldout.json")
ARMS = ("3", "3L")
CONTROL = "md"
RENDERINGS: dict[str, Callable[[dict[str, Any]], str]] = {
    "md": lambda doc: packet02.render_markdown(doc),
    "md_inline1": lambda doc: packet02.render_markdown(doc, inline_depth=1),
    "md_inline2": lambda doc: packet02.render_markdown(doc, inline_depth=2),
    "json": lambda doc: canonical_json(doc).decode("utf-8"),
}


_RELATION = re.compile(r"^- (?:depends_on|part_of|refines|conflicts_with|example_of|measured_by|related_to) -> `")


def line_class(line: str) -> str:
    """The kind of a line of the 0.2 markdown rendering (for the composition estimate)."""
    if line.startswith("# TBS Packet:"):
        return "intent"
    if line.startswith(("- status:", "- hash:")):
        return "packet_meta"
    if line.startswith("### "):
        return "concept_heading"
    if line.startswith("#"):
        return "section_heading"
    if line.startswith("- also called:"):
        return "aliases"
    if _RELATION.match(line):
        return "relations"
    if line.startswith("- "):
        return "other_list"
    return "blank" if not line.strip() else "text"


# The lines a values-only view would keep: concept names (the heading without its id and kind),
# definitions and other text, and list lines that are not aliases or relations.
_HEADING_META = re.compile(r" `[^`]+` · .*$")


def values_view(md: str) -> str:
    """An ESTIMATE of a values-only rendering, cut from the markdown; not a rendering candidate."""
    keep = []
    for line in md.splitlines():
        c = line_class(line)
        if c == "concept_heading":
            keep.append(_HEADING_META.sub("", line))
        elif c in ("text", "other_list", "section_heading"):
            keep.append(line)
    return "\n".join(keep)


def composition(md: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for line in md.splitlines():
        c = line_class(line)
        out[c] = out.get(c, 0) + len(line) + 1
    return out


def measure(task: dict[str, Any], arm: str) -> dict[str, Any]:
    doc = runs.packet_for(task, arm)
    out: dict[str, Any] = {"task": task["id"], "arm": arm, "concepts": len(doc.get("concepts", [])),
                           "required": sum(1 for c in task["checks"] if c["kind"] == "required"),
                           "renderings": {}}
    for name, render in RENDERINGS.items():
        text = render(doc)
        out["renderings"][name] = {
            "chars": len(text), "words": len(text.split()), "est_tokens": round(len(text) / 4),
            "carried": runs.carried(task, text), "inputs_missing": runs.inputs_missing(task, text),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}
    ctrl = out["renderings"][CONTROL]
    for name, r in out["renderings"].items():
        # Survives = no loss against the control. A first run (session 42) used set equality; the
        # one difference it found was an extra match (H02:k6's "35" inside a sha256 hash string in
        # the JSON), so extras are now reported apart instead of counting as a loss.
        r["survives"] = (set(ctrl["carried"]) <= set(r["carried"])
                         and set(r["inputs_missing"]) <= set(ctrl["inputs_missing"]))
        r["extra"] = sorted(set(r["carried"]) - set(ctrl["carried"]))
        r["vs_control_chars"] = round(r["chars"] / ctrl["chars"], 4) if ctrl["chars"] else None
    md = RENDERINGS[CONTROL](doc)
    vv = values_view(md)
    out["composition"] = composition(md)
    out["values_view"] = {"chars": len(vv), "vs_control_chars": round(len(vv) / len(md), 4),
                          "carried": runs.carried(task, vv), "inputs_missing": runs.inputs_missing(task, vv)}
    out["values_view"]["survives"] = (set(ctrl["carried"]) <= set(out["values_view"]["carried"])
                                      and set(out["values_view"]["inputs_missing"]) <= set(ctrl["inputs_missing"]))
    return out


def run() -> dict[str, Any]:
    rows = []
    files = {}
    for f in TASK_FILES:
        files[str(f.relative_to(ROOT))] = hashlib.sha256(f.read_bytes()).hexdigest()
        for t in cc.load_tasks(f):
            for arm in ARMS:
                rows.append(measure(t, arm))
    summary: dict[str, Any] = {}
    for arm in ARMS:
        arm_rows = [r for r in rows if r["arm"] == arm]
        s = {}
        for name in RENDERINGS:
            chars = sum(r["renderings"][name]["chars"] for r in arm_rows)
            s[name] = {"chars": chars, "est_tokens": round(chars / 4),
                       "vs_control_chars": round(chars / sum(r["renderings"][CONTROL]["chars"] for r in arm_rows), 4),
                       "tasks_where_values_survive": sum(r["renderings"][name]["survives"] for r in arm_rows),
                       "extra": [f"{r['task']}:{k}" for r in arm_rows for k in r["renderings"][name]["extra"]],
                       "tasks": len(arm_rows),
                       "differs_from_control": sum(r["renderings"][name]["sha256"] != r["renderings"][CONTROL]["sha256"]
                                                   for r in arm_rows)}
        comp: dict[str, int] = {}
        for r in arm_rows:
            for k, v in r["composition"].items():
                comp[k] = comp.get(k, 0) + v
        md_chars = sum(r["renderings"][CONTROL]["chars"] for r in arm_rows)
        s["composition_share"] = {k: round(v / md_chars, 4) for k, v in sorted(comp.items(), key=lambda kv: -kv[1])}
        vv_chars = sum(r["values_view"]["chars"] for r in arm_rows)
        s["values_view_estimate"] = {"chars": vv_chars, "vs_control_chars": round(vv_chars / md_chars, 4),
                                     "tasks_where_values_survive": sum(r["values_view"]["survives"] for r in arm_rows),
                                     "tasks": len(arm_rows)}
        summary[arm] = s
    return {"schema": "tbs.exp-0036-renderings/0.1", "task_files": files, "control": CONTROL,
            "summary": summary, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    rep = run()
    for f, h in rep["task_files"].items():
        print(f"{f} {h[:12]}")
    for arm, s in rep["summary"].items():
        for name, v in s.items():
            if name not in RENDERINGS:
                continue
            print(f"arm {arm:<2} {name:<10} chars {v['chars']:>6} est_tokens {v['est_tokens']:>5} "
                  f"x{v['vs_control_chars']:.3f}  values survive {v['tasks_where_values_survive']}/{v['tasks']}  "
                  f"differs from control {v['differs_from_control']}/{v['tasks']}  "
                  f"extra matches {', '.join(v['extra']) or 'none'}")
        comp = ", ".join(f"{k} {v:.3f}" for k, v in s["composition_share"].items())
        print(f"arm {arm:<2} md composition (share of characters): {comp}")
        ve = s["values_view_estimate"]
        print(f"arm {arm:<2} values-only ESTIMATE (cut from md): chars {ve['chars']} x{ve['vs_control_chars']:.3f}  "
              f"values survive {ve['tasks_where_values_survive']}/{ve['tasks']}")
    if a.json:
        a.json.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
