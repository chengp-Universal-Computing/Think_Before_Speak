"""Deterministic checks for combine-heavy paired-handoff tasks (v3 design, EXP-0010).

A combine question tests whether a receiver can put scattered facts together only if the
facts really are scattered. This module measures that from the task file alone; no model is
involved.

- Every evidence string is located in the prose (case-insensitive, every occurrence) and its
  position is taken as the word index where the occurrence starts.
- A question's *window* is the smallest number of words that contains one occurrence of every
  evidence string. That is the closest arrangement a reader could use, so it is a conservative
  measure of how far apart the facts are.
- A combine question passes if it has at least ``min_evidence`` evidence strings and its window
  spans at least ``min_span`` words.

It also checks the question mix of the combine-heavy design (``PILOT_SPEC``). It does not check
gold answers. Blind reference readers do that.

    python3 -m research.benchmarks.combine_check FILE
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

PILOT_SPEC: dict[str, Any] = {
    "words": (2000, 2600),        # thread length in words, inclusive
    "questions": 20,
    "kinds": {"combine": 12, "direct": 2, "superseded": 2, "distractor": 2, "unknown": 2},
    "min_evidence": 3,            # evidence strings per combine question
    "min_span": 300,              # words, smallest window holding every evidence string
    "min_trap_combine": 4,        # combine questions that carry trap_evidence (a superseded value)
    "deep_evidence": 4,           # a combine question with at least this many evidence strings is deep
    "min_deep_combine": 6,        # deep combine questions
    "min_set_combine": 3,         # combine questions with type "options"
    "min_number_combine": 3,      # combine questions with type "number"
}

_NUM_TOKEN = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")   # not inside identifiers such as v2 or etl_01


def word_index(text: str, char_pos: int) -> int:
    """Index of the word that starts at or contains ``char_pos``."""
    before = text[:char_pos]
    n = len(before.split())
    if before and not before[-1].isspace() and n:
        n -= 1                    # the match starts inside a word that is already counted
    return n


def positions(prose: str, evidence: str) -> list[int]:
    """Word index of every case-insensitive occurrence of ``evidence`` in ``prose``."""
    hay, needle = prose.lower(), evidence.lower()
    out, start = [], hay.find(needle)
    while needle and start >= 0:
        out.append(word_index(prose, start))
        start = hay.find(needle, start + 1)
    return out


def min_window(pos_lists: list[list[int]]) -> int | None:
    """Smallest (max - min) over choices of one position from each list; None if a list is empty."""
    if not pos_lists or any(not p for p in pos_lists):
        return None
    events = sorted((p, i) for i, ps in enumerate(pos_lists) for p in ps)
    need, have, lo, best = len(pos_lists), 0, 0, None
    count = [0] * len(pos_lists)
    for p, i in events:
        count[i] += 1
        have += count[i] == 1
        while have == need:
            span = p - events[lo][0]
            best = span if best is None else min(best, span)
            j = events[lo][1]
            count[j] -= 1
            have -= count[j] == 0
            lo += 1
    return best


def number_tokens(text: str) -> set[str]:
    """Standalone numbers in ``text`` (thousands separators removed), normalised like 6 == 6.0."""
    out = set()
    for m in _NUM_TOKEN.finditer(text.replace(",", "")):
        v = float(m.group())
        out.add(str(int(v)) if v.is_integer() else str(v))
    return out


def check_task(task: dict[str, Any], spec: dict[str, Any] = PILOT_SPEC) -> dict[str, Any]:
    tid, prose = task.get("id", "?"), task.get("prose", "")
    qs = task.get("questions", [])
    issues: list[str] = []
    warnings: list[str] = []
    words = len(prose.split())
    lo, hi = spec["words"]
    if not lo <= words <= hi:
        issues.append(f"{tid}: thread has {words} words, need {lo} to {hi}")
    if len(qs) != spec["questions"]:
        issues.append(f"{tid}: {len(qs)} questions, need {spec['questions']}")
    kinds: dict[str, int] = {}
    for q in qs:
        kinds[q.get("kind", "?")] = kinds.get(q.get("kind", "?"), 0) + 1
    for k, n in spec["kinds"].items():
        if kinds.get(k, 0) != n:
            issues.append(f"{tid}: {kinds.get(k, 0)} {k} questions, need {n}")

    prose_numbers = number_tokens(prose)
    combine = []
    for q in qs:
        if q.get("kind") != "combine":
            continue
        qid, ev = f"{tid}:{q['id']}", q.get("evidence", [])
        pos = [positions(prose, e) for e in ev]
        win = min_window(pos)
        row = {"id": q["id"], "type": q.get("type"), "evidence": len(ev), "window": win,
               "trap": bool(q.get("trap_evidence"))}
        combine.append(row)
        missing = [e for e, p in zip(ev, pos) if not p]
        if missing:
            issues.append(f"{qid}: evidence not in the thread: {missing}")
        if len(ev) < spec["min_evidence"]:
            issues.append(f"{qid}: {len(ev)} evidence strings, need {spec['min_evidence']}")
        if win is not None and win < spec["min_span"]:
            issues.append(f"{qid}: evidence window is {win} words, need {spec['min_span']}")
        if q.get("type") == "number" and q.get("gold") is not None:
            g = number_tokens(str(q["gold"]))
            if g & prose_numbers:
                warnings.append(f"{qid}: gold {q['gold']} also appears as a number in the thread")
    for key, label, pred in (("min_trap_combine", "carrying trap_evidence", lambda r: r["trap"]),
                             ("min_deep_combine", f"with {spec['deep_evidence']}+ evidence strings",
                              lambda r: r["evidence"] >= spec["deep_evidence"]),
                             ("min_set_combine", "of type options", lambda r: r["type"] == "options"),
                             ("min_number_combine", "of type number", lambda r: r["type"] == "number")):
        n = sum(pred(r) for r in combine)
        if n < spec[key]:
            issues.append(f"{tid}: {n} combine questions {label}, need {spec[key]}")
    return {"id": tid, "words": words, "kinds": kinds, "combine": combine,
            "issues": issues, "warnings": warnings}


def check_file(path: Path, spec: dict[str, Any] = PILOT_SPEC) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    tasks = [check_task(t, spec) for t in data.get("tasks", [])]
    return {"tasks": tasks, "ok": bool(tasks) and not any(t["issues"] for t in tasks)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", type=Path)
    a = ap.parse_args(argv)
    res = check_file(a.file)
    print(json.dumps(res, indent=1))
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
