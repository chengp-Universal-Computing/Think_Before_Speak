"""EXP-0001: compare control elicitor v0 with v1 on the dev and holdout sets.

    python3 -m research.experiments.exp_0001_compare
"""
import json
from pathlib import Path

from research.benchmarks.elicitation_bench import load, score
from tbs.controls import elicitation_v0 as v0
from tbs.elicitation import elicit as v1

DATA = Path(__file__).resolve().parents[1] / "benchmarks" / "data"
KEYS = ("items", "tp", "fp", "fn", "precision", "recall", "f1", "readiness_accuracy")


def main() -> dict:
    out = {}
    for name in ("elicitation_v1", "elicitation_holdout_v1"):
        items = load(DATA / f"{name}.jsonl")
        for label, fn in (("v0_control", v0.elicit), ("v1", v1)):
            s = score(items, fn)
            out[f"{name}/{label}"] = {k: s[k] for k in KEYS}
            out[f"{name}/{label}/errors"] = [i for i in s["per_item"] if i["fp"] or i["fn"]]
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
