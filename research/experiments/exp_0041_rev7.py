"""EXP-0041: REV-0007's committed batch on values 0.2, scored by version 3 of the batch scorer and
cross-checked against version 2's own code (runner session 48).

    python3 -m research.experiments.exp_0041_rev7 [--json research/experiments/EXP-0041/rev7.json]

Scores ``research/review/batches/REV-0007-render02-values-0.2.json`` with
``research.review.render_batch_v3`` (the result file of record is
``research/review/batches/REV-0007-result.json``), then runs version 2's frozen ``score_item``
on each item by itself, catching what it raises, and compares the rows apart from the measured
seconds. On the items where version 2 raises (in the control), the candidate's misses and leaks
are counted again with version 2's ``kept``. The JSON written with ``--json`` holds no times or
seconds, so it reproduces byte for byte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from research.review import render_batch as v2
from research.review import render_batch_v3 as v3

ROOT = Path(__file__).resolve().parent.parent.parent
BATCH = ROOT / "research" / "review" / "batches" / "REV-0007-render02-values-0.2.json"
RENDER = "tbs.candidates.render02_values_0_2:render_values"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stable(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k != "seconds"}


def run(batch_path: Path = BATCH, render_spec: str = RENDER) -> dict[str, Any]:
    res = v3.score(batch_path, render_spec)
    render = v3.load_render(render_spec)
    items = json.loads(batch_path.read_bytes().decode("utf-8"))["items"]
    v3_rows = {r["id"]: r for r in res["items"]}
    ran, equal, raised = [], [], []
    rescored = {"misses": 0, "leaks": 0}
    for it in items:
        try:
            row2 = v2.score_item(it, render)
        except Exception as e:  # noqa: BLE001 - recorded, then the candidate is scored with v2's kept
            raised.append({"id": it.get("id"), "error": type(e).__name__})
            doc, packages = v2.build_item(it)
            text = render(doc, packages)
            rescored["misses"] += sum(1 for k in it.get("keep", []) if not v2.kept(text, k))
            rescored["leaks"] += sum(1 for d in it.get("drop", []) if d in text)
            continue
        ran.append(it.get("id"))
        if stable(row2) == stable(v3_rows[it.get("id")]):
            equal.append(it.get("id"))
    return {
        "schema": "tbs.exp-0041/0.1",
        "batch": {"file": str(batch_path.relative_to(ROOT)), "sha256": sha(batch_path)},
        "candidate": res["candidate"],
        "scorer": res["scorer"],
        "scorer_v2": {"file": "research/review/render_batch.py", "sha256": sha(ROOT / "research/review/render_batch.py")},
        "outcome": res["outcome"],
        "summary": res["summary"],
        "rows": [stable(r) for r in res["items"]],
        "v2_crosscheck": {"ran": len(ran), "equal_rows": len(equal), "unequal": sorted(set(ran) - set(equal)),
                          "raised": raised, "rescored_with_v2_kept": rescored},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    out = run()
    s, x = out["summary"], out["v2_crosscheck"]
    print(f"v3: {out['outcome']}; {s['valid']} of {s['items']} items valid; keep {s['keep']}, drop {s['drop']}; "
          f"misses {s['misses']}, leaks {s['leaks']}, faults {len(s['faults'])}; "
          f"control errors {', '.join(s['control_errors']) or 'none'}")
    print(f"v2 score_item ran on {x['ran']} items, rows equal to v3's on {x['equal_rows']}; "
          f"raised on {', '.join(r['id'] + ' (' + r['error'] + ')' for r in x['raised']) or 'none'}; "
          f"on those, misses {x['rescored_with_v2_kept']['misses']} and leaks {x['rescored_with_v2_kept']['leaks']} "
          f"by v2's kept")
    print(f"batch {out['batch']['sha256'][:12]}, candidate {out['candidate']['sha256'][:12]}, "
          f"scorer v3 {out['scorer']['sha256'][:12]}, v2 {out['scorer_v2']['sha256'][:12]}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
