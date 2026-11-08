"""Selected Fact Sets for the vNext benchmark: schema, checks, canonical hash, arms C and D.

**Status: PROPOSED benchmark infrastructure, PENDING the founder.** Written 2026-11-06 by runner
session 5 of Cycle 05 (``run-28617b6b``) for ``research/proposals/CONTEXT_SELECTION_VNEXT.md``
(§4.1 and §4.2) and taskbook v3.1 §11. Nothing here is a frozen evaluator, an approved protocol
rule or a measurement. It makes no model calls and touches no benchmark data.

A **Selected Fact Set** (SFS) is a sender's selection for one message, independent of any
rendering (proposal §4.1)::

    {"schema": "tbs.sfs/0.1", "task_id": "t01", "intent": "Ship the fix.",
     "facts": [{"id": "release-date", "statement": "The release date is 2026-11-10.",
                "key": "release date", "value": "2026-11-10", "status": "current",
                "role": "essential", "source": [{"document": "thread", "span": "..."}],
                "derived_from": [], "uncertain": false, "question": ""}]}

What this module provides:

- ``problems(sfs)``: the schema and the deterministic Coverage Verification rules of proposal §4.2
  (every ``derived_from`` id exists, at most one ``current`` fact per ``key``, every ``missing``
  fact carries a question), plus the valid input domain for text below. ``span_problems(sfs,
  context)`` checks that every ``source`` span occurs verbatim in the permitted context.
- ``sfs_digest(sfs)``: ``"sha256:"`` and 64 hex digits of the canonical JSON (``tbs.canonical``)
  of the normalised set, in which facts are sorted by id and ``source`` and ``derived_from`` are
  sorted, so the digest does not depend on the order the sender wrote them in.
- ``render_prose(sfs)`` (arm C) and ``render_packet(sfs)`` (arm D, a ``tbs.packet/0.2`` built by
  the product's own ``tbs.packet02.build`` and rendered by its ``render_markdown``), both from the
  same facts in the same order.
- ``identity(sfs, prose, packet_json, packet_markdown)``: the C/D fact-identity check. Each
  delivered text must be byte for byte the canonical rendering of the SFS, so neither arm carries
  anything the renderers do not write (the packet's JSON-only fields included). And the facts read
  back **from each delivered text alone** must equal the SFS's rendered facts, in order, with
  nothing more and nothing less: from the prose by a strict, total parser (``parse_prose``); from
  arm D's markdown, the text its receiver reads, by a strict, total parser (``parse_markdown``,
  added by runner session 9 for review finding F1 of ``research/review/c05/vnext-infra/REVIEW.md``);
  and from the packet JSON by the product's verifying loader (``parse_packet``). A renderer fault
  that drops, adds or changes a rendered field in any of the three fails the check. The parsers
  read each field from its position in the layout. Whether a receiver reads a statement shaped
  like markdown (``### ...``, ``- status: ...``) as structure is not something a parser can check:
  that is preregistration proposal §12 item 18, for the founder.

Choices this module makes where the proposal is open (each one is for the founder and the
preregistration to confirm or change):

1. **What is rendered.** Each fact's ``statement``, ``key``, ``status``, ``role``, ``uncertain``
   and ``question``. ``value`` must occur verbatim in ``statement``, so the statement carries it.
   ``source`` and ``derived_from`` are the sender's provenance: checked before rendering, not
   rendered in either arm. The fact ids are not rendered either: arm D numbers its concepts
   ``f1``, ``f2``, ... in rendering order, so no sender-chosen id carries content into one arm only.
2. **Rendering order** (both arms): by role (``ROLE_ORDER``), then status (``STATUS_ORDER``), then
   key, then id.
3. **Statuses and roles** are proposal §4.1's vocabularies. ``role: missing`` if and only if
   ``status: unknown``; a ``missing`` fact has a question and no value, every other fact has no
   question; ``uncertain: true`` only on ``role: inference``.
4. **Sources.** A list of distinct ``{document, span}``. It may be empty only for a ``missing``
   fact or for a derived **inference** (``role: inference`` with ``derived_from``; proposal §6:
   "Derived values need ``derived_from``"), so a fact no source states is always labelled as the
   sender's inference. Such a fact must be **grounded**: every fact it is derived from is a fact
   with a source, or a grounded inference, and none is ``missing``. A sender's answer to an elicitation question
   cites the document that records the answers, so one span rule covers both (the proposal's
   "sender answers"; the proposal would let their source be empty). A fact with a ``value`` and a
   source, unless it is an inference, must have its value verbatim in at least one cited span
   (§4.1: "the value as written in the source"); a value occurs only as a whole token (``occurs``),
   in its statement as in a span. Span matching is exact: case, whitespace and
   punctuation as in the source (proposal §6 leaves the strictness open). The checks bound what a
   fact may cite, not what it may claim: whether a span supports its statement, and whether a
   derived value follows from its inputs, are not checked.
5. **Valid input domain** (taskbook §5's lesson from the values 0.2 F1 defect, where line
   separators inside a value forged records). Every **rendered** text field (the intent and each
   fact's ``statement``, ``key``, ``value`` and ``question``) and every document id is one line
   with no leading or trailing whitespace; no character ``str.splitlines`` breaks on (LF, CR, VT,
   FF, FS, GS, RS, NEL, U+2028, U+2029), no other C0 or C1 control character, no invisible format
   character (Unicode category Cf: zero-width, bidirectional controls, tags, U+FEFF), no lone
   surrogate; and no ``[[`` or ``]]``, which TBS reserves for references. A ``key`` also has no
   ``,`` or ``:`` (the prose parser needs them) and is not of the form ``fact N`` (arm D's name
   for a fact without a key). Spans are never rendered, so a span may be any non-empty text
   without a lone surrogate, line breaks included, to match a document verbatim. Input outside the
   domain is refused, never silently changed. Two current facts for one key are refused when the
   keys are equal after case folding and collapsing whitespace.

    python3 -m research.benchmarks.vnext_harness check SFS.json [--context DIR]
"""

from __future__ import annotations

import copy
import json
import re
import unicodedata
from collections import Counter
from typing import Any, Mapping, Sequence

from tbs import packet02
from tbs.canonical import digest, is_slug
from tbs.resolver import Unit

SCHEMA = "tbs.sfs/0.1"
TOP_FIELDS = ("schema", "task_id", "intent", "facts")
FACT_FIELDS = ("id", "statement", "key", "value", "status", "role", "source", "derived_from",
               "uncertain", "question")
SOURCE_FIELDS = ("document", "span")

STATUSES = ("current", "historical", "rejected", "superseded", "hypothetical", "unknown")
ROLES = ("essential", "background", "dependency", "constraint", "missing", "inference")
ROLE_ORDER = ("essential", "constraint", "dependency", "inference", "background", "missing")
STATUS_ORDER = ("current", "hypothetical", "unknown", "superseded", "historical", "rejected")

#: The words both arms use for a status (prose lead-in; packet ``status`` attribute).
STATUS_WORDS = {
    "current": "Current",
    "hypothetical": "Hypothetical, not decided",
    "unknown": "Unknown",
    "superseded": "Superseded, do not use",
    "historical": "Historical, no longer in force",
    "rejected": "Rejected, do not use",
}
#: The sentence that opens each role's paragraph in the prose arm.
ROLE_INTRO = {
    "essential": "What you need to know:",
    "constraint": "Rules to keep to:",
    "dependency": "What this depends on:",
    "inference": "What the sender inferred:",
    "background": "Background, for context only:",
    "missing": "Still unknown; ask before acting:",
}
UNCERTAIN_WORDS = "uncertain"
ASK = "Ask: "
#: The fields of a fact that the arms render, in the order of a rendered-fact tuple.
RENDERED_FIELDS = ("statement", "key", "status", "role", "uncertain", "question")

#: Every character ``str.splitlines`` treats as a line boundary (as code points, never escapes).
LINE_BREAKS = frozenset(chr(c) for c in (0x0A, 0x0B, 0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x85,
                                         0x2028, 0x2029))
_KEYLESS_NAME = re.compile(r"fact [0-9]+")


# ---------------------------------------------------------------------------- the input domain
def text_problem(value: Any, *, empty_ok: bool = False) -> str:
    """Why ``value`` is outside the valid input domain for SFS text, or ``""``."""
    if not isinstance(value, str):
        return "is not a string"
    if not value:
        return "" if empty_ok else "is empty"
    for ch in value:
        o = ord(ch)
        if ch in LINE_BREAKS:
            return f"contains a line break (U+{o:04X})"
        if o < 0x20 or 0x7F <= o <= 0x9F:
            return f"contains a control character (U+{o:04X})"
        if 0xD800 <= o <= 0xDFFF:
            return f"contains a lone surrogate (U+{o:04X})"
        if unicodedata.category(ch) == "Cf":
            return f"contains an invisible format character (U+{o:04X})"
    if value != value.strip():
        return "has leading or trailing whitespace"
    if "[[" in value or "]]" in value:
        return "contains [[ or ]], which TBS reserves for references"
    return ""


def span_problem(value: Any) -> str:
    """Why ``value`` cannot be a source span, or ``""``. Spans are never rendered, so any
    non-empty text is allowed, line breaks included, except a lone surrogate (no UTF-8 form)."""
    if not isinstance(value, str):
        return "is not a string"
    if not value:
        return "is empty"
    bad = [ch for ch in value if 0xD800 <= ord(ch) <= 0xDFFF]
    return f"contains a lone surrogate (U+{ord(bad[0]):04X})" if bad else ""


def key_form(key: str) -> str:
    """The form in which two keys count as the same: NFKC-normalised, case folded, whitespace
    collapsed."""
    return " ".join(unicodedata.normalize("NFKC", key).casefold().split())


def _word_char(ch: str) -> bool:
    """A letter, a combining mark or a number (Unicode categories L*, M* and N*)."""
    return unicodedata.category(ch)[0] in "LMN"


def occurs(value: str, text: str) -> bool:
    """Whether ``value`` occurs verbatim in ``text`` as a whole token: an occurrence whose first
    (last) character is a word character (``_word_char``: a letter, a combining mark or a number)
    counts only if the character before (after) it is not one, so the value ``2`` does not occur
    in ``2026``, and ``Dana`` does not occur in ``Dana`` followed by a combining acute accent
    (review F8 of ``research/review/c05/vnext-infra/REVIEW.md``; ``str.isalnum`` is false for
    combining marks)."""
    start = text.find(value)
    while start >= 0:
        end = start + len(value)
        before_ok = start == 0 or not (_word_char(text[start - 1]) and _word_char(value[0]))
        after_ok = end == len(text) or not (_word_char(text[end]) and _word_char(value[-1]))
        if before_ok and after_ok:
            return True
        start = text.find(value, start + 1)
    return False


# ---------------------------------------------------------------------------- schema and rules
def problems(sfs: Any) -> list[str]:
    """Every schema and Coverage Verification problem of ``sfs``; empty means valid."""
    if not isinstance(sfs, Mapping):
        return ["an SFS is a JSON object"]
    out: list[str] = []
    if not all(isinstance(k, str) for k in sfs):  # fix check vnext-infra-fixes3 F3: sorted() would raise
        return ["SFS field names must be text"]
    if sorted(sfs) != sorted(TOP_FIELDS):
        out.append(f"SFS fields must be {list(TOP_FIELDS)}; got {sorted(sfs)}")
    if sfs.get("schema") != SCHEMA:
        out.append(f"schema must be {SCHEMA!r}")
    if not is_slug(sfs.get("task_id")):
        out.append("task_id must be a slug")
    p = text_problem(sfs.get("intent"))
    if p:
        out.append(f"intent {p}")
    facts = sfs.get("facts")
    if not isinstance(facts, list) or not facts:
        out.append("facts must be a non-empty list")
        return out
    ids: list[str] = []
    for i, f in enumerate(facts):
        where = f"fact {i}"
        if not isinstance(f, Mapping):
            out.append(f"{where} is not an object")
            continue
        if isinstance(f.get("id"), str):
            where = f"fact {f['id']!r}"
            ids.append(f["id"])
        out += [f"{where}: {p}" for p in _fact_problems(f)]
    dupes = sorted(x for x, n in Counter(ids).items() if n > 1)
    if dupes:
        out.append(f"duplicate fact ids: {dupes}")
    if out:
        return out
    out += _set_problems(facts)
    return out


def _fact_problems(f: Mapping[str, Any]) -> list[str]:
    out: list[str] = []
    if not all(isinstance(k, str) for k in f):  # fix check vnext-infra-fixes3 F3
        return ["field names must be text"]
    if sorted(f) != sorted(FACT_FIELDS):
        return [f"fields must be {list(FACT_FIELDS)}; got {sorted(f)}"]
    if not is_slug(f["id"]):
        out.append("id must be a slug")
    for name, empty_ok in (("statement", False), ("key", True), ("value", True), ("question", True)):
        p = text_problem(f[name], empty_ok=empty_ok)
        if p:
            out.append(f"{name} {p}")
    if out:
        return out
    if f["status"] not in STATUSES:
        out.append(f"status must be one of {list(STATUSES)}")
    if f["role"] not in ROLES:
        out.append(f"role must be one of {list(ROLES)}")
    if not isinstance(f["uncertain"], bool):
        out.append("uncertain must be true or false")
    key, value = f["key"], f["value"]
    if key and ("," in key or ":" in key):
        out.append("key must not contain ',' or ':'")
    if key and _KEYLESS_NAME.fullmatch(key):
        out.append("key must not have the form 'fact N' (arm D's name for a fact without a key)")
    if value and not key:
        out.append("a value needs the key it belongs to")
    if value and not occurs(value, f["statement"]):
        out.append("value must occur verbatim in statement")
    missing = f["role"] == "missing"
    if missing != (f["status"] == "unknown"):
        out.append("role 'missing' goes with status 'unknown', and only with it")
    if missing and not f["question"]:
        out.append("a missing fact needs a question")
    if missing and value:
        out.append("a missing fact has no value")
    if not missing and f["question"]:
        out.append("only a missing fact carries a question")
    if f["uncertain"] is True and f["role"] != "inference":
        out.append("uncertain: true is only for role 'inference'")
    src = f["source"]
    if not isinstance(src, list):
        out.append("source must be a list")
    else:
        seen: set[tuple[str, str]] = set()
        for j, s in enumerate(src):
            if (not isinstance(s, Mapping) or not all(isinstance(k, str) for k in s)  # F3 of that check
                    or sorted(s) != sorted(SOURCE_FIELDS)):
                out.append(f"source {j} must be {{document, span}}")
                continue
            p = text_problem(s["document"])
            if p:
                out.append(f"source {j} document {p}")
            p = span_problem(s["span"])
            if p:
                out.append(f"source {j} span {p}")
            if isinstance(s["document"], str) and isinstance(s["span"], str):
                if (s["document"], s["span"]) in seen:
                    out.append(f"source {j} repeats an earlier source")
                seen.add((s["document"], s["span"]))
    der = f["derived_from"]
    if not isinstance(der, list) or not all(isinstance(x, str) for x in der):
        out.append("derived_from must be a list of fact ids")
    elif len(set(der)) != len(der):
        out.append("derived_from lists an id twice")
    if (isinstance(src, list) and isinstance(der, list) and not src and not missing
            and not (f["role"] == "inference" and der)):
        out.append("source may be empty only for a missing fact or a derived inference")
    if (value and isinstance(src, list) and src and f["role"] != "inference"
            and not any(isinstance(s, Mapping) and isinstance(s.get("span"), str)
                        and occurs(value, s["span"]) for s in src)):
        out.append("value must occur verbatim in at least one cited span")
    return out


def _set_problems(facts: Sequence[Mapping[str, Any]]) -> list[str]:
    out: list[str] = []
    by_id = {f["id"]: f for f in facts}
    for f in facts:
        for d in f["derived_from"]:
            if d == f["id"]:
                out.append(f"fact {f['id']!r} is derived from itself")
            elif d not in by_id:
                out.append(f"fact {f['id']!r} is derived from unknown fact {d!r}")
    if not out:
        cycle = _cycle(by_id)
        if cycle:
            out.append(f"derived_from has a cycle: {' -> '.join(cycle)}")
    if not out:
        grounded = _grounded(by_id)
        for f in facts:
            if f["role"] != "missing" and not f["source"] and f["id"] not in grounded:
                out.append(f"fact {f['id']!r} has no source and is not derived only from facts "
                           f"that rest on sources")
    current: dict[str, list[str]] = {}
    for f in facts:
        if f["key"] and f["status"] == "current":
            current.setdefault(key_form(f["key"]), []).append(f["id"])
    for key, which in sorted(current.items()):
        if len(which) > 1:
            out.append(f"key {key!r} has {len(which)} current facts: {sorted(which)}")
    return out


def _grounded(by_id: Mapping[str, Mapping[str, Any]]) -> set[str]:
    """Facts that rest on sources: a non-missing fact with a source, or a non-missing derived fact
    whose every input is grounded. One iterative depth-first pass, linear in facts and links. A
    link back into the current path (a cycle, which ``problems`` refuses before this runs) counts
    as not grounded, so the pass ends on any graph."""
    memo: dict[str, bool] = {}
    for start in sorted(by_id):
        if start in memo:
            continue
        active = {start}
        stack = [(start, iter(by_id[start]["derived_from"]))]
        while stack:
            n, links = stack[-1]
            nxt = next(links, None)
            if nxt is None:
                stack.pop()
                active.discard(n)
                f = by_id[n]
                memo[n] = f["role"] != "missing" and bool(
                    f["source"] or (f["derived_from"]
                                    and all(memo.get(d, False) for d in f["derived_from"])))
            elif nxt not in memo and nxt not in active and nxt in by_id:
                active.add(nxt)
                stack.append((nxt, iter(by_id[nxt]["derived_from"])))
    return {n for n, ok in memo.items() if ok}


def _cycle(by_id: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """A cycle in ``derived_from`` as a path, or ``[]``. Iterative, so long chains do not hit the
    recursion limit."""
    state: dict[str, int] = {}
    for start in sorted(by_id):
        if start in state:
            continue
        path = [start]
        stack = [iter(sorted(by_id[start]["derived_from"]))]
        state[start] = 1
        while stack:
            nxt = next(stack[-1], None)
            if nxt is None:
                state[path.pop()] = 2
                stack.pop()
            elif state.get(nxt) == 1:
                return path[path.index(nxt):] + [nxt]
            elif nxt not in state:
                state[nxt] = 1
                path.append(nxt)
                stack.append(iter(sorted(by_id[nxt]["derived_from"])))
    return []


def span_problems(sfs: Mapping[str, Any], context: Mapping[str, str]) -> list[str]:
    """Every ``source`` span that does not occur verbatim in its document of ``context``
    (document id to text). Exact match: case, whitespace and punctuation as written."""
    out = []
    for f in sfs["facts"]:
        for s in f["source"]:
            doc = context.get(s["document"])
            if doc is None:
                out.append(f"fact {f['id']!r}: document {s['document']!r} is not in the context")
            elif s["span"] not in doc:
                out.append(f"fact {f['id']!r}: span not found verbatim in {s['document']!r}: "
                           f"{s['span'][:60]!r}")
    return out


def verify(sfs: Any, context: Mapping[str, str] | None = None) -> list[str]:
    """``problems`` and, when ``context`` is given and the set is well formed, ``span_problems``."""
    out = problems(sfs)
    if not out and context is not None:
        out = span_problems(sfs, context)
    return out


# ---------------------------------------------------------------------------- canonical form
def normalized(sfs: Mapping[str, Any]) -> dict[str, Any]:
    """The canonical form: facts sorted by id, each fact's ``source`` and ``derived_from`` sorted,
    fields as in the schema. Raises ``ValueError`` on an invalid set."""
    bad = problems(sfs)
    if bad:
        raise ValueError("invalid SFS: " + "; ".join(bad[:5]))
    facts = []
    for f in sorted(sfs["facts"], key=lambda f: f["id"]):
        g = {k: copy.deepcopy(f[k]) for k in FACT_FIELDS}
        g["source"] = sorted(({"document": s["document"], "span": s["span"]} for s in f["source"]),
                             key=lambda s: (s["document"], s["span"]))
        g["derived_from"] = sorted(f["derived_from"])
        facts.append(g)
    return {"schema": sfs["schema"], "task_id": sfs["task_id"], "intent": sfs["intent"],
            "facts": facts}


def sfs_digest(sfs: Mapping[str, Any]) -> str:
    """The SFS's digest: ``tbs.canonical.digest`` of ``normalized(sfs)``."""
    return digest(normalized(sfs))


def ordered_facts(sfs: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The facts in rendering order (choice 2), from the canonical form."""
    return sorted(normalized(sfs)["facts"],
                  key=lambda f: (ROLE_ORDER.index(f["role"]), STATUS_ORDER.index(f["status"]),
                                 f["key"], f["id"]))


def rendered_facts(sfs: Mapping[str, Any]) -> list[tuple[Any, ...]]:
    """What both arms must carry: one ``RENDERED_FIELDS`` tuple per fact, in rendering order."""
    return [tuple(f[k] for k in RENDERED_FIELDS) for f in ordered_facts(sfs)]


# ---------------------------------------------------------------------------- arm C: prose
def render_prose(sfs: Mapping[str, Any]) -> str:
    """Arm C: the intent, then one paragraph per role present (in ``ROLE_ORDER``), opened by its
    ``ROLE_INTRO`` sentence, with one line per fact: its status in words, ``, on KEY`` when it
    has a key, ``, uncertain`` for an uncertain inference, then ``: `` and the statement. A
    missing fact's next line is ``Ask: `` and its question. No headings, bullets, ids or hash."""
    facts = ordered_facts(sfs)
    paragraphs = [sfs["intent"]]
    for role in ROLE_ORDER:
        mine = [f for f in facts if f["role"] == role]
        if not mine:
            continue
        lines = [ROLE_INTRO[role]]
        for f in mine:
            lines.append(_prose_line(f))
            if role == "missing":
                lines.append(ASK + f["question"])
        paragraphs.append("\n".join(lines))
    return "\n\n".join(paragraphs) + "\n"


def _prose_line(f: Mapping[str, Any]) -> str:
    lead = STATUS_WORDS[f["status"]]
    if f["key"]:
        lead += ", on " + f["key"]
    if f["uncertain"]:
        lead += ", " + UNCERTAIN_WORDS
    return lead + ": " + f["statement"]


def parse_prose(text: str) -> tuple[str, list[tuple[Any, ...]], list[str]]:
    """Read arm C back: ``(intent, facts, problems)``. The parser is strict and total: every line
    must be the intent, a role's opening sentence, a fact line or (after a missing fact) its
    ``Ask:`` line, in the layout ``render_prose`` writes. Anything else is a problem."""
    probs: list[str] = []
    if not text.endswith("\n") or text.endswith("\n\n"):
        probs.append("the text must end with exactly one newline")
    paragraphs = text[:-1].split("\n\n") if text.endswith("\n") else text.split("\n\n")
    intent = paragraphs[0] if paragraphs else ""
    if "\n" in intent or not intent:
        probs.append("the first paragraph must be the one-line intent")
    facts: list[tuple[Any, ...]] = []
    seen: list[str] = []
    intros = {v: k for k, v in ROLE_INTRO.items()}
    for n, para in enumerate(paragraphs[1:], 2):
        lines = para.split("\n")
        role = intros.get(lines[0])
        if role is None:
            probs.append(f"paragraph {n} does not open with a role sentence: {lines[0][:60]!r}")
            continue
        if role in seen or (seen and ROLE_ORDER.index(role) < ROLE_ORDER.index(seen[-1])):
            probs.append(f"paragraph {n}: role {role!r} is repeated or out of order")
        seen.append(role)
        body = lines[1:]
        if not body:
            probs.append(f"paragraph {n} ({role}) has no facts")
        step = 2 if role == "missing" else 1
        if len(body) % step:
            probs.append(f"paragraph {n} (missing): a fact line without its Ask line")
            continue
        for j in range(0, len(body), step):
            parsed = _parse_prose_line(body[j])
            if parsed is None:
                probs.append(f"paragraph {n}: not a fact line: {body[j][:60]!r}")
                continue
            status, key, uncertain, statement = parsed
            question = ""
            if step == 2:
                if not body[j + 1].startswith(ASK) or len(body[j + 1]) == len(ASK):
                    probs.append(f"paragraph {n}: expected an Ask line: {body[j + 1][:60]!r}")
                    continue
                question = body[j + 1][len(ASK):]
            facts.append((statement, key, status, role, uncertain, question))
    return intent, facts, probs


def _parse_prose_line(line: str) -> tuple[str, str, bool, str] | None:
    for status, words in sorted(STATUS_WORDS.items(), key=lambda kv: -len(kv[1])):
        if not line.startswith(words):
            continue
        rest = line[len(words):]
        key = ""
        if rest.startswith(", on "):
            rest = rest[len(", on "):]
            cut = min([i for i in (rest.find(","), rest.find(":")) if i >= 0], default=-1)
            if cut <= 0:
                return None
            key, rest = rest[:cut], rest[cut:]
        uncertain = rest.startswith(", " + UNCERTAIN_WORDS + ": ")
        if uncertain:
            rest = rest[len(", " + UNCERTAIN_WORDS):]
        if not rest.startswith(": ") or len(rest) == 2:
            return None
        return status, key, uncertain, rest[2:]
    return None


# ---------------------------------------------------------------------------- arm D: TBS packet
def _concepts(sfs: Mapping[str, Any]) -> list[dict[str, Any]]:
    out = []
    for n, f in enumerate(ordered_facts(sfs), 1):
        attributes: dict[str, str] = {}
        if f["uncertain"]:
            attributes["certainty"] = UNCERTAIN_WORDS
        attributes["role"] = f["role"]
        attributes["status"] = STATUS_WORDS[f["status"]]
        out.append({"id": f"f{n}", "name": f["key"] or f"fact {n}",
                    "kind": "constraint" if f["role"] == "constraint" else "term",
                    "definition": f["statement"], "attributes": attributes,
                    "open_questions": [f["question"]] if f["question"] else []})
    return out


def render_packet(sfs: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """Arm D: ``(packet, markdown)``. The packet is a ``tbs.packet/0.2`` built by
    ``tbs.packet02.build`` over one concept per fact (id ``fN`` in rendering order; name the key,
    or ``fact N`` without one; kind ``constraint`` for a constraint, else ``term``; definition the
    statement; attributes ``status`` in the same words as arm C, ``role``, and ``certainty:
    uncertain`` for an uncertain inference; a missing fact's question as its open question), every
    concept a primary, in order. The markdown is ``tbs.packet02.render_markdown`` of it."""
    concepts = _concepts(sfs)
    doc = packet02.build(Unit(concepts), sfs["intent"], [c["id"] for c in concepts])
    return doc, packet02.render_markdown(doc)


def parse_packet(packet_json: str, packet_markdown: str) -> tuple[str, list[tuple[Any, ...]], list[str]]:
    """Read arm D back: ``(intent, facts, problems)``. The JSON must load and verify with
    ``tbs.packet02.load`` (digests, closure, resolution, status), the markdown must be exactly
    its ``render_markdown``, and each concept must have the field types, kind, name, attributes and
    questions ``render_packet`` writes. A concept's ``confidence``, ``source`` and ``version`` are not
    compared here; ``identity``'s byte check of the packet JSON covers them (fix check
    ``vnext-infra-fixes3`` F4). Total: any input gives problems, never an exception (its F1 to F3)."""
    if not isinstance(packet_json, str) or not isinstance(packet_markdown, str):
        return "", [], ["the packet JSON and its markdown must be text"]
    try:
        doc = packet02.load(packet_json)
    except (ValueError, RecursionError) as e:   # PacketError is a ValueError; json.loads can raise
        return "", [], [f"the packet does not load: {e}"]   # ValueError itself (check FY1)
    shape = _concept_type_problems(doc)
    if shape:
        return "", [], shape
    try:
        return _read_packet(doc, packet_markdown)
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as e:  # its F1: last guard
        return "", [], [f"the packet is not in the form render_packet writes ({type(e).__name__})"]


def _concept_type_problems(doc: Any) -> list[str]:
    """The field types ``parse_packet`` and ``render_markdown`` rely on and ``packet02.load`` does not
    check (fix check ``vnext-infra-fixes3`` F1: a list of attributes passed ``load``'s digests)."""
    concepts = doc.get("concepts") if isinstance(doc, Mapping) else None
    if not isinstance(concepts, list):
        return ["the packet's concepts are not a list"]
    out: list[str] = []
    for i, c in enumerate(concepts):
        if not isinstance(c, Mapping):
            out.append(f"concept {i} is not an object")
            continue
        where = f"concept {c['id']!r}" if isinstance(c.get("id"), str) else f"concept {i}"
        a = c.get("attributes")
        if not isinstance(a, Mapping) or not all(isinstance(k, str) for k in a):
            out.append(f"{where}: attributes must be an object with text keys")
        for name in ("id", "name", "kind", "definition"):
            if not isinstance(c.get(name), str):
                out.append(f"{where}: {name} must be text")
        q = c.get("open_questions")
        if not isinstance(q, list) or not all(isinstance(x, str) for x in q):
            out.append(f"{where}: open_questions must be a list of texts")
    return out


def _read_packet(doc: Mapping[str, Any], packet_markdown: str) -> tuple[str, list[tuple[Any, ...]], list[str]]:
    probs: list[str] = []
    if packet02.render_markdown(doc) != packet_markdown:
        probs.append("the markdown is not the rendering of the packet")
    if doc["imports"] or doc["mentions"] or doc["notes"] or doc["closure"]["left_out"]:
        probs.append("the packet has imports, mentions, notes or left-out entries")
    if doc["sender"] or doc["receiver"]:
        probs.append("the packet names a sender or receiver, which its markdown would show")
    ids = [c["id"] for c in doc["concepts"]]
    if ids != [f"f{n}" for n in range(1, len(ids) + 1)] or doc["primary"] != ids:
        probs.append("concepts must be f1..fN, all primary, in order")
    words = {v: k for k, v in STATUS_WORDS.items()}
    facts: list[tuple[Any, ...]] = []
    for n, c in enumerate(doc["concepts"], 1):
        a = dict(c["attributes"])
        role, raw_status = a.pop("role", None), a.pop("status", None)
        status = words.get(raw_status) if isinstance(raw_status, str) else None
        certainty = a.pop("certainty", None)
        if not isinstance(role, str) or not (certainty is None or isinstance(certainty, str)):
            probs.append(f"concept {c['id']!r} is not in the form render_packet writes")
            continue
        if (a or role not in ROLES or status is None or certainty not in (None, UNCERTAIN_WORDS)
                or c["scope"] or c["aliases"] or c["relations"] or c["constraints"]
                or c["examples"] or c["counterexamples"] or len(c["open_questions"]) > 1
                or c["kind"] != ("constraint" if role == "constraint" else "term")):
            probs.append(f"concept {c['id']!r} is not in the form render_packet writes")
            continue
        key = "" if c["name"] == f"fact {n}" else c["name"]
        question = c["open_questions"][0] if c["open_questions"] else ""
        facts.append((c["definition"], key, status, role, certainty == UNCERTAIN_WORDS, question))
    return doc["intent"], facts, probs


#: The fixed lines ``tbs.packet02.render_markdown`` writes for a packet ``render_packet`` builds.
MD_TITLE = "# TBS Packet: "
MD_CLARIFY = "## Clarify before acting"
MD_CONCEPTS = "## Concepts"
MD_STATUS = {"- status: **ready**": "ready", "- status: **needs_clarification**": "needs_clarification"}
_MD_HASH = re.compile(r"- hash: `(sha256:[0-9a-f]{64})`")
_MD_QUESTION = re.compile(r"- \[(f[1-9][0-9]*)\] (.+)")
_MD_ROLE = "- role: "
_MD_STATUS_WORDS = "- status: "
_MD_CERTAINTY = "- certainty: " + UNCERTAIN_WORDS


def parse_markdown(text: str, packet_hash: str | None = None) -> tuple[str, list[tuple[Any, ...]], list[str]]:
    """Read arm D's delivered text (its markdown) back: ``(intent, facts, problems)``.

    Strict and total, like ``parse_prose``: every line must be the one ``tbs.packet02.
    render_markdown`` writes there for a packet ``render_packet`` builds, and anything else is a
    problem. The layout: the title ``# TBS Packet: `` and the intent; a blank line; the status line
    (``ready``, or ``needs_clarification`` exactly when there is a Clarify section); the hash line;
    a blank line; when a fact is missing, ``## Clarify before acting``, one ``- [fN] question`` line
    per question in concept order, and a blank line; ``## Concepts``; then one block per concept,
    blocks separated by one blank line: the heading ``### NAME `fN` · KIND`` (NAME the key, or
    ``fact N`` for a fact without one; KIND ``constraint`` for a constraint, else ``term``), the
    definition line (the statement), and the attribute lines (``- certainty: uncertain`` for an
    uncertain inference, then ``- role: ROLE`` and ``- status: WORDS``). The text ends with one
    newline. Each field is read from its position, so a statement shaped like a heading or an
    attribute line is read as the statement it is. ``packet_hash``, when given, is the hash the hash
    line must show. Added by runner session 9 (2026-11-06) for review finding F1 of
    ``research/review/c05/vnext-infra/REVIEW.md``."""
    if not isinstance(text, str):
        return "", [], ["the markdown is not text"]
    probs: list[str] = []
    if not text.endswith("\n") or text.endswith("\n\n"):
        probs.append("the markdown must end with exactly one newline")
    lines = (text[:-1] if text.endswith("\n") else text).split("\n")
    if not lines[0].startswith(MD_TITLE) or lines[0] == MD_TITLE:
        return "", [], probs + [f"line 1 is not the title with the intent: {lines[0][:60]!r}"]
    intent = lines[0][len(MD_TITLE):]
    status = MD_STATUS.get(lines[2]) if len(lines) > 2 else None
    shown = _MD_HASH.fullmatch(lines[3]) if len(lines) > 3 else None
    if lines[1:2] != [""] or status is None or shown is None or lines[4:5] != [""]:
        return intent, [], probs + ["lines 2 to 5 are not a blank line, the status line, the hash "
                                    "line and a blank line"]
    if packet_hash is not None and shown.group(1) != packet_hash:
        probs.append("the hash line does not show the packet's hash")
    i = 5
    questions: list[tuple[str, str]] = []
    clarify = i < len(lines) and lines[i] == MD_CLARIFY
    if clarify:
        i += 1
        while i < len(lines) and lines[i] != "":
            q = _MD_QUESTION.fullmatch(lines[i])
            if q is None:
                probs.append(f"line {i + 1} is not a '- [fN] question' line: {lines[i][:60]!r}")
            else:
                questions.append((q.group(1), q.group(2)))
            i += 1
        if not questions:
            probs.append("the Clarify section lists no question")
        i += 1
    if (status == "needs_clarification") != clarify:
        probs.append(f"the status line says {status!r}, which does not fit the "
                     + ("Clarify section" if clarify else "missing Clarify section"))
    if i >= len(lines) or lines[i] != MD_CONCEPTS:
        return intent, [], probs + [f"line {i + 1} is not {MD_CONCEPTS!r}"]
    blocks: list[list[str]] = [[]]
    for line in lines[i + 1:]:
        if line == "":
            blocks.append([])
        else:
            blocks[-1].append(line)
    words = {v: k for k, v in STATUS_WORDS.items()}
    facts: list[list[Any]] = []
    labels: dict[str, int] = {}
    for n, block in enumerate(blocks, 1):
        where = f"concept block {n}"
        if len(block) < 4:
            probs.append(f"{where} has {len(block)} line(s); a block is a heading, a definition and "
                         f"at least two attribute lines")
            continue
        heading, definition, attrs = block[0], block[1], block[2:]
        kind = next((k for k in ("term", "constraint") if heading.endswith(f" `f{n}` · {k}")), None)
        name = heading[len("### "):len(heading) - len(f" `f{n}` · {kind}")] if kind else ""
        if not heading.startswith("### ") or not name:
            probs.append(f"{where} does not open with the heading of concept f{n}: {heading[:60]!r}")
            continue
        uncertain = attrs[0] == _MD_CERTAINTY
        rest = attrs[1:] if uncertain else attrs
        role = status_of = None
        if len(rest) == 2 and rest[0].startswith(_MD_ROLE) and rest[1].startswith(_MD_STATUS_WORDS):
            role = rest[0][len(_MD_ROLE):]
            status_of = words.get(rest[1][len(_MD_STATUS_WORDS):])
        if role not in ROLES or status_of is None or kind != ("constraint" if role == "constraint"
                                                              else "term"):
            probs.append(f"{where} (f{n}): its kind and attribute lines are not the form "
                         f"render_packet writes")
            continue
        labels[f"f{n}"] = len(facts)
        facts.append([definition, "" if name == f"fact {n}" else name, status_of, role, uncertain, ""])
    known = {f"f{n}": n for n in range(1, len(blocks) + 1)}   # no int() of a label: total
    asked = [label for label, _q in questions]
    order = [known[label] for label in asked if label in known]
    if len(set(asked)) != len(asked) or order != sorted(order):
        probs.append("the Clarify section's questions are repeated or not in concept order")
    for label, q in questions:
        if label not in labels:
            probs.append(f"the Clarify section names {label}, which is not a concept read here")
        else:
            facts[labels[label]][5] = q
    return intent, [tuple(f) for f in facts], probs


# ---------------------------------------------------------------------------- the identity check
def identity(sfs: Mapping[str, Any], prose: str, packet_json: str, packet_markdown: str) -> dict[str, Any]:
    """The C/D fact-identity check. ``{"outcome": "PASS" | "FAIL", "problems": [...], ...}``.

    PASS only if the SFS is valid; arm C's text, arm D's packet JSON and arm D's markdown are each
    byte for byte the canonical rendering of the SFS (``render_prose``; ``packet02.to_json`` and
    ``render_markdown`` of ``render_packet``), so neither arm can carry anything the renderers do
    not write, in any field (the packet's JSON-only fields included); and the facts read back from
    arm C's text (``parse_prose``), from arm D's markdown (``parse_markdown``, whose hash line must
    show the packet's hash) and from arm D's packet JSON (``parse_packet``) are each exactly
    ``rendered_facts(sfs)``, in order, with the SFS's intent. The byte checks compare each text
    with the renderers' own output, so they cannot find a fault in a renderer; the three read-backs
    do: no fact missing, none added, none changed in any rendered field of any delivered text.
    (Until runner session 9, arm D's markdown was compared only with ``render_markdown`` of the
    packet, the same function on both sides: review F1 of
    ``research/review/c05/vnext-infra/REVIEW.md``.)"""
    probs = problems(sfs)
    if probs:
        return {"outcome": "FAIL", "problems": ["SFS: " + p for p in probs]}
    if not all(isinstance(t, str) for t in (prose, packet_json, packet_markdown)):
        return {"outcome": "FAIL", "problems": ["every arm text must be a string"]}
    want = rendered_facts(sfs)
    out: dict[str, Any] = {"sfs": sfs_digest(sfs), "facts": len(want)}
    doc, markdown = render_packet(sfs)
    canonical = {"C": [] if prose == render_prose(sfs) else
                 ["the text is not the canonical prose rendering of the SFS"],
                 "D": ([] if packet_json == packet02.to_json(doc) else
                       ["the packet JSON is not the canonical packet of the SFS"])
                 + ([] if packet_markdown == markdown else
                    ["the markdown is not the canonical rendering of the SFS's packet"])}
    reads = (("C", parse_prose(prose), canonical["C"]),
             ("D", parse_packet(packet_json, packet_markdown), canonical["D"]),
             ("D markdown", parse_markdown(packet_markdown, doc["hash"]), []))
    for arm, (intent, got, p), first in reads:
        p = first + p
        if intent != sfs["intent"]:
            p.append("the intent differs from the SFS's")
        if got != want:
            p.append(_difference(want, got))
        probs += [f"arm {arm}: {x}" for x in p]
    out["outcome"] = "FAIL" if probs else "PASS"
    out["problems"] = probs
    return out


def _difference(want: Sequence[tuple[Any, ...]], got: Sequence[tuple[Any, ...]]) -> str:
    missing = [w for w in want if w not in got]
    extra = [g for g in got if g not in want]
    if not missing and not extra:
        return "the facts are the same but in another order"
    parts = []
    if missing:
        parts.append(f"{len(missing)} fact(s) missing or changed, first {missing[0][0][:50]!r}")
    if extra:
        parts.append(f"{len(extra)} fact(s) added or changed, first {extra[0][0][:50]!r}")
    return "; ".join(parts)


def load_sfs(text: str) -> dict[str, Any]:
    """Parse an SFS file (JSON). Raises ``ValueError`` on invalid JSON or an invalid set."""
    doc = json.loads(text)
    bad = problems(doc)
    if bad:
        raise ValueError("invalid SFS: " + "; ".join(bad[:5]))
    return doc


def facts_by_role(sfs: Mapping[str, Any]) -> dict[str, int]:
    """How many facts of each role, for records."""
    counts = {r: 0 for r in ROLES}
    for f in sfs["facts"]:
        counts[f["role"]] += 1
    return counts
