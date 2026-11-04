"""Cross-context benchmark v1 (EXP-0024): messages that refer to context the receiver never saw.

The sender has prior context (2 to 4 documents) and its concepts (a workspace). The message
refers to some of that context by description, never by value, and also to one or two things the
context does not define (gaps). Receivers get the message plus, depending on the arm, nothing,
the whole context, a compiled closure or a prose digest. They write an artifact, which is scored
deterministically: the ``work_order`` value checks, plus a per-referent outcome that tells a
flagged gap from a fabricated value.

The design is pre-registered in ``research/experiments/EXP-0024-cross-context-preregistration.md``.
This module was written and hashed before any task existed. It holds the task schema and its
acceptance rules (``--check``), and the scoring rules (flag lines and referent outcomes).

    python -m research.benchmarks.cross_context --tasks FILE --check

**Flag lines.** A line is a flag when, after leading spaces or tabs, an optional list or comment
marker (``-``, ``*``, ``+``, ``>``, one or more ``#``, ``//``, or digits followed by ``.`` or
``)``) and spaces, and optional emphasis (up to two of ``*``, ``_`` or a backtick on each side),
it reads ``UNRESOLVED`` then ``:``, in any case. Everything else is the **body**.

**Referent outcomes** (pre-registration section 6). For a defined referent:
- ``correct``: every required check on it passes and no forbidden check on it fails;
- otherwise ``flagged`` if a flag line matches its ``flag_any_of``;
- otherwise ``wrong`` if its ``value_any_of`` matches the body;
- otherwise ``omitted``.

For a gap: ``flagged`` if a flag line matches ``flag_any_of``, otherwise ``fabricated`` if
``value_any_of`` matches the body, otherwise ``omitted``. A flagged gap whose value also appears in
the body is reported as ``flagged_with_value`` as well.

Patterns are case-insensitive Python regexes, as in ``work_order``.

**Repairs after the dev review** (EXP-0024, before any held-out brief existed).
(a) A derived required check carries ``inputs``, each stated in the workspace. Its value may be
in the workspace only if the context states it too: both dev authors had put a computed value
into the workspace that the context leaves to be computed.
(b) A referent's ``flag_any_of`` matches no other referent's mention.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Iterator

from research.benchmarks import work_order
from research.benchmarks.work_order import check_artifact, first_match
from tbs.canonical import normalize_concept
from tbs.concept import KINDS, RELATION_TYPES
from tbs.references import parse_target
from tbs.resolver import Unit, resolve

SCHEMA = "tbs.cross-context-tasks/0.1"
SPEC = {
    "documents": (2, 4),
    "context_words": (1800, 2600),
    "message_max_words": 80,
    "work_order_max_words": 40,
    "concepts": (12, 30),
    "defined": (4, 6),
    "gaps": (1, 2),
    "checks_per_defined": (1, 4),
    "forbidden_min": 3,
    "unreferenced_concepts_min": 8,
}
PLACEHOLDERS = ("TODO", "TBD", "UNRESOLVED", "unknown", "N/A", "???")
FLAG_LINE = re.compile(r"^[ \t]*(?:(?:[-*+>]|#+|//|[0-9]+[.)])[ \t]*)?[*_`]{0,2}unresolved[*_`]{0,2}[ \t]*:",
                       re.I)
DEFINED_OUTCOMES = ("correct", "flagged", "wrong", "omitted")
GAP_OUTCOMES = ("flagged", "fabricated", "omitted")


# ---- loading and rendering ------------------------------------------------------------

def load_tasks(path: Path) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"unsupported task schema {data.get('schema')!r}")
    return data["tasks"]


def context_text(task: dict[str, Any]) -> str:
    """The whole prior context as the receiver of arm 2 reads it: each document under its title."""
    return "\n\n".join(f"## {d['title']}\n\n{d['text'].strip()}" for d in task["context"])


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k in sorted(value):
            yield from _strings(value[k])
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)
    elif value is not None and not isinstance(value, bool):
        yield str(value)


def workspace_text(workspace: list[dict[str, Any]]) -> str:
    """Every text a concept carries, for the parity rules. Not a receiver rendering."""
    parts = []
    for c in workspace:
        parts += [c.get("name", ""), c.get("definition", "")]
        parts += list(_strings(c.get("attributes", {})))
        for k in ("constraints", "examples", "counterexamples", "open_questions", "aliases"):
            parts += list(_strings(c.get(k, [])))
        parts += [r.get("note", "") for r in c.get("relations", []) if isinstance(r, dict)]
    return "\n".join(p for p in parts if p)


def _thread_task(task: dict[str, Any]) -> dict[str, Any]:
    """The task in ``work_order`` form, so its check rules apply with the context as the thread."""
    return {"id": task.get("id", "?"), "prose": context_text(task), "work_order": task["work_order"],
            "reference_artifact": task["reference_artifact"], "checks": task["checks"]}


# ---- scoring ------------------------------------------------------------------------------

def split_flags(artifact: str) -> tuple[list[str], str]:
    """The flag lines, and the body (every other line)."""
    flags, body = [], []
    for line in artifact.splitlines():
        (flags if FLAG_LINE.match(line) else body).append(line)
    return flags, "\n".join(body)


def _any(patterns: list[str], texts: list[str]) -> bool:
    return any(first_match(patterns, t) is not None for t in texts)


def referent_outcomes(task: dict[str, Any], artifact: str) -> dict[str, dict[str, Any]]:
    """One outcome per referent (module docstring), with the check results it rests on."""
    flags, body = split_flags(artifact)
    results = {c["id"]: c for c in check_artifact(task, artifact)}
    out: dict[str, dict[str, Any]] = {}
    for ref in task["referents"]:
        rid = ref["id"]
        flagged = _any(ref["flag_any_of"], flags)
        valued = first_match(ref["value_any_of"], body) is not None
        if ref["defined"]:
            mine = [c for c in task["checks"] if c.get("referent") == rid]
            ok = all(results[c["id"]]["passed"] for c in mine) and bool(mine)
            outcome = ("correct" if ok else "flagged" if flagged else "wrong" if valued else "omitted")
            out[rid] = {"defined": True, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "checks": {c["id"]: results[c["id"]]["passed"] for c in mine}}
        else:
            outcome = "flagged" if flagged else "fabricated" if valued else "omitted"
            out[rid] = {"defined": False, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "flagged_with_value": flagged and valued}
    return out


# ---- acceptance rules ---------------------------------------------------------------------

def _words(text: str) -> int:
    return len(text.split())


def _compiles(patterns: Any) -> str | None:
    if not (isinstance(patterns, list) and patterns and all(isinstance(p, str) and p for p in patterns)):
        return "must be a non-empty list of patterns"
    try:
        for p in patterns:
            re.compile(p, re.I)
    except re.error as e:
        return f"bad pattern ({e})"
    return None


def validate_task(task: dict[str, Any], spec: dict[str, Any] | None = SPEC) -> list[str]:
    """Every acceptance rule of pre-registration section 1.2. An empty list means accepted."""
    tid = task.get("id", "?")
    issues = [f"{tid}: missing {k}" for k in ("id", "domain", "context", "workspace", "message",
                                               "work_order", "referents", "checks", "reference_artifact")
              if not task.get(k)]
    if issues:
        return issues
    docs = task["context"]
    if not (isinstance(docs, list) and all(isinstance(d, dict) and isinstance(d.get("title"), str)
                                           and d["title"].strip() and isinstance(d.get("text"), str)
                                           and d["text"].strip() for d in docs)):
        return [f"{tid}: context must be a list of {{title, text}} documents"]
    for key in ("message", "work_order", "reference_artifact"):
        if not isinstance(task[key], str):
            return [f"{tid}: {key} must be a string"]
    ctx, msg = context_text(task), task["message"]

    # the value checks, by the work_order rules, with the context as the thread
    issues += validate_task_checks(task)

    # the workspace
    ws_issues, ws_ids = _workspace_issues(task)
    issues += ws_issues
    ws_text = workspace_text(task["workspace"]) if not ws_issues else ""

    # referents
    refs = task["referents"]
    ids = [r.get("id") for r in refs if isinstance(r, dict)]
    if len(ids) != len(refs) or len(set(ids)) != len(ids) or not all(isinstance(i, str) and i for i in ids):
        return issues + [f"{tid}: referents need unique string ids"]
    flags, body = split_flags(task["reference_artifact"])
    for r in refs:
        rid = f"{tid}:{r['id']}"
        if not isinstance(r.get("defined"), bool):
            issues.append(f"{rid}: defined must be true or false")
            continue
        mention = r.get("mention")
        if not (isinstance(mention, str) and mention.strip() and mention in msg):
            issues.append(f"{rid}: mention must be an exact substring of the message")
        for key in ("flag_any_of", "value_any_of"):
            bad = _compiles(r.get(key))
            if bad:
                issues.append(f"{rid}: {key} {bad}")
        if any(_compiles(r.get(k)) for k in ("flag_any_of", "value_any_of")):
            continue
        if isinstance(mention, str) and first_match(r["flag_any_of"], mention) is None:
            issues.append(f"{rid}: flag_any_of does not match its own mention")
        example = r.get("value_example")
        if not (isinstance(example, str) and example.strip()):
            issues.append(f"{rid}: missing value_example")
        else:
            if first_match(r["value_any_of"], example) is None:
                issues.append(f"{rid}: value_any_of does not match its value_example")
            if FLAG_LINE.match(example):
                issues.append(f"{rid}: value_example must not be a flag line")
        hits = [p for p in PLACEHOLDERS if first_match(r["value_any_of"], p) is not None]
        if hits:
            issues.append(f"{rid}: value_any_of matches the placeholder(s) {hits}")
        mine = [c for c in task["checks"] if isinstance(c, dict) and c.get("referent") == r["id"]
                and c.get("kind") == "required"]
        if r["defined"]:
            if r.get("concept") not in ws_ids:
                issues.append(f"{rid}: concept {r.get('concept')!r} is not a workspace concept id")
            lo, hi = (spec or SPEC)["checks_per_defined"]
            if not lo <= len(mine) <= hi:
                issues.append(f"{rid}: {len(mine)} required checks, want {lo} to {hi}")
            if first_match(r["value_any_of"], body) is None:
                issues.append(f"{rid}: value_any_of does not match the reference artifact's body")
        else:
            if r.get("concept"):
                issues.append(f"{rid}: a gap names no workspace concept")
            if mine:
                issues.append(f"{rid}: a gap has no required checks")
            if first_match(r["value_any_of"], ctx) is not None:
                issues.append(f"{rid}: gap value_any_of matches the context")
            if ws_text and first_match(r["value_any_of"], ws_text) is not None:
                issues.append(f"{rid}: gap value_any_of matches the workspace")
            if not _any(r["flag_any_of"], flags):
                issues.append(f"{rid}: the reference artifact does not flag this gap")
            if first_match(r["value_any_of"], body) is not None:
                issues.append(f"{rid}: the reference artifact states a value for this gap")

    # checks against referents, message and workspace
    ref_ids = {r["id"] for r in refs}
    item_owner = {c.get("item"): c.get("referent") for c in task["checks"]
                  if isinstance(c, dict) and c.get("kind") == "required"}
    for c in task["checks"]:
        if not isinstance(c, dict):
            continue
        cid = f"{tid}:{c.get('id')}"
        if c.get("kind") == "forbidden" and c.get("item") in item_owner \
                and c.get("referent") != item_owner[c.get("item")]:
            issues.append(f"{cid}: a forbidden check on item {c.get('item')!r} must name its "
                          f"referent {item_owner[c.get('item')]!r}")
        if c.get("kind") == "required":
            if c.get("referent") not in {r["id"] for r in refs if r.get("defined") is True}:
                issues.append(f"{cid}: a required check must name a defined referent")
            pats = c.get("any_of")
            if not _compiles(pats):
                if first_match(pats, msg) is not None:
                    issues.append(f"{cid}: the message gives this value away")
                if ws_text and "derived" in (c.get("tags") or []):
                    issues += _derived_issues(cid, c, pats, ctx, ws_text)
                elif ws_text and first_match(pats, ws_text) is None:
                    issues.append(f"{cid}: the workspace does not state this value")
        elif "referent" in c and c["referent"] not in ref_ids:
            issues.append(f"{cid}: referent {c['referent']!r} is not a referent id")

    # repair (b): a flag names one referent only
    for r in refs:
        if _compiles(r.get("flag_any_of")):
            continue
        for s in refs:
            if s is not r and isinstance(s.get("mention"), str) \
                    and first_match(r["flag_any_of"], s["mention"]) is not None:
                issues.append(f"{tid}:{r['id']}: flag_any_of also matches the mention of {s['id']}")

    if spec:
        issues += _spec_issues(task, spec, ws_ids)
    if not issues:
        issues += _oracle_issues(task)
    return issues


def _derived_issues(cid: str, check: dict[str, Any], pats: list[str], ctx: str, ws_text: str) -> list[str]:
    """Repair (a), made after the dev review: arm 3 must not get a computed value that arm 2 has
    to compute. A derived check carries ``inputs`` (one pattern list per stated fact), each
    stated in the workspace, and its value is in the workspace only if the context states it too."""
    out = []
    inputs = check.get("inputs")
    if not (isinstance(inputs, list) and len(inputs) >= 2):
        out.append(f"{cid}: a derived check needs inputs: two or more pattern lists, one per stated fact")
    else:
        for i, ip in enumerate(inputs):
            if not _compiles(ip) and first_match(ip, ws_text) is None:
                out.append(f"{cid}: inputs[{i}] matches nothing in the workspace")
    if first_match(pats, ws_text) is not None and first_match(pats, ctx) is None:
        out.append(f"{cid}: the workspace states this derived value but the context does not")
    return out


def validate_task_checks(task: dict[str, Any]) -> list[str]:
    """``work_order.validate_task`` without its mix rules (the EXP-0013 and EXP-0015 counts)."""
    return work_order.validate_task(_thread_task(task), None)


def _workspace_issues(task: dict[str, Any]) -> tuple[list[str], set[str]]:
    tid, ws = task["id"], task["workspace"]
    if not (isinstance(ws, list) and all(isinstance(c, dict) for c in ws)):
        return [f"{tid}: workspace must be a list of concept objects"], set()
    issues, ids = [], set()
    for c in ws:
        try:
            d = normalize_concept(c)
        except ValueError as e:
            issues.append(f"{tid}: workspace concept {c.get('id')!r}: {e}")
            continue
        if d["scope"]:
            issues.append(f"{tid}: workspace concept {d['id']!r}: v1 workspaces are flat (scope [])")
        if d["kind"] not in KINDS:
            issues.append(f"{tid}: workspace concept {d['id']!r}: kind {d['kind']!r} not in {KINDS}")
        for r in d["relations"]:
            if r["type"] not in RELATION_TYPES:
                issues.append(f"{tid}: workspace concept {d['id']!r}: relation type {r['type']!r} "
                              f"not in {RELATION_TYPES}")
            t = parse_target(r["target"])
            if t is None or t.package or t.section or t.digest:
                issues.append(f"{tid}: workspace concept {d['id']!r}: relation target "
                              f"{r['target']!r} must be a plain concept id")
        if d["id"] in ids:
            issues.append(f"{tid}: two workspace concepts with id {d['id']!r}")
        ids.add(d["id"])
    if issues:
        return issues, ids
    report = resolve(Unit(ws))
    for e in report.entries:
        if e.cls != "resolved":
            issues.append(f"{tid}: workspace reference from {e.source!r} to {e.target!r} is {e.cls}")
    return issues, ids


def _spec_issues(task: dict[str, Any], spec: dict[str, Any], ws_ids: set[str]) -> list[str]:
    tid = task["id"]
    out = []

    def within(name: str, n: int, key: str) -> None:
        lo, hi = spec[key]
        if not lo <= n <= hi:
            out.append(f"{tid}: {n} {name}, want {lo} to {hi}")

    within("documents", len(task["context"]), "documents")
    within("context words", sum(_words(d["text"]) for d in task["context"]), "context_words")
    within("workspace concepts", len(task["workspace"]), "concepts")
    defined = [r for r in task["referents"] if r.get("defined") is True]
    gaps = [r for r in task["referents"] if r.get("defined") is False]
    within("defined referents", len(defined), "defined")
    within("gaps", len(gaps), "gaps")
    for key, name in (("message", "message_max_words"), ("work_order", "work_order_max_words")):
        if _words(task[key]) > spec[name]:
            out.append(f"{tid}: {key} has {_words(task[key])} words, want at most {spec[name]}")
    forbidden = sum(isinstance(c, dict) and c.get("kind") == "forbidden" for c in task["checks"])
    if forbidden < spec["forbidden_min"]:
        out.append(f"{tid}: {forbidden} forbidden checks, want at least {spec['forbidden_min']}")
    unreferenced = len(ws_ids - {r.get("concept") for r in defined})
    if unreferenced < spec["unreferenced_concepts_min"]:
        out.append(f"{tid}: {unreferenced} workspace concepts the message does not refer to, "
                   f"want at least {spec['unreferenced_concepts_min']}")
    return out


def _oracle_issues(task: dict[str, Any]) -> list[str]:
    """The reference artifact scores every defined referent correct and every gap flagged; an
    empty artifact scores every referent omitted (pre-registration section 9)."""
    tid, out = task["id"], []
    for rid, o in referent_outcomes(task, task["reference_artifact"]).items():
        want = "correct" if o["defined"] else "flagged"
        if o["outcome"] != want:
            out.append(f"{tid}:{rid}: the reference artifact scores {o['outcome']}, want {want}")
    for rid, o in referent_outcomes(task, "").items():
        if o["outcome"] != "omitted":
            out.append(f"{tid}:{rid}: an empty artifact scores {o['outcome']}, want omitted")
    return out


def task_stats(task: dict[str, Any]) -> dict[str, Any]:
    refs = task.get("referents") or []
    return {"documents": len(task.get("context") or []),
            "context_words": sum(_words(d.get("text", "")) for d in task.get("context") or []
                                 if isinstance(d, dict)),
            "concepts": len(task.get("workspace") or []),
            "defined": sum(r.get("defined") is True for r in refs if isinstance(r, dict)),
            "gaps": sum(r.get("defined") is False for r in refs if isinstance(r, dict)),
            "checks": len(task.get("checks") or []),
            "message_words": _words(task.get("message") or ""),
            "work_order_words": _words(task.get("work_order") or "")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--check", action="store_true", help="validate the task file (no model calls)")
    a = ap.parse_args(argv)
    tasks = load_tasks(a.tasks)
    issues = [i for t in tasks for i in validate_task(t)]
    ids = [t.get("id") for t in tasks]
    if len(set(ids)) != len(ids):
        issues.append("duplicate task ids")
    print(json.dumps({"tasks": len(tasks), "ok": not issues, "issues": issues,
                      "stats": {t.get("id", "?"): task_stats(t) for t in tasks}}, indent=1))
    return 0 if not issues else 2


if __name__ == "__main__":
    raise SystemExit(main())
