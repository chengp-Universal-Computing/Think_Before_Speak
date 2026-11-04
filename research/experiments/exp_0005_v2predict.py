"""EXP-0005 v2 predictions: run all four elicitors over the v2 texts (before labels are read).

    python3 -m research.experiments.exp_0005_v2predict

Writes research/experiments/EXP-0005/v2/<system>.json. Model systems make one
`claude -p` call per text (at most 2 attempts), 4 in parallel.
"""

from __future__ import annotations

import sys
from pathlib import Path

from research.benchmarks import elicitation_v2_bench as eb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/experiments/EXP-0005/v2"
SYSTEMS = (("det_v1", None), ("det_v0", None), ("model", "haiku"), ("model", "opus"))


def main() -> int:
    worst = 0
    for elicitor, model in SYSTEMS:
        name = f"model_{model}" if model else elicitor
        args = ["predict", "--elicitor", elicitor, "--texts", str(eb.TEXTS), "--jobs", "4",
                "--out", str(OUT / f"{name}.json")] + (["--model", model] if model else [])
        rc = eb.main(args)
        print(f"{name} exit={rc}", file=sys.stderr, flush=True)
        worst = max(worst, rc)
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
