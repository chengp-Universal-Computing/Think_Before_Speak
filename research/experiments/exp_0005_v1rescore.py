"""EXP-0005 secondary analysis: run every elicitor over the v1 dev and holdout texts.

    python3 -m research.experiments.exp_0005_v1rescore            # predict (model calls)
    python3 -m research.experiments.exp_0005_v1rescore --score    # score saved predictions only

Predictions go to research/experiments/EXP-0005/v1rescore/<dataset>/<system>.json and are
scored against the v1 gold with the v2 lenient matcher.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from research.benchmarks import elicitation_v2_bench as eb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/experiments/EXP-0005/v1rescore"
DATASETS = ("elicitation_v1", "elicitation_holdout_v1")
SYSTEMS = (("det_v1", None), ("det_v0", None), ("model", "haiku"), ("model", "opus"))


def name(elicitor: str, model: str | None) -> str:
    return f"model_{model}" if elicitor == "model" else elicitor


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", action="store_true", help="only score saved predictions")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    for ds in DATASETS:
        data = ROOT / "research/benchmarks/data" / f"{ds}.jsonl"
        files = []
        for elicitor, model in SYSTEMS:
            out = OUT / ds / f"{name(elicitor, model)}.json"
            files.append(out)
            if not a.score:
                args = ["predict", "--elicitor", elicitor, "--texts", str(data), "--out", str(out),
                        "--jobs", str(a.jobs)] + (["--model", model] if model else [])
                rc = eb.main(args)
                print(f"{ds} {name(elicitor, model)} exit={rc}", file=sys.stderr, flush=True)
        rc = eb.main(["score", "--gold", str(data), "--out", str(OUT / ds / "scores.json"), *map(str, files)])
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
