"""CLI: ``python3 -m research.reproduce [--only NAME ...] [--local] [--jobs N] [--list] [--capture]
[--require-committed]``."""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import sys

from research import reproduce as rp


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=rp.__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="*", default=[],
                    help="case names, or a record prefix such as EXP-0029 (default: every case)")
    ap.add_argument("--local", action="store_true",
                    help="also run the cases that read this machine's session transcripts")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--list", action="store_true", help="print each case's command and expected files")
    ap.add_argument("--capture", action="store_true",
                    help="write missing captures under research/reproduce/expected/ and stop")
    ap.add_argument("--force", action="store_true", help="with --capture: overwrite existing captures")
    ap.add_argument("--require-committed", action="store_true",
                    help="fail when an input (a compared file, a driver, a module or file it rests on or "
                         "opened, a record) or the harness is not committed unchanged, or a run left no "
                         "record of the files it opened")
    a = ap.parse_args(argv)
    cases = rp.select(a.only)
    if a.list:
        for c in cases:
            files = ", ".join(c.committed())
            flags = " [local transcripts]" if c.needs_local else ""
            flags += " [not reproducible]" if c.unreproducible else ""
            flags += f" [sandbox: {', '.join(c.sandbox)}]" if c.sandbox else ""
            print(f"{c.name:<22} {c.display()}\n{'':<22} -> {files}{flags}")
        return 0
    if a.capture:
        refused = 0
        for c in cases:
            msg = rp.capture(c, force=a.force)
            refused += msg.endswith("not captured")
            print(msg)
        return 1 if refused else 0  # R5: a refused capture is a failure
    print(f"head {rp.head()}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        futures = [pool.submit(rp.run_case, c, rp.ROOT, a.local) for c in cases]
        results = []
        for fut in futures:  # registry order
            res = fut.result()
            results.append(res)
            print(res.line(), flush=True)
    print(rp.summary(results))
    opened = {r.case.name: r.opened for r in results if r.opened is not None}
    unrecorded = [r.case.name for r in results if r.status == rp.MATCH and r.opened is None]
    tree = {p for files in opened.values() for p in files if (rp.ROOT / p).is_file()}  # Q6: not a missing path
    print(f"run-time inputs: {len(tree)} tree files opened by "
          f"{len(opened)} runs" + (f"; not recorded for {', '.join(unrecorded)}" if unrecorded else ""))
    dirty = rp.uncommitted(cases, opened=opened)
    if dirty is None:
        print("uncommitted inputs: unknown (git status failed)")
    else:
        print(f"uncommitted inputs: {len(dirty)}" + (f" ({', '.join(dirty[:8])}{', ...' if len(dirty) > 8 else ''})"
                                                     if dirty else ""))
    failed = any(r.status in rp.FAILING for r in results)
    if a.require_committed and (dirty is None or dirty):
        failed = True
    if a.require_committed and unrecorded:  # R1: the files such a run opened are unknown
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
