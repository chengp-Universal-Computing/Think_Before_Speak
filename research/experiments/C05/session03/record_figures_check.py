"""Session 3: print the figures in EXP-0051's committed result files that the Reviewers compared with the reports.

Read only. Walks research/experiments/EXP-0051/sigkill.json and sandbox_probe.json and prints every
scalar whose key mentions a time, a duration, tokens, usage or cost, with its JSON path.

    python3 research/experiments/C05/session03/record_figures_check.py > research/experiments/C05/session03/record_figures_check.out 2>&1
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
KEY = re.compile(r"(^|_)(at|start|started|end|ended|finished|begin|active|paused|wall|seconds|tokens|usage|cost|usd|model_usage)", re.I)


def walk(node, path, out, depth=0):
    if depth > 6:
        return
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}"
            if isinstance(v, (dict, list)):
                walk(v, p, out, depth + 1)
            elif KEY.search(str(k)):
                out.append((p, v))
    elif isinstance(node, list):
        for i, v in enumerate(node[:40]):
            walk(v, f"{path}[{i}]", out, depth + 1)


for name in ("sigkill.json", "sandbox_probe.json"):
    f = ROOT / "research/experiments/EXP-0051" / name
    data = json.loads(f.read_text())
    print("==", f.relative_to(ROOT), "top-level keys:", list(data)[:30] if isinstance(data, dict) else type(data).__name__)
    out = []
    walk(data, "$", out)
    for p, v in out[:80]:
        print("  ", p, "=", repr(v)[:120])
