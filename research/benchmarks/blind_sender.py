"""Blind-sender handoffs for work-order tasks (v3 tooling; EXP-0013 does not use it).

In a real handoff the sender has read the thread and knows the next piece of work. The sender is
not the benchmark author. For a fair comparison of handoff forms on work-order tasks:

- a **blind sender** sees only the thread and the work order. It never sees the checks or the
  reference artifact, so a handoff cannot be tuned to the scorer;
- the **TBS sender** returns concept specs, which the real Composer turns into a Concept Packet
  (rendered as ``tbs_md`` like any other packet);
- the **NL sender** writes a plain-prose handoff note under the same brief, with no concept
  structure;
- separate senders write the two forms, so neither carries over from the other.

Both forms get the same **word budget** (``BUDGET_WORDS``, 300 by default). A real handoff
condenses the thread, and without a budget a sender can copy everything, which puts fidelity at
the ceiling by construction. A note counts all its words. A packet counts its *content words*:
the intent plus every concept's name, text fields and attribute values. Ids, kinds and relation
types are structure and do not count. Going over the budget is reported, not rejected.

This module writes sender materials, validates what senders return and builds the packet. It
also measures **fidelity**: how many of the task's required values a handoff states, using the
same regexes the artifact checker uses. Superseded or distractor values a handoff mentions are
reported, not penalised, because a sender may name them to rule them out.

    python -m research.benchmarks.blind_sender prepare --tasks FILE --out DIR [--budget N]
    python -m research.benchmarks.blind_sender merge --tasks FILE --dir DIR --out HANDOFFS
    python -m research.benchmarks.blind_sender check --tasks FILE --handoffs HANDOFFS [--budget N]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from research.benchmarks import work_order as wo
from research.benchmarks.paired_handoff import build_packet
from tbs.concept import KINDS, RELATION_TYPES, Concept, Relation

SPEC_FIELDS = {"id", "name", "kind", "definition", "attributes", "constraints", "examples",
               "counterexamples", "open_questions", "relations"}
NOTE_WORDS = (80, 1500)

BRIEF_COMMON = """You are handing work over to a colleague who will NOT see the chat thread below. They will
do the work in the work order using only what you send them. Read the whole thread carefully: later
messages can change or revert earlier decisions, and some values in the thread belong to something
else (another environment, region, version or plan). Your handoff must let them do the work
correctly: carry every fact the work needs, with current values, and nothing that would mislead.
"""

FORMAT_TBS = """
Write the handoff as a Think Before Speak Concept Packet: pin down each piece of meaning the
colleague needs as an explicit concept. Reply with one JSON object:
{"intent": "<one line: the work to do>",
 "concepts": [{"id": "<lowercase-slug>", "name": "...", "kind": "<one of: """ + ", ".join(KINDS) + """>",
               "definition": "<what it is, with its current value>",
               "constraints": ["..."], "examples": ["..."],
               "counterexamples": ["<what it is NOT, e.g. a superseded or look-alike value>"],
               "open_questions": ["<only what the thread leaves undecided>"],
               "relations": [["<one of: """ + ", ".join(RELATION_TYPES) + """>", "<target concept id>"]]}]}
Every field except id, name, kind and definition is optional.
"""

FORMAT_NL = """
Write the handoff as a plain-prose note to your colleague (no JSON). Reply with only the note.
"""

BUDGET_WORDS = 300
TEXT_FIELDS = ("name", "definition", "constraints", "examples", "counterexamples", "open_questions")


def budget_line(budget: int) -> str:
    return (f"\nKeep the handoff to at most {budget} words in total. For a packet, every word in the intent "
            "and in the concepts' names and text fields counts; ids, kinds and relation types do not.\n")


def brief_tbs(budget: int = BUDGET_WORDS) -> str:
    return BRIEF_COMMON + budget_line(budget) + FORMAT_TBS


def brief_nl(budget: int = BUDGET_WORDS) -> str:
    return BRIEF_COMMON + budget_line(budget) + FORMAT_NL


BRIEF_TBS, BRIEF_NL = brief_tbs(), brief_nl()


def content_words(handoff: dict[str, Any]) -> int:
    """Words a packet sender spent on meaning: intent, names, text fields and attribute values."""
    n = len(str(handoff.get("intent", "")).split())
    for c in handoff.get("concepts", []):
        for f in TEXT_FIELDS:
            v = c.get(f)
            for s in (v if isinstance(v, list) else [v] if v else []):
                n += len(str(s).split())
        n += sum(len(str(v).split()) for v in (c.get("attributes") or {}).values())
    return n


def materials(task: dict[str, Any]) -> dict[str, Any]:
    """What a blind sender sees: the thread and the work order, nothing else."""
    return {"task": task["id"], "thread": task["prose"].strip(), "work_order": task["work_order"].strip()}


def validate_concepts(specs: list[dict[str, Any]]) -> list[str]:
    if not isinstance(specs, list) or not specs:
        return ["concepts must be a non-empty list"]
    issues = []
    ids = [s.get("id") for s in specs if isinstance(s, dict)]
    if len(ids) != len(specs):
        return ["every concept must be an object"]
    if len(set(ids)) != len(ids):
        issues.append("duplicate concept id")
    for s in specs:
        cid = s.get("id", "?")
        extra = set(s) - SPEC_FIELDS
        if extra:
            issues.append(f"{cid}: unknown fields {sorted(extra)}")
            continue
        rels = s.get("relations") or []
        if not all(isinstance(r, list) and len(r) == 2 for r in rels):
            issues.append(f"{cid}: relations must be [type, target] pairs")
            continue
        issues += [f"{cid}: relates to unknown {t!r}" for _, t in rels if t not in ids]
        try:
            c = Concept.new(s.get("name", ""), **{k: v for k, v in s.items() if k not in ("name", "relations")})
        except (TypeError, ValueError) as e:
            issues.append(f"{cid}: {e}")
            continue
        c.relations = [Relation(t, target) for t, target in rels]
        issues += [f"{cid}: {p}" for p in c.validate()]
    return issues


def render_tbs_md(task_id: str, handoff: dict[str, Any]) -> str:
    """The packet's markdown, built by the real Composer from the sender's concepts."""
    pseudo = {"id": task_id, "intent": handoff["intent"], "concepts": handoff["concepts"]}
    return build_packet(pseudo).render_markdown()


_HASH_RE = re.compile(r"sha256:[0-9a-f]+")


def scrub_hashes(text: str) -> str:
    """Remove content hashes before fidelity matching: their hex digits can match bare-number
    patterns by coincidence (``...a6b...`` matches a standalone 6), and so can ``sha256`` itself
    (256). The whole token goes. A hash carries no fact."""
    return _HASH_RE.sub("[hash]", text)


def fidelity(task: dict[str, Any], text: str, drop: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Required values the handoff states (by the artifact checker's patterns), and forbidden ones.

    ``required_stated`` counts literal values (strict). ``carried`` adds each derived value whose
    ``inputs`` (one pattern list per stated fact it is computed from) all match: a receiver can
    compute it. Checks in ``drop`` (gold-check verdicts) are left out."""
    checks = [c for c in task["checks"] if c["id"] not in drop]
    req = [c for c in checks if c["kind"] == "required"]
    forb = [c for c in checks if c["kind"] == "forbidden"]
    missing = [c["id"] for c in req if wo.first_match(c["any_of"], text) is None]
    derivable = [c["id"] for c in req if c["id"] in missing and c.get("inputs")
                 and all(wo.first_match(pats, text) is not None for pats in c["inputs"])]
    stated_forbidden = [c["id"] for c in forb if wo.first_match(c["any_of"], text) is not None]
    carried = len(req) - len(missing) + len(derivable)
    return {"required": len(req), "required_stated": len(req) - len(missing),
            "required_share": round((len(req) - len(missing)) / max(1, len(req)), 4),
            "missing": missing, "derivable": derivable, "carried": carried,
            "carried_share": round(carried / max(1, len(req)), 4),
            "lost": [i for i in missing if i not in derivable], "forbidden_mentioned": stated_forbidden}


# ---- senders as isolated model calls (EXP-0015) -------------------------------------------------

SENDER_SYSTEM = ("You are a software engineer handing work over to a colleague. You have no tools, no "
                 "repository access and no other context. Work strictly from the material given.")

SENDER_PROMPT = """{brief}
=== THREAD START ===
{thread}
=== THREAD END ===

The work order your colleague will get together with your handoff: {work_order}
"""

FORMS = ("nl", "tbs")


def sender_prompt(task: dict[str, Any], form: str, budget: int = BUDGET_WORDS) -> str:
    """What a blind sender call sees: its form's brief with the budget, the thread and the work order."""
    if form not in FORMS:
        raise ValueError(f"unknown form {form!r}")
    m = materials(task)
    brief = brief_tbs(budget) if form == "tbs" else brief_nl(budget)
    return SENDER_PROMPT.format(brief=brief.strip() + "\n", thread=m["thread"], work_order=m["work_order"])


_FENCE = re.compile(r"^```[a-zA-Z]*\s*\n(.*?)\n```\s*$", re.S)


def parse_packet_reply(text: str) -> dict[str, Any] | None:
    """The outermost JSON object in a packet sender's reply (code fences allowed), or None."""
    s = text.strip()
    m = _FENCE.match(s)
    if m:
        s = m.group(1).strip()
    lo, hi = s.find("{"), s.rfind("}")
    if lo < 0 or hi <= lo:
        return None
    try:
        obj = json.loads(s[lo:hi + 1])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def packet_issues(handoff: Any) -> list[str]:
    """Why a parsed packet cannot be rendered (empty list: it can)."""
    if not isinstance(handoff, dict) or not handoff.get("intent") or not handoff.get("concepts"):
        return ["packet needs intent and concepts"]
    try:
        return validate_concepts(handoff["concepts"])
    except Exception as e:  # a malformed reply must become a reported failure, not a crash
        return [f"unvalidatable packet ({type(e).__name__}: {e})"]


def merge(tasks: list[dict[str, Any]], d: Path) -> tuple[dict[str, Any], list[str]]:
    """Assemble ``<task id>.nl.md`` and ``<task id>.tbs.json`` sender files into one handoffs mapping."""
    out: dict[str, Any] = {}
    problems = []
    for t in tasks:
        h: dict[str, Any] = {}
        nl, tbs = Path(d) / f"{t['id']}.nl.md", Path(d) / f"{t['id']}.tbs.json"
        if nl.exists():
            h["nl"] = nl.read_text(encoding="utf-8")
        else:
            problems.append(f"missing {nl.name}")
        if tbs.exists():
            try:
                h["tbs"] = json.loads(tbs.read_text(encoding="utf-8"))
            except ValueError as e:
                problems.append(f"{tbs.name}: not JSON ({e})")
        else:
            problems.append(f"missing {tbs.name}")
        out[t["id"]] = h
    return out, problems


def check_handoffs(tasks: list[dict[str, Any]], handoffs: dict[str, Any],
                   budget: int = BUDGET_WORDS) -> dict[str, Any]:
    """Validate each task's NL note and TBS concepts; report sizes, budget use and fidelity per form.

    Going over the budget is reported in ``over_budget``, not treated as an issue."""
    out: dict[str, Any] = {"issues": [], "over_budget": [], "tasks": {}}
    for t in tasks:
        h = handoffs.get(t["id"])
        if h is None:
            out["issues"].append(f"{t['id']}: no handoffs")
            continue
        row: dict[str, Any] = {}
        note = h.get("nl")
        if isinstance(note, str) and note.strip():
            n = len(note.split())
            if not NOTE_WORDS[0] <= n <= NOTE_WORDS[1]:
                out["issues"].append(f"{t['id']}: nl note has {n} words, want {NOTE_WORDS[0]} to {NOTE_WORDS[1]}")
            row["nl"] = {"words": n, "chars": len(note), **fidelity(t, note)}
            if n > budget:
                out["over_budget"].append(f"{t['id']}: nl {n} words > {budget}")
        else:
            out["issues"].append(f"{t['id']}: missing nl note")
        tbs = h.get("tbs")
        if isinstance(tbs, dict) and tbs.get("intent") and tbs.get("concepts"):
            problems = validate_concepts(tbs["concepts"])
            out["issues"] += [f"{t['id']}: tbs {p}" for p in problems]
            if not problems:
                md = render_tbs_md(t["id"], tbs)
                cw = content_words(tbs)
                row["tbs_md"] = {"concepts": len(tbs["concepts"]), "content_words": cw, "words": len(md.split()),
                                 "chars": len(md), **fidelity(t, scrub_hashes(md))}
                if cw > budget:
                    out["over_budget"].append(f"{t['id']}: tbs {cw} content words > {budget}")
        else:
            out["issues"].append(f"{t['id']}: tbs handoff needs intent and concepts")
        out["tasks"][t["id"]] = row
    out["ok"] = not out["issues"]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--tasks", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--budget", type=int, default=BUDGET_WORDS)
    m = sub.add_parser("merge")
    m.add_argument("--tasks", type=Path, required=True)
    m.add_argument("--dir", type=Path, required=True, help="holds <task id>.nl.md and <task id>.tbs.json")
    m.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("check")
    c.add_argument("--tasks", type=Path, required=True)
    c.add_argument("--handoffs", type=Path, required=True, help="task id -> {nl: text, tbs: {intent, concepts}}")
    c.add_argument("--budget", type=int, default=BUDGET_WORDS)
    a = ap.parse_args(argv)
    tasks = wo.load_tasks(a.tasks)
    if a.cmd == "prepare":
        a.out.mkdir(parents=True, exist_ok=True)
        for t in tasks:
            (a.out / f"{t['id']}.json").write_text(json.dumps(materials(t), indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
        (a.out / "BRIEF_TBS.md").write_text(brief_tbs(a.budget), encoding="utf-8")
        (a.out / "BRIEF_NL.md").write_text(brief_nl(a.budget), encoding="utf-8")
        print(json.dumps({"tasks": [t["id"] for t in tasks], "out": str(a.out), "budget": a.budget}, indent=1))
        return 0
    if a.cmd == "merge":
        handoffs, problems = merge(tasks, a.dir)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(handoffs, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"out": str(a.out), "problems": problems}, indent=1))
        return 2 if problems else 0
    res = check_handoffs(tasks, json.loads(a.handoffs.read_text(encoding="utf-8")), a.budget)
    print(json.dumps(res, indent=1))
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
