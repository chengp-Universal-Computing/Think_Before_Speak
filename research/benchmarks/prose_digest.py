"""Prose-digest control arm for the paired-handoff v2 benchmark (EXP-0008).

EXP-0004 found that the TBS markdown packet costs 2.5% fewer receiver input
tokens than the chat-thread prose. But the packet is also a *distillation* of
the thread: chit-chat is dropped and superseded decisions are marked. So
"structure" and "summarisation" are confounded. The control is a plain-prose
digest of the packet: the same facts as paragraphs, with no structure.

A digest is accepted only if it passes every deterministic check below:

- format: no headings, bullets, numbered lines or ``key: value`` lines, and none
  of the packet's concept ids or its hash;
- parity: every gold evidence and trap-evidence string of the task appears in it
  (``paired_handoff.parity_check``), exactly as for the other arms;
- facts: its set of fact tokens (tokens with a digit or an underscore, such as
  ``$0.50``, ``30-day``, ``BILL-412`` or ``proration_v2``) contains every fact
  token of the packet's content and nothing that is not in the packet;
- length: at most 120% of the tbs_md word count (it cannot win by being more
  explicit) and at least 80% of the packet's content words (it cannot win
  tokens by dropping facts). Content words are the intent plus each concept's
  definition, attributes, constraints, counterexamples and examples.

    python -m research.benchmarks.prose_digest prepare        # writer materials (packets only)
    python -m research.benchmarks.prose_digest check [FILE]   # validate a digest file
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from research.benchmarks.paired_handoff import DIGESTS_V2, TASKS_V2, load_digests, load_tasks, \
    parity_check, render_arm

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "orchestrator/state/digest_work"
MAX_OVER_MD = 1.2
MIN_OVER_CONTENT = 0.8

_HEADING = re.compile(r"^\s*#", re.M)
_BULLET = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s", re.M)
_KEYVAL = re.compile(r"^\s*[A-Za-z][\w /()'-]{0,40}:\s", re.M)
_STRIP = ".,;:!?()[]{}\"'`“”‘’"


def words(text: str) -> int:
    return len(text.split())


def packet_content(task: dict[str, Any]) -> str:
    """The packet's factual text: intent and every concept's definition and annotations."""
    parts = [task["intent"]]
    for c in task["concepts"]:
        parts.append(c["definition"])
        parts += [str(v) for v in c.get("attributes", {}).values()]
        for key in ("constraints", "counterexamples", "examples"):
            parts += [str(x) for x in c.get(key, [])]
    return "\n".join(parts)


def fact_tokens(text: str) -> set[str]:
    """Tokens that carry a number or an identifier, normalised for comparison."""
    out = set()
    for raw in text.split():
        tok = raw.strip(_STRIP).lower()
        if tok.endswith("'s") or tok.endswith("’s"):
            tok = tok[:-2]
        tok = tok.strip(_STRIP)
        if tok and (any(ch.isdigit() for ch in tok) or "_" in tok):
            out.add(tok)
    return out


def bounds(task: dict[str, Any]) -> tuple[int, int]:
    """(min_words, max_words) for a digest of this task."""
    lo = math.ceil(MIN_OVER_CONTENT * words(packet_content(task)))
    hi = math.floor(MAX_OVER_MD * words(render_arm(task, "tbs_md")))
    return lo, hi


def check_digest(task: dict[str, Any], digest: str) -> dict[str, Any]:
    issues: list[str] = []
    tid = task["id"]
    for name, rx in (("heading", _HEADING), ("bullet", _BULLET), ("key: value line", _KEYVAL)):
        for m in rx.finditer(digest):
            issues.append(f"{tid}: {name}: {digest[m.start():m.start() + 40].strip()!r}")
    content = packet_content(task)
    low = digest.lower()
    names = " ".join(c["name"] for c in task["concepts"]).lower()
    for c in task["concepts"]:
        cid = c["id"].lower()
        if cid not in content.lower() and cid not in names and re.search(rf"(?<![\w-]){re.escape(cid)}(?![\w-])", low):
            issues.append(f"{tid}: concept id {c['id']!r} appears")
    if "sha256" in low:
        issues.append(f"{tid}: packet hash appears")
    have = fact_tokens(digest)
    need = fact_tokens(content)
    allowed = need | fact_tokens(names)
    missing, extra = sorted(need - have), sorted(have - allowed)
    issues += [f"{tid}: missing fact token {t!r}" for t in missing]
    issues += [f"{tid}: fact token not in packet {t!r}" for t in extra]
    gaps = parity_check({**task, "prose_digest": digest}, ["prose_digest"])["prose_digest"]
    issues += [f"{tid}: parity gap {g}" for g in gaps]
    lo, hi = bounds(task)
    n = words(digest)
    if not lo <= n <= hi:
        issues.append(f"{tid}: {n} words, outside [{lo}, {hi}]")
    md = words(render_arm(task, "tbs_md"))
    return {"task": tid, "words": n, "min_words": lo, "max_words": hi, "tbs_md_words": md,
            "content_words": words(content), "prose_words": words(task["prose"]),
            "words_over_tbs_md": round(n / md, 3), "issues": issues}


def check_all(tasks: list[dict[str, Any]], digests: dict[str, str]) -> dict[str, Any]:
    ids = [t["id"] for t in tasks]
    issues = [f"missing digest for {i}" for i in ids if i not in digests]
    issues += [f"digest for unknown task {k}" for k in digests if k not in ids]
    per = [check_digest(t, digests[t["id"]]) for t in tasks if t["id"] in digests]
    issues += [i for r in per for i in r["issues"]]
    tot = lambda k: sum(r[k] for r in per)
    return {"ok": not issues, "issues": issues, "tasks": len(per),
            "words_total": tot("words"), "tbs_md_words_total": tot("tbs_md_words"),
            "prose_words_total": tot("prose_words"),
            "words_over_tbs_md": round(tot("words") / max(1, tot("tbs_md_words")), 3),
            "per_task": [{k: v for k, v in r.items() if k != "issues"} for r in per]}


WRITER_BRIEF = """# Prose digest brief

`packets.jsonl` holds 10 handoff packets, one JSON object per line: `task` (an id), `packet`
(a structured handoff in markdown) and `min_words` / `max_words`.

For each packet write a **prose digest**: the same handoff as a colleague would write it in
plain paragraphs. Rules:

1. Carry exactly the packet's facts: every fact, and nothing else. Keep superseded or rejected
   proposals and facts about other systems or environments. Say plainly which decision is
   current and which earlier proposal it replaced.
2. Keep every number, amount, unit, name, identifier, flag, ticket, time and quoted phrase
   exactly as the packet writes it, and reuse the packet's own wording for each fact. You may
   merge, reorder and connect sentences.
3. Plain paragraphs only: no headings, bullets, numbered lists, tables or `label: value`
   lines, and no line that starts with a word followed by a colon. Do not include the concept
   ids (the hyphenated words in backticks), the hash, or the status line.
4. Add nothing: no new facts, assumptions, advice, opinions or examples, and no remarks about
   what the packet leaves unsaid or what is unknown.
5. Length: between `min_words` and `max_words` words (whitespace-separated). Write naturally;
   do not pad and do not compress.

Write a single JSON object mapping each `task` id to its digest text (paragraphs separated by
a blank line, i.e. "\\n\\n") to `digests.json` in this directory.
"""


def writer_materials(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for t in tasks:
        lo, hi = bounds(t)
        out.append({"task": t["id"], "packet": render_arm(t, "tbs_md"), "min_words": lo, "max_words": hi})
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    ck = sub.add_parser("check")
    ck.add_argument("file", type=Path, nargs="?", default=DIGESTS_V2)
    a = ap.parse_args(argv)
    tasks = load_tasks(TASKS_V2)
    if a.cmd == "prepare":
        WORK.mkdir(parents=True, exist_ok=True)
        body = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in writer_materials(tasks))
        (WORK / "packets.jsonl").write_text(body, encoding="utf-8")
        (WORK / "BRIEF.md").write_text(WRITER_BRIEF, encoding="utf-8")
        print(json.dumps({"tasks": len(tasks), "packets_sha256": _sha(WORK / "packets.jsonl"),
                          "tasks_v2_sha256": _sha(TASKS_V2)}, indent=2))
        return 0
    res = check_all(tasks, load_digests(a.file))
    res["sha256"] = _sha(a.file)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
