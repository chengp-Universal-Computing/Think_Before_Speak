"""``python3 -m research.review check [--git] [RECORD ...]``: validate review records."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from research import review


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate tbs.review/0.1 records (ADR-0005 section 2).")
    ap.add_argument("command", choices=["check"])
    ap.add_argument("records", nargs="*", type=Path, help="default: research/review/records/REV-*.json")
    ap.add_argument("--git", action="store_true", help="also verify the commits named by committed batches")
    a = ap.parse_args(argv)
    paths = a.records or review.record_paths()
    probe = review.git_probe(review.ROOT) if a.git else None
    bad = 0
    for p in paths:
        try:
            rec = review.load(p)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            print(f"{Path(p).name}: not a readable JSON record ({type(exc).__name__})")
            bad += 1
            continue
        found = review.problems(rec, review.ROOT, name=Path(p).stem, git=probe)
        for line in found:
            print(f"{Path(p).name}: {line}")
        bad += len(found)
    print(f"{'FAIL' if bad else 'ok'}: {len(paths)} records, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
