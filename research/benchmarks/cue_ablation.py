"""Check a cue-ablated task file against its source (EXP-0011).

A cue ablation rewrites only the ``text`` of combine questions, removing the clause that tells
the reader which facts to use. This checks deterministically that nothing else changed:

- the same tasks in the same order, with identical prose, intent, concepts and clarifications;
- the same questions with identical id, kind, type, gold, evidence and trap_evidence;
- non-combine question texts unchanged;
- every combine question text changed, and its answer-format suffix (from "One of:", "Any of:" or
  "Answer with" to the end) identical to the source's.

    python3 -m research.benchmarks.cue_ablation SOURCE ABLATED
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

_SUFFIX = re.compile(r"(One of:|Any of:|Answer with).*$", re.S)
_SAME_TASK = ("id", "intent", "prose", "concepts", "clarifications")
_SAME_QUESTION = ("id", "kind", "type", "gold", "evidence", "trap_evidence")


def suffix(text: str) -> str:
    m = _SUFFIX.search(text)
    return m.group(0).strip() if m else ""


def compare(source: dict[str, Any], ablated: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    st, at = source.get("tasks", []), ablated.get("tasks", [])
    if [t["id"] for t in st] != [t["id"] for t in at]:
        return [f"task ids differ: {[t['id'] for t in st]} vs {[t['id'] for t in at]}"]
    for s, a in zip(st, at):
        tid = s["id"]
        for k in _SAME_TASK:
            if s.get(k) != a.get(k):
                issues.append(f"{tid}: {k} changed")
        if [q["id"] for q in s["questions"]] != [q["id"] for q in a["questions"]]:
            issues.append(f"{tid}: question ids differ")
            continue
        for sq, aq in zip(s["questions"], a["questions"]):
            qid = f"{tid}:{sq['id']}"
            for k in _SAME_QUESTION:
                if sq.get(k) != aq.get(k):
                    issues.append(f"{qid}: {k} changed")
            if sq.get("kind") != "combine":
                if sq["text"] != aq["text"]:
                    issues.append(f"{qid}: non-combine text changed")
                continue
            if sq["text"] == aq["text"]:
                issues.append(f"{qid}: combine text not rewritten")
            if not suffix(sq["text"]) or suffix(sq["text"]) != suffix(aq["text"]):
                issues.append(f"{qid}: answer-format suffix changed or missing")
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("source", type=Path)
    ap.add_argument("ablated", type=Path)
    a = ap.parse_args(argv)
    src = json.loads(a.source.read_text(encoding="utf-8"))
    abl = json.loads(a.ablated.read_text(encoding="utf-8"))
    issues = compare(src, abl)
    n = sum(q.get("kind") == "combine" for t in abl.get("tasks", []) for q in t["questions"])
    print(json.dumps({"combine_questions": n, "ok": not issues, "issues": issues}, indent=1))
    return 0 if not issues else 2


if __name__ == "__main__":
    raise SystemExit(main())
