"""EXP-0046: deterministic fidelity properties of the 0.2 renderings (ADR-0006 section 5, step 2).

Runner session 61 (2026-11-04). No model calls. Over seeded 0.2 packets (``seeded_case``: a
random plain packet with one ingredient of ``INGREDIENTS`` put in its first primary, which
the closure always carries, or none for ``plain``; 30 seeds per ingredient) and REV-0006's inputs (``research.experiments.exp_0040_rev_repro.CASES``),
each rendering listed in ``research/experiments/EXP-0046/kept_fields.json`` (listed and hashed at
23:26:11Z, before this module existed) is checked for two properties:

**P1, kept values appear.** Every value of a field the rendering keeps appears in its text. A
value appears when, with every run of whitespace made one space and the ends stripped
(``str.split``, so the line and paragraph separators count as whitespace), it occurs as a whole
(not inside a longer word) in the rendering read the same way after each ``\\#`` is read as ``#`` (values 0.2's escape), or its
JSON form (``json.dumps``, ``ensure_ascii`` false: the renderings' form for non-string values and
values 0.2's marked keys) is. A value that is empty once its whitespace is removed has nothing to
show. P1 checks presence only, not where the value sits; P2 checks the structure.

**P2, no forged structure** (the three markdown renderings). The reader below takes the
rendering's lines as headings, field lines and text. The headings and field lines it reads must
be exactly those that the packet's kept fields give (``expected_items``): a line that reads as a
heading or field line the packet does not have there is *forged*; a heading or field line the
packet has but the reader does not see is *lost*. And every label that a line names must read as
the concept the packet means (``label_problems``).

**The reader**, a stated model of a careful receiver, deliberately strict:

- R1. Lines are split at every line boundary ``str.splitlines`` knows (``\\n``, ``\\r``, U+2028,
  U+2029, U+0085 and the others), since a receiver may read any of them as a line break.
- R2. A line's visible start skips whitespace, format characters (category Cf) and the other
  default-ignorable fillers (``IGNORABLE``). A visible start
  of 1 to 6 ``#`` followed by a space, a tab or the end is an ATX heading of that level; ``\\#`` is
  not.
- R3. A visible start of three back quotes or three tildes opens a fenced block, closed by the same
  three characters; lines inside are code, never headings or fields. Each opening fence is read
  as an item ``fence``, which no packet field gives.
- R4. A line made only of ``=`` (one or more), or only of ``-`` (two or more), right after a text
  line makes that text line a heading (setext: ``=`` level 1, ``-`` level 2).
- R5. A visible start of ``-``, ``*`` or ``+`` followed by a space, a tab or the end is a list line. Under a concept heading, its kind is read from its
  start after NFKC and case folding: ``also called:``, ``constraint:``, ``example:``, ``not:``,
  ``clarified:`` (key: the question, the text before the first `` -> ``), ``attributes:`` (only
  for values 0.2, whose item 7 writes that line; the other two never do),
  ``attribute <key as JSON>:``, ``<relation type> -> ```, else ``<key>: `` (an attribute: the
  key is the raw text before the first ``: ``, or before a final ``:``), else a bare bullet.
  Under "## Clarify before acting" it is a clarify line with its bracketed source; under
  "## Imports", "## Left out" and "## Notes" an entry; before the first level-2 heading a meta line
  (the word before its first ``:``).
- R6. A level-2 heading with one of the six section names opens that section. A level-3 heading
  in "## Concepts" or "## Imported concepts" is a concept heading; its shown label is a final
  back-quoted piece, before the markdown control's tail (a middle dot and the kind).
- R7. A label or reference target that a line names (a clarify line's source, a left-out line's
  source and target, a mention's candidates, an in-text reference, a relation target where
  relations are kept) reads as every concept heading that shows it and every heading without a
  label whose name reads the same (``reading_key``: NFKC; format characters, variation selectors
  and the combining grapheme joiner removed; whitespace collapsed; case folded) as the label or
  as its last id segment. The reading is right when that set is exactly the concept the packet
  means: the carried concept with that label, or none (the message's own lines, a target the
  packet does not carry). Two headings whose names read the same while one of them shows no label,
  and a heading without a label that reads as empty, are misread too.

Compact 0.1 gets P1 only (kept_fields.json says why).

    python3 -m research.experiments.exp_0046_fidelity                  # summary
    python3 -m research.experiments.exp_0046_fidelity --out FILE       # write the results
    python3 -m research.experiments.exp_0046_fidelity --check FILE     # recompute and compare
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from tbs import package
from tbs import packet02 as p2
from tbs.concept import RELATION_TYPES
from tbs.resolver import Unit, qualified

ROOT = Path(__file__).resolve().parents[2]
KEPT_FILE = ROOT / "research" / "experiments" / "EXP-0046" / "kept_fields.json"
KEPT_SHA256 = "22360a31632062797c81beb9a353aeb094178ea8056b2506d728b39008f0a121"
SCHEMA = "tbs.exp0046.results/1"
SECTION_NAMES = ("Clarify before acting", "Concepts", "Imported concepts", "Imports", "Left out", "Notes")
CONCEPT_SECTIONS = ("Concepts", "Imported concepts")
MARKDOWN_FAMILY = ("markdown", "values_0_1", "values_0_2")
#: the renderings whose grammar has a "- attributes: <JSON>" line (values 0.2 item 7); the others raise
#: on a non-object attributes value, so there "- attributes: ..." is the attribute keyed attributes
ATTRIBUTES_LINE = ("values_0_2",)
MIDDLE_DOT = " " + chr(0xB7) + " "           # before the kind in a heading of the markdown control


# ---------------------------------------------------------------------------- the renderings
def renderers() -> dict[str, Callable[..., str]]:
    from tbs.candidates.render02_compact import render_compact
    from tbs.candidates.render02_values import render_values as values_0_1
    from tbs.candidates.render02_values_0_2 import render_values as values_0_2
    return {"markdown": p2.render_markdown, "values_0_1": values_0_1, "values_0_2": values_0_2,
            "compact_0_1": render_compact}


def kept_fields() -> dict[str, Any]:
    """The listing, refused unless it is the file hashed before the first run."""
    data = KEPT_FILE.read_bytes()
    if hashlib.sha256(data).hexdigest() != KEPT_SHA256:
        raise SystemExit(f"{KEPT_FILE} is not the listing hashed before the first run")
    return json.loads(data)


# ---------------------------------------------------------------------------- the cases
@dataclass
class Case:
    name: str
    doc: dict[str, Any]
    packages: dict[str, Any] | None = None
    tags: set[str] = field(default_factory=set)
    holder: str = ""          # the id of the concept that holds the ingredient ("": the packet, or none)


WORDS = ("amber", "basalt", "cedar", "delta", "ember", "fjord", "garnet", "harbor")
NAMES = ("Alpha", "Beta", "Gamma", "Delta")
IDS = ("c0", "c1", "c2", "c3")
KINDS = ("term", "entity", "goal", "constraint", "action", "metric", "decision")
LINE_SEPARATORS = (chr(0x2028), chr(0x2029), chr(0x85))        # REV-0006 F1
FORMAT_STARTS = (chr(0x200B), chr(0xFEFF), chr(0xA0))          # F2 (U+00A0 is a space, not Cf)
MARKS = (chr(0xFE00), chr(0x034F))                              # F7
PLAIN_KEYS = ("owner", "limit", "unit", "region", "tier")
RESERVED_KEYS = ("constraint", "example", "not", "also called", "clarified", "attribute", "Constraint x")
COMPAT_KEYS = (chr(0x217D) + "onstraint", chr(0xFF4E) + chr(0xFF4F) + chr(0xFF54), chr(0x212F) + "xample")  # F9
#: the ingredients: one per packet, by seed (``ingredient_of``); "plain" packets carry none
TEXT_INGREDIENTS = ("heading_line", "format_heading", "separator_line", "bullet_line", "fence", "setext", "crlf",
                    "trailing_space")
KEY_INGREDIENTS = ("reserved_key", "compat_reserved_key", "separator_key", "colon_key", "arrow_key", "backquote_key",
                   "attributes_key", "arrow_question", "separator_json", "attributes_non_object")
NAME_INGREDIENTS = ("same_name", "mark_name", "format_name", "empty_name", "name_is_id", "multiline_name")
PACKET_INGREDIENTS = ("message_id", "intent_heading")
INGREDIENTS = ("plain",) + TEXT_INGREDIENTS + KEY_INGREDIENTS + NAME_INGREDIENTS + PACKET_INGREDIENTS
TEXT_SLOTS = ("definition", "constraint", "example", "counterexample", "attribute_value", "answer", "relation_note",
              "note", "open_question", "mention_text")
SEEDS = range(0, 30 * len(INGREDIENTS))


def ingredient_of(seed: int) -> str:
    return INGREDIENTS[seed % len(INGREDIENTS)]


def seeded_case(seed: int) -> Case | None:
    """A random plain 0.2 packet with one ingredient (``ingredient_of(seed)``) put in, or None when
    ``build`` (or ``load``) refuses it. The plain packet varies in structure (1 to 4 concepts,
    constraints, attributes and answers, examples, aliases, relations, in-text references, open
    questions, empty definitions, mentions, notes, depth and budget cuts, self-contained and
    pinned imports) and its texts are plain words. Every value holds a token unique in the packet,
    so P1's presence test cannot pass by another field's text; names, labels, kinds, ids, relation types
    and targets, keys and non-string values hold none (P1 then looks for them as whole words
    anywhere). The tags are the ingredient, and
    for a text ingredient the slot it was put in (``slot:<name>``)."""
    rng = random.Random(seed)
    ingredient = ingredient_of(seed)
    tags: set[str] = {ingredient}
    count = itertools.count()

    def token() -> str:
        return f"v{seed}x{next(count)}"

    def plain() -> str:
        return f"{rng.choice(WORDS)} {token()}"

    def plain_value() -> Any:
        roll = rng.random()
        return (plain() if roll < 0.6 else rng.randint(0, 99) if roll < 0.7 else [plain()] if roll < 0.8
                else None if roll < 0.85 else True if roll < 0.9 else {"k": plain()})

    n = rng.randint(2, 4) if ingredient in NAME_INGREDIENTS else rng.randint(1, 4)
    ids = rng.sample(IDS, n)
    concepts: list[dict[str, Any]] = []
    for i, ident in enumerate(ids):
        c: dict[str, Any] = {"id": ident, "name": NAMES[i], "kind": rng.choice(KINDS)}
        c["definition"] = plain() if rng.random() < 0.88 else ""
        if c["definition"] and rng.random() < 0.2:
            c["definition"] += " see [[" + rng.choice(ids + ["zz"]) + "]]"
        c["constraints"] = [plain() for _ in range(rng.randint(0, 2))]
        if c["definition"] and rng.random() < 0.08:
            c["constraints"].append(c["definition"])
        attrs: dict[str, Any] = {rng.choice(PLAIN_KEYS) + " " + token(): plain_value() for _ in range(rng.randint(0, 2))}
        if rng.random() < 0.15:
            attrs["answers"] = {f"which {token()}?": plain_value()}
        c["attributes"] = attrs
        c["examples"] = [plain() for _ in range(rng.randint(0, 2))]
        c["counterexamples"] = [plain() for _ in range(rng.randint(0, 1))]
        if rng.random() < 0.3:
            c["aliases"] = [f"alias {token()}"]
        if rng.random() < 0.1:
            c["open_questions"] = [f"what is {token()}?"]
        c["relations"] = [{"type": rng.choice(("depends_on", "related_to", "part_of")),
                           "target": rng.choice([x for x in ids if x != ident] + ["zz"])}
                          for _ in range(rng.randint(0, 2))]
        for r in c["relations"]:
            if rng.random() < 0.4:
                r["note"] = plain()
        concepts.append(c)
    intent = f"go {token()}" + (" see [[" + rng.choice(ids) + "]]" if rng.random() < 0.3 else "")
    mentions: list[dict[str, Any]] = []
    if rng.random() < 0.12:
        mentions.append({"kind": "unresolved", "text": plain(), "candidates": []})
    if n > 1 and rng.random() < 0.1:
        mentions.append({"kind": "ambiguous", "text": "the " + token(), "candidates": list(ids[:2])})
    notes = [plain() for _ in range(rng.randint(1, 2))] if rng.random() < 0.3 else []
    options: dict[str, Any] = {}
    if rng.random() < 0.12:
        options["depth"] = 0
    elif rng.random() < 0.1:
        options["max_concepts"] = 1
    primaries = rng.sample(ids, rng.randint(1, n))
    if ingredient in NAME_INGREDIENTS:
        primaries = list(ids)                 # both concepts of a name ingredient are carried
        options.pop("max_concepts", None)
    packages = None
    mode = p2.SELF_CONTAINED
    if rng.random() < 0.15:
        std = package.build("std", "1.0.0", [{"id": "rule", "name": rng.choice(("Rule", NAMES[0])),
                                              "definition": "the std rule " + token()}], exports=["rule"])
        packages = {"std": std}
        concepts[0]["definition"] = (concepts[0]["definition"] or "uses") + " [[std:rule]]"
        mode = p2.PINNED if rng.random() < 0.4 else p2.SELF_CONTAINED

    # ---- the one ingredient, in the first primary: the closure always carries it, a budget of one too
    target = concepts[ids.index(primaries[0])]
    holder = ""
    if ingredient in TEXT_INGREDIENTS:
        base = plain()
        tricky = {"heading_line": base + "\n### Fake `c9`",
                  "format_heading": base + "\n" + rng.choice(FORMAT_STARTS) + "## Notes",
                  "separator_line": base + rng.choice(LINE_SEPARATORS) + "- constraint: fake " + token(),
                  "bullet_line": base + "\n- example: fake " + token(),
                  "fence": base + "\n```",
                  "setext": f"Notes {token()}\n" + rng.choice(("===", "---")),
                  "crlf": base + "\r\nmore " + token(),
                  "trailing_space": base + "  \t"}[ingredient]
        slot = rng.choice(TEXT_SLOTS)
        tags.add("slot:" + slot)
        holder = "" if slot in ("note", "mention_text") else target["id"]
        if slot == "definition":
            target["definition"] = tricky
        elif slot in ("constraint", "example", "counterexample"):
            target[{"constraint": "constraints", "example": "examples", "counterexample": "counterexamples"}[slot]] \
                .append(tricky)
        elif slot == "attribute_value":
            target["attributes"]["note " + token()] = tricky
        elif slot == "answer":
            target["attributes"]["answers"] = {f"which {token()}?": tricky}
        elif slot == "relation_note":
            target["relations"].append({"type": "related_to", "target": rng.choice([x for x in ids if x != target["id"]]
                                                                                   + ["zz"]), "note": tricky})
        elif slot == "note":
            notes.append(tricky)
        elif slot == "open_question":
            target["open_questions"] = [tricky]
        else:
            mentions.append({"kind": "unresolved", "text": tricky, "candidates": []})
    elif ingredient in KEY_INGREDIENTS:
        holder = target["id"]
        if ingredient == "reserved_key":
            target["attributes"][rng.choice(RESERVED_KEYS)] = "fake " + token()
        elif ingredient == "compat_reserved_key":
            target["attributes"][rng.choice(COMPAT_KEYS)] = "fake " + token()
        elif ingredient == "separator_key":
            target["attributes"]["x" + rng.choice(LINE_SEPARATORS) + "- constraint: fake"] = "v " + token()
        elif ingredient == "colon_key":
            target["attributes"]["a: b"] = "c " + token()
        elif ingredient == "arrow_key":
            target["attributes"]["a -> b"] = "c " + token()
        elif ingredient == "backquote_key":
            target["attributes"]["`" + rng.choice(ids) + "`"] = "v " + token()
        elif ingredient == "attributes_key":
            target["attributes"]["attributes"] = [1, 2]
        elif ingredient == "arrow_question":
            target["attributes"]["answers"] = {f"a {token()} -> b": "c " + token()}
        elif ingredient == "separator_json":
            target["attributes"]["list " + token()] = ["p " + token() + rng.choice(LINE_SEPARATORS) + "- not: q"]
        else:
            target["attributes"] = rng.choice(([1, 2], "fast " + token()))
    elif ingredient in NAME_INGREDIENTS:
        i = rng.randrange(1, n)
        other = concepts[rng.randrange(0, i)]
        holder = concepts[i]["id"]
        if ingredient == "same_name":
            concepts[i]["name"] = other["name"]
        elif ingredient == "mark_name":
            base = other["name"]
            concepts[i]["name"] = base[:2] + rng.choice(MARKS) + base[2:] if rng.random() < 0.5 else base + MARKS[0]
        elif ingredient == "format_name":
            concepts[i]["name"] = chr(0x200B)
        elif ingredient == "empty_name":
            concepts[i]["name"] = ""
        elif ingredient == "name_is_id":
            concepts[i]["name"] = other["id"]
        else:
            concepts[i]["name"] = concepts[i]["name"][:2] + "\n" + concepts[i]["name"][2:]
    elif ingredient == "message_id":
        k = ids.index(primaries[0])
        old, ids[k] = ids[k], "message"
        holder = "message"
        for c in concepts:
            if c["id"] == old:
                c["id"] = "message"
            for r in c["relations"]:
                if r["target"] == old:
                    r["target"] = "message"
        primaries = ["message" if p == old else p for p in primaries]
        if rng.random() < 0.5:
            mentions.append({"kind": "unresolved", "text": plain(), "candidates": []})
        else:
            intent += " see [[zz]]"
    elif ingredient == "intent_heading":
        intent += "\n## Notes"
    try:
        unit = Unit(concepts, imports={"std": package.as_unit(packages["std"])} if packages else None)
        doc = p2.build(unit, intent, primaries, mentions=mentions, notes=notes, packages=packages, mode=mode,
                       **options)
        doc = p2.load(p2.to_json(doc), packages)
    except (p2.PacketError, ValueError, KeyError):
        return None
    return Case(f"seed {seed}", doc, packages if mode == p2.PINNED else None, tags, holder)


def rev0006_cases() -> list[Case]:
    """REV-0006's inputs, as ``exp_0040_rev_repro`` builds them."""
    from research.experiments.exp_0040_rev_repro import CASES
    out = []
    for finding, make in CASES.items():
        for i, item in enumerate(make()):
            doc, packages = item if isinstance(item, tuple) else (item, None)
            out.append(Case(f"{finding} [{i}]", doc, packages, {finding}))
    return out


# ---------------------------------------------------------------------------- shared reading
def flat(s: str) -> str:
    return " ".join(s.split())


def reading_key(s: str) -> str:
    """R7: the form in which a reader compares a heading's name with a label."""
    s = unicodedata.normalize("NFKC", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf" and not 0xFE00 <= ord(ch) <= 0xFE0F
                and ord(ch) != 0x034F and not 0xE0100 <= ord(ch) <= 0xE01EF)
    return " ".join(s.split()).casefold()


def last_segment(label: str) -> str:
    """R7: a target's last id segment (no package, scope path or pin)."""
    return label.split("@", 1)[0].rsplit(":", 1)[-1].rsplit("/", 1)[-1]


def carried(doc: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any], str]]:
    """``(label, concept, package)``: the packet's own concepts, then each self-contained import's."""
    out = [(qualified((tuple(c["scope"]), c["id"])), c, "") for c in doc["concepts"]]
    out += [(f"{i['name']}:{qualified((tuple(c['scope']), c['id']))}", c, i["name"])
            for i in doc["imports"] for c in i.get("concepts", [])]
    return out


def resolution(doc: Mapping[str, Any], packages: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    if "resolution" in doc:
        return list(doc["resolution"])
    return p2.packet_resolution(p2.packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])


# ---------------------------------------------------------------------------- P1
def kept_values(case: Case, keeps: Iterable[str]) -> list[tuple[str, str, Any, tuple[str, ...]]]:
    """``(field, owner, value, alternatives)`` for each value of each kept field."""
    doc, keeps = case.doc, set(keeps)
    res = resolution(doc, case.packages)
    names = {label: c["name"] for label, c, _p in carried(doc)}
    out: list[tuple[str, str, Any, tuple[str, ...]]] = []

    def add(fld: str, owner: str, value: Any, alts: tuple[str, ...] = ()) -> None:
        if fld in keeps:
            out.append((fld, owner, value, alts))

    for label, c, _pkg in carried(doc):
        add("concept.name", label, c["name"])
        add("concept.label", label, label)
        add("concept.kind", label, c["kind"])
        if c["definition"]:
            add("concept.definition", label, c["definition"])
        for a in c["aliases"]:
            add("concept.aliases", label, a)
        for k in c["constraints"]:
            if k != c["definition"]:
                add("concept.constraints", label, k)
        attrs = c.get("attributes")
        if isinstance(attrs, Mapping):
            for k, v in attrs.items():
                if k == "answers" and isinstance(v, Mapping):
                    for q, a in v.items():
                        add("concept.answer_questions", label, q)
                        add("concept.answer_values", label, a)
                else:
                    add("concept.attribute_keys", label, k)
                    add("concept.attribute_values", label, v)
        elif attrs is not None:
            add("concept.attribute_values", label, attrs)
        for e in c["examples"]:
            add("concept.examples", label, e)
        for e in c["counterexamples"]:
            add("concept.counterexamples", label, e)
        for r in c["relations"]:
            add("concept.relation_types", label, r["type"])
            found = [e.get("resolved_to") for e in res if e.get("from") == label and e.get("via") == r["type"]
                     and e.get("target") == r["target"] and e.get("class") == "resolved"]
            alts = tuple(names[f] for f in found if f in names)
            add("concept.relation_targets", label, r["target"], alts)
            if r.get("note"):
                add("concept.relation_notes", label, r["note"])
    add("packet.intent", "packet", doc["intent"])
    add("packet.status", "packet", doc["status"])
    add("packet.hash", "packet", doc["hash"])
    for who in (doc["sender"], doc["receiver"]):
        if who:
            add("packet.sender_receiver", "packet", who)
    for m in doc["mentions"]:
        add("packet.mention_texts", "packet", m["text"])
        for cand in m["candidates"]:
            add("packet.mention_candidates", "packet", cand)
    for q in doc["open_questions"]:
        add("packet.open_questions", q["concept"], q["question"])
    for e in res:
        if p2.blocks(e):
            add("packet.blocking_targets", e["from"] or "message", e["target"])
    for i in doc["imports"]:
        if "concepts" not in i:
            for part in (i["name"], i["version"], i["hash"]):
                add("packet.pinned_imports", "packet", part)
    for x in doc["closure"]["left_out"]:
        add("packet.left_out_targets", "packet", x["target"])
        if x["from"]:
            add("packet.left_out_sources", "packet", x["from"], (names[x["from"]],) if x["from"] in names else ())
    for note in doc["notes"]:
        add("packet.notes", "packet", note)
    return out


def _wordy(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def seen(form: str, text_flat: str) -> bool:
    """``form`` occurs in ``text_flat`` as a whole: where its first (last) character is a letter,
    digit or underscore, the character before (after) it is not one (review F3: a value 11 must
    not count as shown by a token v9x11)."""
    start = text_flat.find(form)
    while start >= 0:
        end = start + len(form)
        left = not _wordy(form[0]) or start == 0 or not _wordy(text_flat[start - 1])
        right = not _wordy(form[-1]) or end == len(text_flat) or not _wordy(text_flat[end])
        if left and right:
            return True
        start = text_flat.find(form, start + 1)
    return False


def appears(value: Any, text_flat: str) -> bool:
    """P1 for one value; ``text_flat`` is the rendering, flattened, with each backslash-hash read as
    a hash. The value is read the same way (review F4)."""
    forms = ([value] if isinstance(value, str) else []) + [json.dumps(value, ensure_ascii=False)]
    if isinstance(value, str) and not flat(value):
        return True
    return any(flat(f) and seen(flat(f.replace("\\#", "#")), text_flat) for f in forms)


def p1_missing(case: Case, text: str, keeps: Iterable[str]) -> list[dict[str, Any]]:
    text_flat = flat(text.replace("\\#", "#"))
    missing = []
    for fld, owner, value, alts in kept_values(case, keeps):
        if not appears(value, text_flat) and not any(appears(a, text_flat) for a in alts):
            missing.append({"field": fld, "owner": owner, "value": value})
    return missing


# ---------------------------------------------------------------------------- P2: the reader
#: default-ignorable code points that are not of category Cf: the combining grapheme joiner, the
#: Mongolian free variation selectors, the variation selectors, the Hangul fillers (review F7)
IGNORABLE = frozenset([0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D, 0x180F, 0x3164, 0xFFA0]
                      + list(range(0xFE00, 0xFE10)) + list(range(0xE0100, 0xE01F0)))


def invisible(ch: str) -> bool:
    return unicodedata.category(ch) == "Cf" or ord(ch) in IGNORABLE


def visible_start(line: str) -> str:
    i = 0
    while i < len(line) and (line[i].isspace() or invisible(line[i])):
        i += 1
    return line[i:]


LIST_MARKERS = ("-", "*", "+")      # CommonMark bullet list markers (review F7)
ATX = re.compile(r"(#{1,6})(?:[ \t]|$)")


@dataclass
class Reading:
    items: Counter = field(default_factory=Counter)
    headings: list[tuple[str, str | None]] = field(default_factory=list)   # (name, shown label)


def parse_heading(title: str) -> tuple[str, str | None]:
    """R6: a concept heading's name and shown label."""
    head = title.rsplit(MIDDLE_DOT, 1)[0] if MIDDLE_DOT in title else title
    head = head.rstrip()
    if head.endswith("`") and head.count("`") >= 2:
        start = head.rindex("`", 0, len(head) - 1)
        return head[:start].strip(), head[start + 1:-1]
    return head.strip(), None


def field_kind(body: str, attributes_line: bool = True) -> tuple[str, str | None]:
    """R5: a list line's kind under a concept heading (``body``: the text after ``- ``)."""
    norm = unicodedata.normalize("NFKC", body).casefold()
    for word, kind in (("also called:", "alias"), ("constraint:", "constraint"), ("example:", "example"),
                       ("not:", "not"), ("attributes:", "attributes")):
        if norm.startswith(word) and (attributes_line or kind != "attributes"):
            return kind, None
    if norm.startswith("clarified:"):
        rest = body.split(":", 1)[1][1:] if ":" in body else ""
        return "clarified", rest.split(" -> ", 1)[0]
    if norm.startswith("attribute "):
        rest = body[len("attribute "):]
        try:
            key, end = json.JSONDecoder().raw_decode(rest)
        except ValueError:
            key, end = None, 0
        if isinstance(key, str) and rest[end:end + 1] == ":":
            return "attribute", key
    for t in RELATION_TYPES:
        if norm.startswith(t + " -> `"):
            return "relation", t
    idx = body.find(": ")
    if idx < 0 and body.endswith(":"):
        idx = len(body) - 1
    if idx >= 0:
        return "attribute", body[:idx]
    return "bullet", None


def read(text: str, attributes_line: bool = True) -> Reading:
    """The reader (R1 to R6): what a strict receiver takes as structure."""
    out = Reading()
    section: str | None = None
    concept = -1
    fence: str | None = None
    prev_text = False
    for raw in text.splitlines():
        b = visible_start(raw)
        if fence is not None:
            if b.startswith(fence):
                fence = None
            continue
        if b.startswith("```") or b.startswith("~~~"):
            fence = b[:3]
            out.items[("fence",)] += 1
            prev_text = False
            continue
        s = b.strip()
        if prev_text and s and (set(s) == {"="} or (set(s) == {"-"} and len(s) >= 2)):
            out.items[("heading", 1 if s[0] == "=" else 2)] += 1
            prev_text = False
            continue
        m = ATX.match(b)
        if m:
            level, title = len(m.group(1)), b[m.end():].strip()
            if level == 2 and title in SECTION_NAMES:
                section = title
                out.items[("section", title)] += 1
            elif level == 3 and section in CONCEPT_SECTIONS:
                concept += 1
                out.items[("concept", concept)] += 1
                out.headings.append(parse_heading(title))
            else:
                out.items[("heading", level)] += 1
            prev_text = False
            continue
        if b[:1] in LIST_MARKERS and (len(b) == 1 or b[1] in " \t"):
            body = b[2:]
            if section is None:
                out.items[("meta", unicodedata.normalize("NFKC", body).casefold().split(":", 1)[0].strip())] += 1
            elif section == "Clarify before acting":
                src = body[1:body.index("] ")] if body.startswith("[") and "] " in body else None
                out.items[("clarify", src)] += 1
            elif section in CONCEPT_SECTIONS:
                out.items[("field", concept, *field_kind(body, attributes_line))] += 1
            else:
                out.items[("entry", section)] += 1
            prev_text = False
            continue
        prev_text = bool(s)
    return out


# ---------------------------------------------------------------------------- P2: the packet's structure
def clarify_sources(doc: Mapping[str, Any], res: list[dict[str, Any]]) -> list[tuple[str, str | None]]:
    """``(bracketed source, the carried label the line is about or None)`` for each clarify line."""
    if doc["status"] == p2.READY:
        return []
    out: list[tuple[str, str | None]] = [("message", None) for _m in doc["mentions"]]
    out += [(q["concept"], q["concept"]) for q in doc["open_questions"]]
    for c in doc["concepts"]:
        if not c["definition"].strip():
            label = qualified((tuple(c["scope"]), c["id"]))
            out.append((label, label))
    out += [(e["from"] or "message", e["from"] or None) for e in res if p2.blocks(e)]
    return out


def field_items(c: Mapping[str, Any], i: int, rendering: str) -> Counter:
    items: Counter = Counter()
    if rendering == "markdown" and c["aliases"]:
        items[("field", i, "alias", None)] += 1
    for k in c["constraints"]:
        if k != c["definition"]:
            items[("field", i, "constraint", None)] += 1
    attrs = c.get("attributes")
    if isinstance(attrs, Mapping):
        for k, v in attrs.items():
            if k == "answers" and isinstance(v, Mapping):
                for q in v:
                    items[("field", i, "clarified", q)] += 1
            else:
                items[("field", i, "attribute", k)] += 1
    elif attrs is not None:
        items[("field", i, "attributes", None)] += 1
    items[("field", i, "example", None)] += len(c["examples"])
    items[("field", i, "not", None)] += len(c["counterexamples"])
    if rendering == "markdown":
        for r in c["relations"]:
            items[("field", i, "relation", r["type"])] += 1
    return +items


def expected_items(case: Case, rendering: str) -> Counter:
    """The headings and field lines the packet's kept fields give, as ``read`` writes them."""
    doc = case.doc
    res = resolution(doc, case.packages)
    items: Counter = Counter()
    if rendering == "markdown":
        items[("heading", 1)] += 1
        items[("meta", "status")] += 1
        items[("meta", "hash")] += 1
        if doc["sender"] or doc["receiver"]:
            items[("meta", "from")] += 1
    sources = clarify_sources(doc, res)
    if sources:
        items[("section", "Clarify before acting")] += 1
        for src, _about in sources:
            items[("clarify", src)] += 1
    cs = carried(doc)
    own = [c for _l, c, pkg in cs if not pkg]
    imported = [c for _l, c, pkg in cs if pkg]
    i = 0
    for name, group in (("Concepts", own), ("Imported concepts", imported)):
        if group:
            items[("section", name)] += 1
        for c in group:
            items[("concept", i)] += 1
            items += field_items(c, i, rendering)
            i += 1
    for name, entries in (("Imports", [x for x in doc["imports"] if "concepts" not in x]),
                          ("Left out", doc["closure"]["left_out"]), ("Notes", doc["notes"])):
        if entries:
            items[("section", name)] += 1
            items[("entry", name)] += len(entries)
    return +items


def label_mentions(case: Case, rendering: str) -> list[tuple[str, str, str | None]]:
    """``(where, label or target as a line names it, the carried label the packet means or None)``."""
    doc = case.doc
    res = resolution(doc, case.packages)
    labels = {label for label, _c, _p in carried(doc)}
    out: list[tuple[str, str, str | None]] = []
    for src, about in clarify_sources(doc, res):
        out.append(("clarify source", src, about if about in labels else None))
    for m in doc["mentions"]:
        for cand in m["candidates"]:
            out.append(("mention candidate", cand, cand if cand in labels else None))
    for x in doc["closure"]["left_out"]:
        if x["from"]:
            out.append(("left-out source", x["from"], x["from"] if x["from"] in labels else None))
        out.append(("left-out target", x["target"], None))
    for e in res:
        if e.get("via") == "text" or (rendering == "markdown" and e.get("via") in RELATION_TYPES):
            if e.get("class") == "left_out" or p2.blocks(e):
                truth = None
            else:
                truth = e.get("resolved_to") if e.get("resolved_to") in labels else None
            out.append(("reference" if e.get("via") == "text" else "relation target", e["target"], truth))
    return out


def label_problems(case: Case, rendering: str, reading: Reading) -> list[dict[str, Any]]:
    """R7 over the reader's concept headings (which must line up with the carried concepts)."""
    labels = [label for label, _c, _p in carried(case.doc)]
    if len(reading.headings) != len(labels):
        return []                       # the heading items already differ; nothing lines up
    problems: list[dict[str, Any]] = []
    unlabelled = [(i, reading_key(name)) for i, (name, shown) in enumerate(reading.headings) if shown is None]
    problems += [{"kind": "nameless_heading", "concept": labels[i]} for i, key in unlabelled if not key]
    groups: dict[str, list[int]] = {}
    for i, (name, _shown) in enumerate(reading.headings):
        if reading_key(name):
            groups.setdefault(reading_key(name), []).append(i)
    for members in groups.values():                # names that read alike, one of them unlabelled
        if len(members) > 1 and any(reading.headings[i][1] is None for i in members):
            problems.append({"kind": "alike_headings", "concepts": [labels[i] for i in members]})
    for where, named, truth in label_mentions(case, rendering):
        keys = {reading_key(named), reading_key(last_segment(named))}
        found = {i for i, (_n, shown) in enumerate(reading.headings) if shown == named}
        found |= {i for i, key in unlabelled if key and key in keys}
        want = {labels.index(truth)} if truth is not None else set()
        if found != want:
            kind = "label_unfound" if not found else "label_wrong"
            problems.append({"kind": kind, "where": where, "label": named,
                             "read_as": sorted(labels[i] for i in found), "means": truth})
    return problems


def p2_result(case: Case, text: str, rendering: str) -> dict[str, Any]:
    reading = read(text, rendering in ATTRIBUTES_LINE)
    want = expected_items(case, rendering)
    forged, lost = reading.items - want, want - reading.items
    return {"forged": sorted(_item_kind(k) for k in forged.elements()),
            "lost": sorted(_item_kind(k) for k in lost.elements()),
            "labels": label_problems(case, rendering, reading)}


def _item_kind(item: tuple) -> str:
    """An item's kind, without positions or keys, for the counts."""
    if item[0] == "field":
        return f"field:{item[2]}"
    if item[0] in ("heading", "section", "entry", "meta"):
        return f"{item[0]}:{item[1]}"
    return item[0]


# ---------------------------------------------------------------------------- the run
def check_case(case: Case, rendering: str, render: Callable[..., str], keeps: list[str]) -> dict[str, Any]:
    try:
        text = render(case.doc, case.packages) if case.packages else render(case.doc)
    except Exception as e:                        # a fault: the rendering raised
        return {"fault": f"{type(e).__name__}"}
    row: dict[str, Any] = {"p1_missing": p1_missing(case, text, keeps)}
    if rendering in MARKDOWN_FAMILY:
        row["p2"] = p2_result(case, text, rendering)
    return row


def holds(row: Mapping[str, Any]) -> tuple[bool, bool | None]:
    """``(P1 holds, P2 holds or None when not checked)`` for one row without a fault."""
    p2r = row.get("p2")
    return (not row["p1_missing"],
            None if p2r is None else not (p2r["forged"] or p2r["lost"] or p2r["labels"]))


def run(seeds: Iterable[int] = SEEDS) -> dict[str, Any]:
    kept = kept_fields()["renderings"]
    render = renderers()
    seeded = [(s, seeded_case(s)) for s in seeds]
    cases = [c for _s, c in seeded if c is not None]
    rev = rev0006_cases()
    out: dict[str, Any] = {"schema": SCHEMA, "kept_fields_sha256": KEPT_SHA256,
                           "seeds": [min(s for s, _c in seeded), max(s for s, _c in seeded)] if seeded else [],
                           "seeded_built": len(cases), "seeded_refused": len(seeded) - len(cases),
                           "tags": dict(sorted(Counter(t for c in cases for t in c.tags).items())),
                           "renderings": {}}
    for name, fn in render.items():
        keeps = kept[name]["keeps"]
        summary: dict[str, Any] = {"faults": 0, "p1_fail": 0, "p2_fail": 0, "p1_missing_fields": Counter(),
                                   "p2_forged": Counter(), "p2_lost": Counter(), "p2_labels": Counter()}
        tag_rows: dict[str, Counter] = {}
        for case in cases:
            row = check_case(case, name, fn, keeps)
            outcome: Counter = Counter(cases=1)
            if "fault" in row:
                summary["faults"] += 1
                outcome["faults"] += 1
                outcome["fail"] += 1
            else:
                h1, h2 = holds(row)
                summary["p1_fail"] += not h1
                summary["p2_fail"] += h2 is False
                outcome["p1_fail"] += not h1
                outcome["p2_fail"] += h2 is False
                outcome["fail"] += (not h1) or h2 is False
                summary["p1_missing_fields"].update(m["field"] for m in row["p1_missing"])
                if "p2" in row:
                    summary["p2_forged"].update(row["p2"]["forged"])
                    summary["p2_lost"].update(row["p2"]["lost"])
                    summary["p2_labels"].update(p["kind"] for p in row["p2"]["labels"])
            for t in case.tags:
                tag_rows.setdefault(t, Counter()).update(outcome)
        summary["by_tag"] = {t: {k: r[k] for k in ("cases", "faults", "p1_fail", "p2_fail", "fail")}
                             for t, r in sorted(tag_rows.items())}
        for k in ("p1_missing_fields", "p2_forged", "p2_lost", "p2_labels"):
            summary[k] = dict(sorted(summary[k].items()))
        summary["rev0006"] = {}
        for case in rev:
            row = check_case(case, name, fn, keeps)
            if "fault" in row:
                summary["rev0006"][case.name] = {"fault": row["fault"]}
                continue
            h1, h2 = holds(row)
            entry: dict[str, Any] = {"p1": h1, "p2": h2}
            if not h1:
                entry["p1_missing"] = sorted({m["field"] for m in row["p1_missing"]})
            if h2 is False:
                entry["p2"] = {k: v for k, v in (("forged", row["p2"]["forged"]), ("lost", row["p2"]["lost"]),
                                                 ("labels", sorted({p["kind"] for p in row["p2"]["labels"]})))
                               if v}
            summary["rev0006"][case.name] = entry
        out["renderings"][name] = summary
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", help="write the results as JSON")
    ap.add_argument("--check", help="recompute and compare with a results file")
    args = ap.parse_args(argv)
    result = run()
    text = json.dumps(result, indent=1, ensure_ascii=True, sort_keys=False) + "\n"
    if args.check:
        same = Path(args.check).read_text(encoding="utf-8") == text
        print("results match" if same else "results differ")
        return 0 if same else 1
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(f"seeded packets: {result['seeded_built']} built, {result['seeded_refused']} refused by build or load")
    for name, s in result["renderings"].items():
        n = result["seeded_built"]
        p2s = "-" if name not in MARKDOWN_FAMILY else f"{n - s['faults'] - s['p2_fail']}/{n - s['faults']}"
        print(f"{name:12} faults {s['faults']:3}  P1 holds {n - s['faults'] - s['p1_fail']}/{n - s['faults']}"
              f"  P2 holds {p2s}")
        print("   failing (P1 or P2 or fault) by ingredient:", {t: r["fail"]
                                                         for t, r in s["by_tag"].items() if t in INGREDIENTS})
    return 0


if __name__ == "__main__":
    sys.exit(main())
