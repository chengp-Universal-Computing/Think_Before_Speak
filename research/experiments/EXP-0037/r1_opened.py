"""EXP-0037 third review, R1: which tree files does each case's run open that its sources do not show?

    python3 research/experiments/EXP-0037/r1_opened.py [NAME ...]

Runs each selected case once with the harness (``research.reproduce.run_case``, which records the
files the driver's Python processes open or import, R1) and prints, per case: its status, how many
tree files the run opened, how many of them ``inputs()`` (the sources) also lists, and the opened
files the sources do not show, grouped by folder. Then it prints what ``uncommitted()`` reports
with and without the run-time files. Cases that need local transcripts or are not reproducible are
not run. Like the harness, it must run on a tree nobody edits meanwhile.
"""

from __future__ import annotations

import collections
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from research import reproduce as rp  # noqa: E402


def main(names: list[str]) -> int:
    cases = rp.select(names)
    memo: dict[str, set[str]] = {}
    opened: dict[str, tuple[str, ...]] = {}
    total_hidden: set[str] = set()
    for case in cases:
        res = rp.run_case(case)
        if res.opened is None:
            print(f"{case.name:<22} {res.status:<23} no record")
            continue
        opened[case.name] = res.opened
        static = set(rp.inputs(case, rp.ROOT, memo))
        hidden = sorted(set(res.opened) - static)
        total_hidden.update(hidden)
        folders = collections.Counter(str(Path(p).parent) for p in hidden)
        print(f"{case.name:<22} {res.status:<6} opened {len(res.opened):>3}, also in inputs() "
              f"{len(set(res.opened) & static):>3}, not shown by the sources {len(hidden):>3}")
        for folder, n in sorted(folders.items()):
            print(f"{'':<24}{n:>3} in {folder}/")
    print(f"runs recorded: {len(opened)}; tree files opened in all: "
          f"{len({p for files in opened.values() for p in files})}; not shown by the sources: {len(total_hidden)}")
    print(f"uncommitted, sources only: {rp.uncommitted(cases)}")
    print(f"uncommitted, with run-time files: {rp.uncommitted(cases, opened=opened)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
