"""cross_context_v2 tasks (ADR-0005 §5): v1's task format and checker, held to v1's realised sizes.

The primary checker stays ``research/benchmarks/cross_context.py`` v1, frozen and unchanged. This
module only narrows the task spec it validates against, through v1's own ``validate_task(task,
spec)``. EXP-0024's tasks had 1,849 to 2,074 context words and 5 defined referents with 1 or 2
gaps, while v1's spec allows 1,800 to 2,600 words and 4 to 6 defined referents. Q1's token rule
passed by 0.018 (0.482 against 0.5), and that ratio depends on task size, so v2 keeps v1's sizes
(ADR-0005 Review, item 3). Everything else is v1's spec.

    python3 -m research.benchmarks.cross_context_v2 --tasks FILE --check

Prints a JSON report and exits 0 when every task is accepted, 2 otherwise (as v1's ``--check``).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as v1

V2_SPEC: dict[str, Any] = dict(v1.SPEC, context_words=(1800, 2100), defined=(5, 5))


def validate_task(task: dict[str, Any]) -> list[str]:
    return v1.validate_task(task, V2_SPEC)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--check", action="store_true", help="validate the task file (no model calls)")
    a = ap.parse_args(argv)
    tasks = v1.load_tasks(a.tasks)
    issues = [i for t in tasks for i in validate_task(t)]
    ids = [t.get("id") for t in tasks]
    if len(set(ids)) != len(ids):
        issues.append("duplicate task ids")
    print(json.dumps({"tasks": len(tasks), "ok": not issues, "issues": issues,
                      "spec": {k: list(v) if isinstance(v, tuple) else v for k, v in V2_SPEC.items()},
                      "stats": {t.get("id", "?"): v1.task_stats(t) for t in tasks}}, indent=1))
    return 0 if not issues else 2


if __name__ == "__main__":
    raise SystemExit(main())
