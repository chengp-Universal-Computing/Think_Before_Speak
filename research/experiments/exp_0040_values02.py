"""EXP-0040: the values-only 0.2 rendering, version 0.2, measured as EXP-0039 measured 0.1.

``tbs.candidates.render02_values_0_2.render_values`` (pool ``render02_values_0_2``, frozen before
this driver first ran) against version 0.1 (``tbs.candidates.render02_values``, its control) and
the 0.2 markdown rendering ``md`` (``tbs.packet02.render_markdown``), on EXP-0039's 62 packets
of both frozen task sets (``exp_0039_renderings.packets``: v1 arms 3 and 3L, v2 arms 3, 3L and
3S).

Measured per packet and rendering as EXP-0039 measures it (``exp_0039_renderings``):
characters, estimated tokens (characters / 4), the characters of the whole G0 receiver prompt,
the required checks whose patterns match and the derived checks with an input missing, and
"survives" (no required check the control ``md`` carries is lost and no derived check's inputs
are newly missing). Added: REV-0003's F4 measure (``unlabelled``: Clarify and Left out lines
that name a carried concept of the packet's own by an id that no heading shows, counted as
``exp_0039_rev_repro.unlabelled_ids_on_data`` counts them for 0.1), the headings that show a
label, and whether 0.2's text equals 0.1's once heading labels are removed. No model calls.

    python3 -m research.experiments.exp_0040_values02 [--json OUT]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0039_renderings as e39
from tbs import packet02
from tbs.candidates.render02_values import render_values as render_01
from tbs.candidates.render02_values_0_2 import render_values as render_02
from tbs.resolver import qualified

ROOT = Path(__file__).resolve().parent.parent.parent
CONTROL = "md"
RENDERINGS: dict[str, Callable[[dict[str, Any]], str]] = {
    "md": lambda doc: packet02.render_markdown(doc),
    "values01": lambda doc: render_01(doc),
    "values02": lambda doc: render_02(doc),
}
FILES = ("tbs/packet02.py", "tbs/candidates/render02_values.py", "tbs/candidates/render02_values_0_2.py",
         "research/experiments/exp_0039_renderings.py")
HEADING_LABEL = re.compile(r"^### .* `([^`]+)`$", re.M)
TRAILING_LABEL = re.compile(r" `[^`]*`\Z")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unlabelled(doc: dict[str, Any], text: str) -> int:
    """REV-0003 F4's count for one packet and rendering (the rule of exp_0039_rev_repro)."""
    labels = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
    shown = set(HEADING_LABEL.findall(text))
    hits = 0
    section = ""
    for line in text.split("\n"):
        if line.startswith("## "):
            section = line
        elif section in ("## Clarify before acting", "## Left out") and line.startswith("- "):
            named = set(re.findall(r"`([^`@]+)(?:@[^`]*)?`", line)) | set(re.findall(r"^- \[([^\]]+)\]", line))
            if (named & labels) - shown:
                hits += 1
    return hits


def unlabel(text: str) -> str:
    return "\n".join(TRAILING_LABEL.sub("", ln) if ln.startswith("### ") else ln for ln in text.split("\n"))


def measure(set_name: str, task: dict[str, Any], arm: str, doc: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"set": set_name, "task": task["id"], "arm": arm, "status": doc["status"],
                           "concepts": len(doc["concepts"]), "renderings": {}}
    texts = {name: render(doc) for name, render in RENDERINGS.items()}
    for name, text in texts.items():
        out["renderings"][name] = {
            "chars": len(text), "est_tokens": round(len(text) / 4),
            "prompt_chars": e39.prompt_chars(set_name, task, arm, text),
            "carried": runs.carried(task, text), "inputs_missing": runs.inputs_missing(task, text),
            "unlabelled": unlabelled(doc, text) if name != CONTROL else 0,
            "labelled_headings": len(HEADING_LABEL.findall(text)),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}
    ctrl = out["renderings"][CONTROL]
    for r in out["renderings"].values():
        r["survives"] = (set(ctrl["carried"]) <= set(r["carried"])
                         and set(r["inputs_missing"]) <= set(ctrl["inputs_missing"]))
        r["lost"] = sorted(set(ctrl["carried"]) - set(r["carried"]))
        r["vs_control_chars"] = round(r["chars"] / ctrl["chars"], 4)
        r["vs_control_prompt_chars"] = round(r["prompt_chars"] / ctrl["prompt_chars"], 4)
    out["v02_equals_v01_apart_from_labels"] = unlabel(texts["values02"]) == unlabel(texts["values01"])
    out["v02_vs_v01_chars"] = round(len(texts["values02"]) / len(texts["values01"]), 4)
    return out


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    s: dict[str, Any] = {"packets": len(rows)}
    ctrl_chars = sum(r["renderings"][CONTROL]["chars"] for r in rows)
    ctrl_prompt = sum(r["renderings"][CONTROL]["prompt_chars"] for r in rows)
    for name in RENDERINGS:
        rs = [r["renderings"][name] for r in rows]
        chars = sum(x["chars"] for x in rs)
        prompt = sum(x["prompt_chars"] for x in rs)
        s[name] = {"chars": chars, "est_tokens": round(chars / 4),
                   "vs_control_chars": round(chars / ctrl_chars, 4),
                   "min_ratio": min(x["vs_control_chars"] for x in rs),
                   "max_ratio": max(x["vs_control_chars"] for x in rs),
                   "prompt_chars": prompt, "vs_control_prompt_chars": round(prompt / ctrl_prompt, 4),
                   "survive": sum(x["survives"] for x in rs),
                   "lost": [f"{r['task']}:{r['arm']}:{k}" for r in rows for k in r["renderings"][name]["lost"]],
                   "unlabelled_lines": sum(x["unlabelled"] for x in rs),
                   "packets_with_unlabelled": sum(x["unlabelled"] > 0 for x in rs),
                   "labelled_headings": sum(x["labelled_headings"] for x in rs)}
    s["v02_equals_v01_apart_from_labels"] = sum(r["v02_equals_v01_apart_from_labels"] for r in rows)
    v1 = sum(r["renderings"]["values01"]["chars"] for r in rows)
    s["v02_vs_v01_chars"] = round(s["values02"]["chars"] / v1, 4)
    return s


def run() -> dict[str, Any]:
    rows = [measure(set_name, t, arm, doc) for set_name in e39.SETS for t, arm, doc in e39.packets(set_name)]
    summary: dict[str, Any] = {}
    for set_name in e39.SETS:
        for arm in e39.ARMS[set_name]:
            sub = [r for r in rows if r["set"] == set_name and r["arm"] == arm]
            if sub:
                summary[f"{set_name}/{arm}"] = summarise(sub)
        summary[f"{set_name}/all"] = summarise([r for r in rows if r["set"] == set_name])
    summary["all"] = summarise(rows)
    task_files = {str(f.relative_to(ROOT)): sha256(f) for fs in e39.SETS.values() for f in fs}
    return {"schema": "tbs.exp-0040-values02/0.1", "control": CONTROL,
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
            print(f"{key:<8} {name:<9} packets {s['packets']:>2}  chars {v['chars']:>6}  est_tokens {v['est_tokens']:>5}  "
                  f"x{v['vs_control_chars']:.3f} (per packet {v['min_ratio']:.3f} to {v['max_ratio']:.3f})  "
                  f"prompt x{v['vs_control_prompt_chars']:.3f}  survive {v['survive']}/{s['packets']}  "
                  f"lost {', '.join(v['lost']) or 'none'}  unlabelled lines {v['unlabelled_lines']} "
                  f"in {v['packets_with_unlabelled']} packets  labelled headings {v['labelled_headings']}")
        print(f"{key:<8} values02 equals values01 apart from heading labels on "
              f"{s['v02_equals_v01_apart_from_labels']}/{s['packets']}; values02 x{s['v02_vs_v01_chars']:.3f} of values01")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
