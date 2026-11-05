"""Score checker v2 on a held-back batch (``tbs.review-batch/0.1``) by the pass rule its brief fixed.

Written in runner session 41, before the batch existed, and committed with it; it is first run on
the batch in a later session (the ``committed`` tier of ``research/review/BRIEF.md``).

    python3 -m research.review.batch_score BATCH --out RESULT.json

The rule (``research/review/briefs/REV-0002.md``): each item is scored as a one-check task,
``{"checks": [{"id": ..., "kind": ..., "any_of": ...}]}``, by the candidate
(``checker_v2.check_artifact``) and by the trusted checker v1 (``work_order.check_artifact``). A
checker *reads* an item if a required check passes or a forbidden check fails.
- **False reading:** ``states_value`` is false, v2 reads the item and v1 does not.
- **Contract violation:** v1 reads the item and v2 does not.
- **Fault:** an exception (the candidate's, or the control's, so a broken control fails closed),
  or more than 1 s on one item (unrounded; a hard stop at 10 s).
- The candidate **passes** only with no false reading, no contract violation and no fault.
- Reported apart: recovered readings (``states_value`` true, v1 does not read, v2 does) over all
  such items, and items v1 itself reads with ``states_value`` false.

The batch must name ``research/benchmarks/checker_v2.py``, the module that is scored, with that
file's sha256, or nothing is scored (exit 2). Every item needs a string id, and every pattern
must compile. ``--out`` must not exist yet, in an existing directory, so a first run always
leaves its result and never replaces one. A checker's non-boolean ``passed`` is a fault.

Limits: the hard stop is a one-shot SIGALRM in the main thread, so a candidate with a bare
``except:`` could swallow it, and one long C-level call (a regex match) cannot be interrupted.
The frozen ``checker_v2`` has no ``try`` or ``except`` at all.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import signal
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

BATCH_SCHEMA = "tbs.review-batch/0.1"
RESULT_SCHEMA = "tbs.review-batch-result/0.1"
LIMIT_S = 1.0
HARD_STOP_S = 10
SCORED_FILE = "research/benchmarks/checker_v2.py"  # the module main() imports and scores
ROOT = Path(__file__).resolve().parent.parent.parent
Check = Callable[[dict[str, Any], str], list[dict[str, Any]]]


class _Stop(BaseException):
    """Raised by the alarm. Not an ``Exception``, so a candidate's ``except Exception`` cannot
    swallow it. (SIGALRM still cannot interrupt one long C-level call, such as a regex match.)"""


def format_problems(batch: Any) -> list[str]:
    if not isinstance(batch, dict) or batch.get("schema") != BATCH_SCHEMA:
        return [f"schema is not {BATCH_SCHEMA!r}"]
    items = batch.get("items")
    if not isinstance(items, list) or not items:
        return ["items: missing or empty"]
    out, ids = [], set()
    for i, it in enumerate(items):
        tag = f"item {it.get('id', i) if isinstance(it, dict) else i}"
        if not isinstance(it, dict):
            out.append(f"{tag}: not an object")
            continue
        iid = it.get("id")
        if not isinstance(iid, str) or not iid:
            out.append(f"{tag}: id must be a non-empty string")
        elif iid in ids:
            out.append(f"{tag}: duplicate id")
        else:
            ids.add(iid)
        if not isinstance(it.get("artifact"), str):
            out.append(f"{tag}: artifact must be a string")
        c = it.get("check")
        if not isinstance(c, dict) or c.get("kind") not in ("required", "forbidden") \
                or not isinstance(c.get("any_of"), list) or not c["any_of"] \
                or not all(isinstance(p, str) for p in c["any_of"]):
            out.append(f"{tag}: check needs a kind (required or forbidden) and a non-empty any_of list")
        else:
            for p in c["any_of"]:
                try:
                    re.compile(p, re.I)  # the flags both checkers use
                except re.error as exc:
                    out.append(f"{tag}: bad regex {p!r}: {exc}")
        if not isinstance(it.get("states_value"), bool):
            out.append(f"{tag}: states_value must be true or false")
    return out


def _reads(check: Check, item: dict[str, Any]) -> tuple[bool, str | None]:
    task = {"checks": [{"id": item["id"], "kind": item["check"]["kind"], "any_of": item["check"]["any_of"]}]}
    row = check(task, item["artifact"])[0]
    passed = row["passed"]
    if not isinstance(passed, bool):
        raise TypeError(f"passed is {passed!r}, not a boolean")
    reads = passed if item["check"]["kind"] == "required" else not passed
    return reads, row.get("view")


def _alarm(_signum, _frame):
    raise _Stop()


def score(batch: dict[str, Any], v2: Check, v1: Check,
          clock: Callable[[], float] = time.perf_counter) -> dict[str, Any]:
    """Per-item readings and the rule's outcome. ``batch`` must pass ``format_problems``."""
    rows = []
    # The hard stop needs SIGALRM, which only the main thread can set; elsewhere the 1 s limit
    # still applies, but nothing interrupts a call that never returns.
    use_alarm = hasattr(signal, "SIGALRM") and threading.current_thread() is threading.main_thread()
    for it in batch["items"]:
        row: dict[str, Any] = {"id": it["id"], "states_value": it["states_value"]}
        control_fault = None
        try:
            row["v1_reads"], _ = _reads(v1, it)
        except BaseException as exc:  # SystemExit too: a control that cannot score the item is a fault
            row["v1_error"] = repr(exc)
            row["v1_reads"] = None
            control_fault = f"control exception: {exc!r}"
        fault = None
        old = signal.signal(signal.SIGALRM, _alarm) if use_alarm else None  # the scorer's setup, not the candidate's
        t0 = clock()
        try:
            if use_alarm:
                signal.alarm(HARD_STOP_S)
            try:
                row["v2_reads"], row["view"] = _reads(v2, it)
            finally:
                if use_alarm:
                    signal.alarm(0)
        except _Stop:
            fault = f"stopped after {HARD_STOP_S} s"
        except BaseException as exc:  # SystemExit and KeyboardInterrupt from the candidate are faults too
            fault = f"exception: {exc!r}"
        finally:
            if use_alarm:
                signal.signal(signal.SIGALRM, old)
        elapsed = clock() - t0
        row["seconds"] = round(elapsed, 4)
        if fault is None and elapsed > LIMIT_S:
            fault = f"{elapsed:.6f} s, over {LIMIT_S} s"
        if fault is None and control_fault is not None:
            fault = control_fault
        row["fault"] = fault
        if fault is not None:
            row.setdefault("v2_reads", None)
            row.setdefault("view", None)
        rows.append(row)
    ok = [r for r in rows if r["fault"] is None]
    false_readings = [r["id"] for r in ok if r["states_value"] is False and r["v2_reads"] and r["v1_reads"] is False]
    contract = [r["id"] for r in ok if r["v1_reads"] and not r["v2_reads"]]
    faults = [r["id"] for r in rows if r["fault"] is not None]
    missable = [r for r in ok if r["states_value"] is True and r["v1_reads"] is False]
    recovered = [r["id"] for r in missable if r["v2_reads"]]
    v1_false = [r["id"] for r in rows if r["states_value"] is False and r["v1_reads"]]
    summary = {
        "items": len(rows),
        "states_value_true": sum(1 for r in rows if r["states_value"]),
        "states_value_false": sum(1 for r in rows if not r["states_value"]),
        "false_readings": false_readings,
        "contract_violations": contract,
        "faults": faults,
        "recovered": {"count": len(recovered), "of": len(missable), "ids": recovered},
        "v1_reads_with_states_value_false": v1_false,
        "control_errors": [r["id"] for r in rows if "v1_error" in r],
    }
    outcome = "passed" if not (false_readings or contract or faults) else "failed"
    return {"summary": summary, "outcome": outcome, "items": rows}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("batch", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    try:
        batch = json.loads(a.batch.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:  # a missing, non-UTF-8 or non-JSON file
        print(f"cannot read the batch {a.batch} ({type(exc).__name__}); nothing scored")
        return 2
    found = format_problems(batch)
    if found:
        print("\n".join(found))
        return 2
    # A first run must leave a result and never replace one: check --out before scoring.
    if a.out.exists():
        print(f"{a.out} exists; a run never overwrites a result; nothing scored")
        return 2
    if not a.out.parent.is_dir():
        print(f"the directory of {a.out} does not exist; nothing scored")
        return 2
    cand = batch.get("candidate") if isinstance(batch.get("candidate"), dict) else {}
    if cand.get("file") != SCORED_FILE:
        print(f"this scorer scores {SCORED_FILE} only; the batch names {cand.get('file')!r}; nothing scored")
        return 2
    cfile = ROOT / SCORED_FILE
    if not cfile.is_file() or sha256_file(cfile) != cand.get("sha256"):
        print(f"candidate {cand.get('file')} does not have the sha256 the batch names; nothing scored")
        return 2
    from research.benchmarks import checker_v2, work_order
    result = score(batch, checker_v2.check_artifact, work_order.check_artifact)
    out = {
        "schema": RESULT_SCHEMA,
        "batch": {"file": str(a.batch), "sha256": sha256_file(a.batch)},
        "candidate": {"file": cand["file"], "sha256": cand["sha256"], "version": checker_v2.VERSION},
        "control": {"file": "research/benchmarks/work_order.py",
                    "sha256": sha256_file(ROOT / "research" / "benchmarks" / "work_order.py")},
        "scored_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **result,
    }
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    s = result["summary"]
    print(f"outcome {result['outcome']}: {s['items']} items; false readings {len(s['false_readings'])}, "
          f"contract violations {len(s['contract_violations'])}, faults {len(s['faults'])}; "
          f"recovered {s['recovered']['count']} of {s['recovered']['of']}; "
          f"v1 reads with states_value false {len(s['v1_reads_with_states_value_false'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
