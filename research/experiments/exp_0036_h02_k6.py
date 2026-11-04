"""EXP-0036: why canonical JSON carries H02:k6 and the 0.2 markdown does not (arms 3 and 3L).

Prints k6's patterns, the JSON match with its surrounding text and the JSON path of the string that
holds it, and whether that string appears in the markdown. Frozen data only; no model calls.

    python3 -m research.experiments.exp_0036_h02_k6
"""

from __future__ import annotations

import re
import sys
from typing import Any

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_runs as runs
from research.experiments.exp_0036_renderings import ROOT
from tbs import packet02


def strings(value: Any, path: str = "") -> list[tuple[str, str]]:
    if isinstance(value, str):
        return [(path, value)]
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in strings(v, f"{path}.{k}")]
    if isinstance(value, list):
        return [x for i, v in enumerate(value) for x in strings(v, f"{path}[{i}]")]
    return []


def main() -> int:
    task = next(t for t in cc.load_tasks(ROOT / "research/benchmarks/cross_context_v1/heldout.json") if t["id"] == "H02")
    check = next(c for c in task["checks"] if c["id"] == "k6")
    print("k6", check["kind"], check.get("tags"), "item", check.get("item"))
    for p in check["any_of"]:
        print("  pattern", p)
    for arm in ("3", "3L"):
        doc = runs.packet_for(task, arm)
        md = packet02.render_markdown(doc)
        print(f"arm {arm}: markdown match {bool(runs.first_match(check['any_of'], md))}")
        for path, s in strings(doc):
            for p in check["any_of"]:
                m = re.search(p, s, re.I)
                if m:
                    lo, hi = max(0, m.start() - 60), min(len(s), m.end() + 60)
                    print(f"  json {path}: ...{s[lo:hi]!r}... (pattern {p!r}; string in markdown: {s in md})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
