"""TBS 0.2 packets: ``tbs.packet/0.2`` (``docs/protocol/tbs-0.2.md`` section 9), with their markdown.

A 0.2 packet carries a message (``intent``) and the closure (spec section 5) of the concepts it
refers to: every concept with its scope and full digest, the imported concepts it uses, what the
closure left out and why, the resolution report, the mention linker's open questions about the
message (decision D8, draft default) and notes. Everything except ``hash`` is covered by the
packet digest.

    from tbs.packet02 import build, compile_message, to_json, load, render_markdown
    doc = build(unit, "intent", ["rule"])        # the sender chose the primaries
    doc = compile_message(message, unit)         # linker v1 chose them (spec 3.4, rule 9)
    text = to_json(doc)                          # file bytes (spec 7.3)
    same = load(text)                            # verifies everything it can recompute
    md = render_markdown(doc)

The 0.1 packet (``tbs.composer.ConceptPacket``) and the runner's 0.1 path are unchanged.
``load_any`` reads either schema; a 0.1 packet keeps its 0.1 hash rule and rendering.

Choices this module makes where spec draft 3 was open or silent (spec section 9, draft 4). Each
is for the owner to confirm.

1. **Resolution is computed against the packet** (spec 4.3): its concepts and its imports, not
   the sender's workspace. A reference listed in ``closure.left_out`` (matched on ``from``,
   ``via`` and ``target``) is reported with class ``left_out`` and the closure's reason, whatever
   the packet's own concepts would make of it; ``left_out`` does not block.
2. **``closure.left_out`` lists only references to workspace concepts.** A reference at the depth
   limit whose target does not resolve was not left out: it is undefined. It is reported in
   ``resolution`` as the packet resolves it (blocking), so a receiver can recompute the report
   from the packet alone. (``tbs.closure`` still lists it, which the 0.1 notes need.)
3. **The packet digest** is the canonical JSON digest (spec 7.2) of the packet without ``hash``,
   with every concept document (in ``concepts`` and in ``imports[].concepts``) replaced by its
   digest. As for packages, ``confidence``, ``source`` and ``version`` are outside it, and no
   float enters it. Concept order is covered: it is the closure's breadth-first order.
4. **Mentions (D8, draft default).** ``mentions`` holds the linker's ``ambiguous`` and
   ``unresolved`` entries over the intent as ``{kind, text, candidates}``, candidates as
   qualified targets, each distinct entry once, in text order. It is a sender claim: hashed, not
   recomputed, because the receiver does not hold the workspace. A non-empty list makes the
   packet ``needs_clarification``.
5. **A packet may have no primaries** (a message whose mentions link nothing). Its closure is
   then empty. It still needs an intent.
6. **Fields** are written in schema order. ``resolution`` is optional (D6); every other field is
   always present, ``imports`` and ``mentions`` possibly empty.
7. **Import modes** (spec 8). Self-contained: each import entry carries the imported concepts the
   closure uses, in canonical order, and a receiver needs nothing else. Pinned: each entry
   carries only ``{name, version, hash}``, and ``load`` needs the packages; a missing or stale
   package is an error, as for package imports.
8. **Markdown** follows the 0.1 rendering, with these additions: qualified ids, ``also called``
   for aliases, the message's open mentions first under "Clarify before acting", blocking
   references there too, "Imported concepts", "Imports" (pinned), "Left out" with the reason in
   words, and attribute values that are not strings written as JSON (0.1 wrote Python's repr,
   which a JavaScript port cannot reproduce). A multi-line intent is written below the title.
   A blocking reference in the intent is labelled ``[message]``. When the package's import entry
   carries concepts (self-contained), a ``not_exported`` reference reads "is not exported by its
   package, or this packet does not carry it", because there the class covers both (spec 4.4,
   item 2; draft 5). Inlining (spec 6) is a rendering option, off by default (``inline_depth``). It resolves
   against the packet and keeps a reference the closure left out as written, so a shadowing
   concept is never inlined in its place.
9. **The intent's references** (spec 9, packet choice 8, draft 5; spec 3.2 lists the intent as a
   text field). They are resolved from the root (scope ``[]``). In ``build``, each one that
   resolves to a workspace concept is a primary, after the given primaries, in order of
   position; each one that resolves to an imported concept is carried as an import. In the
   resolution report they come first (``from`` is ``""``, ``field`` is ``/intent``, ``via`` is
   ``text``), resolved against the packet like every other reference, so an undefined one
   blocks. One whose target, without its pin, is a primary the budget cut is ``left_out`` with
   that reason. Until draft 5 the intent's references were not read at all: a message with
   ``[[ghost]]`` compiled to a ``ready`` packet.
10. **Receivers check the closure** (spec 9, packet choice 9, draft 6; ``verify_closure``).
    ``load`` replays spec section 5 over the carried concepts and rejects a packet whose concepts
    are not exactly the breadth-first closure of its primaries, whose ``left_out`` entries or
    their reasons do not match its references and settings, which exceeds its budgets, or which
    carries an import no reference uses. ``build`` refuses settings ``load`` would reject. Until
    draft 6, a packet with its digest recomputed could carry an unreachable concept and load.
11. **``build`` refuses a packet its receiver would misread** (spec 9, packet choice 10, draft
    6; ``_parity_problem``): every reference of a carried concept must read in the packet as in
    the workspace (the same local concept or ``left_out``, an import, or still blocking). In
    draft 6 the one known case that failed was spec 4.3's known gap, a pin whose nearest target
    has another digest and is not carried. Choice 12 closes it; the guard stays. Since session 32
    it compares the intent's rows too, and refuses a wrong pin in the intent to a primary the
    budget cut, which choice 9 reads as ``left_out`` (found by session 32's review).
12. **A ``left_out`` entry with reason ``hash_mismatch`` blocks** (spec 9, packet choice 11,
    draft 7, a draft default; spec 5, closure choice 9). The closure lists a reference whose pin
    is not the digest of the workspace concept it finds, when the packet does not carry that
    concept. The packet reads it as ``left_out`` with that reason, and it blocks like the
    resolver's blocking classes, so a receiver cannot read it as another concept further out.
    The receiver cannot recompute the mismatch, so the entry is a sender claim that can only
    make a packet block. ``load`` checks that it is on a pinned reference without a package and
    lets it stand whatever the settings say.

Deterministic; no model calls.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Callable, Iterable, Mapping, Sequence

from tbs.canonical import concept_digest, digest
from tbs.closure import (BUDGET, DEFAULT_FOLLOW, DEPTH, HASH_MISMATCH, NOT_FOLLOWED, TEXT, Closure, _primary_key,
                         close)
from tbs.concept import RELATION_TYPES
from tbs.package import CONCEPT_SCHEMA, as_unit, concept_document
from tbs.references import parse_target, scan_text
from tbs.resolver import (BLOCKING, Entry, Key, Resolution, Unit, ordered_references, qualified, resolve,
                          resolve_target)

SCHEMA = "tbs.packet/0.2"
SCHEMA_01 = "tbs.packet/0.1"
FIELDS = ("schema", "intent", "sender", "receiver", "status", "primary", "concepts", "imports",
          "closure", "resolution", "mentions", "open_questions", "notes", "hash")
OPTIONAL = ("resolution",)
CLOSURE_FIELDS = ("follow", "text_refs", "depth", "max_concepts", "max_chars", "left_out")
LEFT_OUT_FIELDS = ("from", "via", "target", "reason")
IMPORT_FIELDS = ("name", "version", "hash")
MENTION_FIELDS = ("kind", "text", "candidates")
MENTION_KINDS = ("ambiguous", "unresolved")
SELF_CONTAINED, PINNED = "self_contained", "pinned"
LEFT_OUT = "left_out"
INTENT_FIELD = "/intent"
READY, NEEDS_CLARIFICATION = "ready", "needs_clarification"

REASON_WORDS = {NOT_FOLLOWED: "this kind of reference is not followed",
                DEPTH: "beyond the depth limit", BUDGET: "over the size budget",
                HASH_MISMATCH: "its pin is not the digest of the concept it names"}
UNRESOLVED_WORDS = {"not_defined": "is not defined in this packet",
                    "not_imported": "names a package this packet does not import",
                    "not_exported": "is not exported by its package",
                    "malformed": "is not a valid reference"}


class PacketError(ValueError):
    """A packet document that is malformed or does not verify."""


def blocks(entry: Mapping[str, Any]) -> bool:
    """Whether a resolution entry of a packet blocks: a blocking class (spec 4.2), or a
    ``left_out`` entry with reason ``hash_mismatch`` (choice 12)."""
    return entry["class"] in BLOCKING or (entry["class"] == LEFT_OUT and entry.get("reason") == HASH_MISMATCH)


# ---------------------------------------------------------------------------- building
def build(unit: Unit, intent: str, primaries: Sequence[Key | str], *, sender: str = "",
          receiver: str = "", follow: Iterable[str] = DEFAULT_FOLLOW, text_refs: bool = True,
          depth: int | None = None, max_concepts: int | None = None, max_chars: int | None = None,
          mentions: Iterable[Any] = (), notes: Iterable[str] = (),
          packages: Mapping[str, Mapping[str, Any]] | None = None, mode: str = SELF_CONTAINED,
          with_resolution: bool = True) -> dict[str, Any]:
    """A ``tbs.packet/0.2`` document for ``intent`` and the closure of ``primaries`` in ``unit``.

    The intent's own references that resolve to workspace concepts are primaries too, after
    ``primaries`` (choice 9). ``packages`` maps each imported package's name to its verified
    document (``tbs.package``); it is needed when the closure or the intent uses an import.
    ``max_chars`` counts the characters of the concepts' markdown blocks. Raises
    ``PacketError`` or ``KeyError`` (an unknown primary)."""
    if not isinstance(intent, str) or not intent.strip():
        raise PacketError("a packet needs an intent")
    if mode not in (SELF_CONTAINED, PINNED):
        raise PacketError(f"unknown import mode {mode!r}")
    follow = tuple(follow)
    named = intent_references(unit, intent)
    prim = list(dict.fromkeys([*(_primary_key(unit, p) for p in primaries),
                               *(res.found[1] for _t, res in named
                                 if res.cls == "resolved" and res.found and not res.found[0])]))
    settings = {"follow": follow, "text_refs": text_refs, "depth": depth,
                "max_concepts": max_concepts, "max_chars": max_chars}
    if _settings_problem(settings):                 # choice 10: never build what load rejects
        raise PacketError(_settings_problem(settings))
    if prim:
        chosen = set(prim)

        def measure(keys: Sequence[Key]) -> int:
            return sum(len("\n".join(_concept_lines(concept_document(unit.concepts[k]), k in chosen,
                                                    qualified(k)))) + 1 for k in keys)

        cl = close(unit, prim, measure=measure if max_chars is not None else None, **settings)
    else:
        cl = Closure(settings=settings)
    for _t, res in named:                       # choice 9: the intent's imported concepts are carried
        if res.cls == "resolved" and res.found and res.found[0] and res.found not in cl.imports:
            cl.imports.append(res.found)
    report = cl.report()
    report["left_out"] = [x.to_dict() for x in cl.left_out if x.found is not None]   # choice 2
    doc: dict[str, Any] = {
        "schema": SCHEMA, "intent": intent, "sender": sender, "receiver": receiver, "status": "",
        "primary": [qualified(k) for k in prim],
        "concepts": [concept_document(unit.concepts[k]) for k in cl.concepts],
        "imports": _import_entries(unit, cl, packages or {}, mode),
        "closure": report,
        "mentions": _mentions(mentions),
        "open_questions": [],
        "notes": [str(n) for n in notes],
    }
    resolution = packet_resolution(packet_unit(doc, packages), report["left_out"], intent)
    problem = _parity_problem(unit, doc, resolution)
    if problem:                                     # choice 11: never send what the receiver misreads
        raise PacketError(problem)
    if with_resolution:
        doc["resolution"] = resolution
    doc["open_questions"] = open_questions(doc["concepts"])
    doc["status"] = status(doc, resolution)
    doc = {k: doc[k] for k in FIELDS if k in doc}
    doc["hash"] = packet_digest(doc)
    return doc


def compile_message(message: str, unit: Unit, **options: Any) -> dict[str, Any]:
    """The deterministic pipeline for a message in prose (spec 3.4, rule 9): linker v1 reads the
    message against the workspace; the concepts it links, in order of first mention, are the
    primaries, and its ``ambiguous`` and ``unresolved`` entries are the packet's ``mentions``.
    The linker reads no token inside a reference, so a link the sender accepted as ``[[id]]``
    reaches the packet through ``build``'s intent references (choice 9), after the linked ones."""
    from tbs.linker import link, primaries, questions
    entries = link(message, [unit.concepts[k] for k in unit.keys()])
    return build(unit, message, primaries(entries), mentions=questions(entries), **options)


def _import_entries(unit: Unit, cl: Closure, packages: Mapping[str, Mapping[str, Any]],
                    mode: str) -> list[dict[str, Any]]:
    used: dict[str, list[Key]] = {}
    for pkg, key in cl.imports:
        used.setdefault(pkg, []).append(key)
    out = []
    for name in sorted(used):
        p = packages.get(name)
        if p is None:
            raise PacketError(f"the closure uses package {name!r}; pass its document in packages")
        entry: dict[str, Any] = {"name": name, "version": p["version"], "hash": p["hash"]}
        held = {(tuple(c["scope"]), c["id"]): c["hash"] for c in p["concepts"]}
        docs = []
        for key in sorted(set(used[name]), key=qualified):
            d = concept_document(unit.imports[name].concepts[key])
            if held.get(key) != d["hash"]:
                raise PacketError(f"package {name!r} {p['version']} does not hold the workspace's "
                                  f"{qualified(key)!r}")
            docs.append(d)
        if mode == SELF_CONTAINED:
            entry["concepts"] = docs
        out.append(entry)
    return out


def _parity_problem(unit: Unit, doc: Mapping[str, Any], resolution: Sequence[Mapping[str, Any]]) -> str:
    """Choice 11 (spec 4.3; spec 9, packet choice 10, draft 6): why the receiver would read a
    reference of a carried concept differently from the sender's workspace, or ``""``. A
    workspace reference that resolves locally must resolve to the same concept in the packet, or
    be ``left_out`` (for a reason that does not block) when that concept is not carried; one
    that resolves to an import must resolve; one that blocks must still block (choice 12 counts
    a ``hash_mismatch`` entry as blocking). Draft 6's known gap, a pin whose nearest target has
    another digest and is not carried, failed here; closure choice 9 (draft 7) lists it instead.
    The intent's rows are compared too (session 32): a pinned intent reference whose target, without
    the pin, names a primary the budget cut reads ``left_out`` (choice 9), so when its pin does not
    match, ``build`` refuses the packet. That is the one case known to fail now. The guard stays,
    so that a packet that would be misread is refused rather than sent."""
    carried = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
    packet = [e for e in resolution if e["from"]]
    workspace = [w for w in resolve(unit).entries if w.source in carried]
    if [(e["from"], e["field"], e["via"], e["target"]) for e in packet] != \
            [(w.source, w.field, w.via, w.target) for w in workspace]:
        return "the packet's references differ from the workspace's (spec 4.3)"
    # Session 32: the intent's rows too (choice 9). A pinned intent reference whose target names
    # a primary the budget cut reads left_out there, whatever its pin (EXP-0029, review).
    intent = [e for e in resolution if not e["from"]]
    named = intent_references(unit, doc["intent"])
    if [e["target"] for e in intent] != [t for t, _r in named]:
        return "the packet's intent references differ from the workspace's (spec 4.3)"
    rows = [(e, w.resolution, f"`{w.source}` {w.via} `{w.target}`") for e, w in zip(packet, workspace)]
    rows += [(e, res, f"[message] `{t}`") for e, (t, res) in zip(intent, named)]
    for e, res, ref in rows:
        if res.cls == "resolved" and not res.found[0]:
            ok = (e["class"] == "resolved" and e.get("resolved_to") == res.resolved_to
                  if res.resolved_to in carried else e["class"] == LEFT_OUT and not blocks(e))
        elif res.cls == "resolved":
            ok = e["class"] == "resolved"
        else:
            ok = blocks(e)
        if not ok:
            got = e["class"] + (f" `{e['resolved_to']}`" if e.get("resolved_to") else "")
            want = res.cls + (f" `{res.resolved_to}`" if res.found else "")
            return (f"the receiver would read {ref} as {got}, where the workspace reads {want}, so the "
                    f"packet is not built (spec 4.3; spec 9, packet choice 10)")
    return ""


def _mentions(mentions: Iterable[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for m in mentions:
        if isinstance(m, Mapping):
            kind, text, cands = m.get("kind"), m.get("text"), m.get("candidates", [])
        else:                                      # a tbs.linker.Entry
            kind, text, cands = m.kind, m.text, m.candidates
        if kind not in MENTION_KINDS or not isinstance(text, str) or not text:
            raise PacketError(f"a mention is ambiguous or unresolved, with its text: {m!r}")
        entry = {"kind": kind, "text": text,
                 "candidates": [c if isinstance(c, str) else qualified((tuple(c[0]), c[1])) for c in cands]}
        if entry not in out:
            out.append(entry)
    return out


# ---------------------------------------------------------------------------- derived fields
def packet_unit(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None) -> Unit:
    """The resolver unit a receiver builds from the packet: its concepts, and one unit per import
    (the carried concepts, or the named package for a pinned import)."""
    imports: dict[str, Unit] = {}
    for entry in doc["imports"]:
        name = entry["name"]
        if "concepts" in entry:
            keys = [qualified((tuple(c["scope"]), c["id"])) for c in entry["concepts"]]
            imports[name] = Unit(entry["concepts"], exports=keys, name=name)
            continue
        p = (packages or {}).get(name)
        if p is None:
            raise PacketError(f"pinned import {name} {entry['version']} needs its package")
        if p["version"] != entry["version"] or p["hash"] != entry["hash"]:
            raise PacketError(f"pinned import {name} {entry['version']} {entry['hash']}: the package "
                              f"given is {p['version']} {p['hash']}")
        imports[name] = as_unit(p)
    try:
        return Unit(doc["concepts"], imports=imports)
    except ValueError as e:
        raise PacketError(str(e)) from None


def intent_references(unit: Unit, intent: str) -> list[tuple[str, Resolution]]:
    """The intent's in-text references (spec 3.2), in order of position, as ``(target as
    written, resolution from the root of unit)`` (choice 9)."""
    return [(str(o.target), resolve_target(unit, o.target, ()))
            for o in scan_text(intent, INTENT_FIELD).references]


def packet_resolution(unit: Unit, left_out: Iterable[Mapping[str, Any]], intent: str) -> list[dict[str, Any]]:
    """The packet's resolution report (spec 9): the intent's references (choice 9), then the
    resolver's entries over the packet's unit, with the closure's left-out references as class
    ``left_out`` (choice 1). An intent reference whose target, without its pin, names a primary
    the budget cut (``via`` ``primary``) is ``left_out`` with that reason."""
    left_out = list(left_out)
    reasons = {(x["from"], x["via"], x["target"]): x["reason"] for x in left_out}
    cut = {x["target"]: x["reason"] for x in left_out if not x["from"] and x["via"] == "primary"}
    out = []
    for target, res in intent_references(unit, intent):
        reason = cut.get(parse_target(target).qualified)
        if reason is None:
            out.append(Entry("", INTENT_FIELD, "text", target, res).to_dict())
        else:
            out.append({"from": "", "field": INTENT_FIELD, "via": "text", "target": target,
                        "class": LEFT_OUT, "flags": [], "reason": reason})
    for e in resolve(unit).entries:
        reason = reasons.get((e.source, e.via, e.target))
        if reason is None:
            out.append(e.to_dict())
        else:
            out.append({"from": e.source, "field": e.field, "via": e.via, "target": e.target,
                        "class": LEFT_OUT, "flags": [], "reason": reason})
    return out


def open_questions(concepts: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    return [{"concept": qualified((tuple(c["scope"]), c["id"])), "question": q}
            for c in concepts for q in c["open_questions"]]


def status(doc: Mapping[str, Any], resolution: Iterable[Mapping[str, Any]]) -> str:
    """``needs_clarification`` if a concept has an open question or no definition, a reference
    blocks, or the message has an open mention (spec 9, D8)."""
    blocked = (doc["mentions"] or open_questions(doc["concepts"])
               or any(not c["definition"].strip() for c in doc["concepts"])
               or any(blocks(e) for e in resolution))
    return NEEDS_CLARIFICATION if blocked else READY


def packet_digest(doc: Mapping[str, Any]) -> str:
    """Choice 3: the canonical digest of the packet without ``hash``, concepts as their digests."""
    body = {k: v for k, v in doc.items() if k != "hash"}
    body["concepts"] = [c["hash"] for c in doc["concepts"]]
    body["imports"] = [{**i, "concepts": [c["hash"] for c in i["concepts"]]} if "concepts" in i
                       else dict(i) for i in doc["imports"]]
    return digest(body)


# ---------------------------------------------------------------------------- bytes and loading
def to_json(doc: Mapping[str, Any]) -> str:
    """The file bytes (spec 7.3): schema field order, two-space indent, raw UTF-8, one newline."""
    return json.dumps({k: doc[k] for k in FIELDS if k in doc}, indent=2, ensure_ascii=False) + "\n"


def load(text: str, packages: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Parse and verify a ``tbs.packet/0.2`` file: the field sets, every concept digest, the
    imports (against ``packages`` when given; a pinned import needs its package), the resolution
    report (recomputed and compared when carried), the derived fields and the packet digest.
    Returns the document; raises ``PacketError``."""
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as e:
        raise PacketError(f"not JSON: {e}") from None
    if not isinstance(doc, dict):
        raise PacketError("a packet is a JSON object")
    try:
        return _verified(doc, packages)
    except PacketError:
        raise
    except (TypeError, KeyError, AttributeError, IndexError, ValueError) as e:
        raise PacketError(f"malformed packet: {type(e).__name__}: {e}") from None


def _verified(doc: dict[str, Any], packages: Mapping[str, Mapping[str, Any]] | None) -> dict[str, Any]:
    if doc.get("schema") != SCHEMA:
        raise PacketError(f"unsupported packet schema {doc.get('schema')!r}")
    required = set(FIELDS) - set(OPTIONAL)
    if not required <= set(doc) or not set(doc) <= set(FIELDS):
        raise PacketError(f"packet fields must be {FIELDS} (resolution optional); got {sorted(doc)}")
    for k in ("intent", "sender", "receiver", "status", "hash"):
        if not isinstance(doc[k], str):
            raise PacketError(f"{k} must be a string")
    if not doc["intent"].strip():
        raise PacketError("a packet needs an intent")
    for k in ("primary", "concepts", "imports", "mentions", "open_questions", "notes"):
        if not isinstance(doc[k], list):
            raise PacketError(f"{k} must be a list")
    _check_concepts(doc["concepts"], "concepts")
    _check_imports(doc["imports"], packages)
    _check_closure(doc["closure"])
    if [m for m in doc["mentions"] if not isinstance(m, dict) or set(m) != set(MENTION_FIELDS)] \
            or _mentions(doc["mentions"]) != doc["mentions"]:
        raise PacketError("mentions must be distinct {kind, text, candidates} entries")
    if not all(isinstance(n, str) for n in doc["notes"]):
        raise PacketError("notes must be strings")
    held = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
    held |= {x["target"] for x in doc["closure"]["left_out"] if not x["from"] and x["via"] == "primary"}
    if len(set(doc["primary"])) != len(doc["primary"]) or not set(doc["primary"]) <= held:
        raise PacketError("primary must name distinct concepts the packet carries or left out")
    unit = packet_unit(doc, packages)
    verify_closure(doc, unit)
    resolution = packet_resolution(unit, doc["closure"]["left_out"], doc["intent"])
    if "resolution" in doc and doc["resolution"] != resolution:
        raise PacketError("the resolution report differs from the one recomputed from the packet")
    if doc["open_questions"] != open_questions(doc["concepts"]):
        raise PacketError("open_questions differ from the concepts' questions")
    if doc["status"] != status(doc, resolution):
        raise PacketError(f"status {doc['status']!r} is not {status(doc, resolution)!r}")
    want = packet_digest(doc)
    if doc["hash"] != want:
        raise PacketError(f"packet hash {doc['hash']!r} is not its digest {want}")
    return doc


def load_any(text: str, packages: Mapping[str, Mapping[str, Any]] | None = None) -> Any:
    """A 0.2 document (``load``) or a 0.1 ``ConceptPacket``, verified by the 0.1 rule (spec 1)."""
    try:
        schema = json.loads(text).get("schema")
    except (json.JSONDecodeError, AttributeError):
        raise PacketError("a packet is a JSON object") from None
    if schema == SCHEMA_01:
        from tbs.composer import ConceptPacket
        return ConceptPacket.from_json(text)
    return load(text, packages)


def _check_concepts(concepts: list[Any], where: str) -> None:
    for c in concepts:
        if not isinstance(c, dict) or c.get("schema") != CONCEPT_SCHEMA:
            raise PacketError(f"every concept in {where} is {CONCEPT_SCHEMA}")
        try:
            want = concept_digest(c)
        except ValueError as e:
            raise PacketError(f"concept {c.get('id')!r}: {e}") from None
        if c.get("hash") != want:
            raise PacketError(f"concept {c.get('id')!r}: hash {c.get('hash')!r} is not its digest {want}")


def _check_imports(imports: list[Any], packages: Mapping[str, Mapping[str, Any]] | None) -> None:
    names = []
    for i in imports:
        if not isinstance(i, dict) or not set(IMPORT_FIELDS) <= set(i) \
                or not set(i) <= {*IMPORT_FIELDS, "concepts"}:
            raise PacketError(f"an import entry is {{name, version, hash, concepts?}}: {i!r}")
        names.append(i["name"])
        if "concepts" not in i:
            continue
        if not isinstance(i["concepts"], list):
            raise PacketError("imports[].concepts must be a list")
        _check_concepts(i["concepts"], f"import {i['name']!r}")
        p = (packages or {}).get(i["name"])
        if p is None:
            continue
        if p["version"] != i["version"] or p["hash"] != i["hash"]:
            raise PacketError(f"import {i['name']} {i['version']}: the package given is "
                              f"{p['version']} {p['hash']}")
        held = {c["hash"] for c in p["concepts"]}
        if any(c["hash"] not in held for c in i["concepts"]):
            raise PacketError(f"import {i['name']!r} carries a concept its package does not hold")
    if names != sorted(set(names)):
        raise PacketError("imports must be sorted by name, each once")


def _check_closure(cl: Any) -> None:
    if not isinstance(cl, dict) or set(cl) != set(CLOSURE_FIELDS):
        raise PacketError(f"closure fields must be exactly {CLOSURE_FIELDS}")
    if not isinstance(cl["left_out"], list):
        raise PacketError("closure.left_out must be a list")
    for x in cl["left_out"]:
        if not isinstance(x, dict) or set(x) != set(LEFT_OUT_FIELDS) or x["reason"] not in REASON_WORDS:
            raise PacketError(f"a left_out entry is {{from, via, target, reason}}: {x!r}")


def _settings_problem(s: Mapping[str, Any]) -> str:
    """Why closure settings are not valid (choice 10), or ``""``."""
    follow = s["follow"]
    if not isinstance(follow, (list, tuple)) or not all(isinstance(t, str) and t in RELATION_TYPES
                                                        for t in follow):
        return f"closure.follow must list relation types from {RELATION_TYPES}"
    if not isinstance(s["text_refs"], bool):
        return "closure.text_refs must be true or false"
    for k in ("depth", "max_concepts", "max_chars"):
        v = s[k]
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
            return f"closure.{k} must be null or a non-negative integer"
    return ""


def verify_closure(doc: Mapping[str, Any], unit: Unit) -> None:
    """Choice 10 (spec 9, packet choice 9, draft 6): check from the packet alone that its
    closure is the one spec section 5 gives for its primaries and settings, so ADR-0004 section
    3's "the closure is minimal and within budget" holds for what a receiver reads. ``unit`` is
    ``packet_unit(doc)``.

    The search is replayed over the carried concepts. A reference that matches a ``left_out``
    entry (on ``from``, ``via`` and ``target``) is not followed, and the entry's reason must be
    the one the settings give it: ``not_followed`` for a reference outside ``follow``, ``depth``
    for a followed one at the depth limit, otherwise ``budget``; or ``hash_mismatch`` on a pinned
    reference without a package, whatever the settings (choice 12). Concepts cut by a budget take no
    part in the order of the others, so the replay must give the carried concepts in their
    order. Then: every ``left_out`` entry belongs to a reference a carried concept makes (or is a
    primary cut by a budget); a budget entry needs a budget; the carried concepts fit the
    budgets; a concept-count cut leaves exactly ``max_concepts``; every import entry, and every
    concept it carries, is used by a reference; and each intent reference to a carried concept
    names a primary (choice 9). Raises ``PacketError``."""
    cl = doc["closure"]
    problem = _settings_problem(cl)
    if problem:
        raise PacketError(problem)
    follow, text_refs, depth = set(cl["follow"]), cl["text_refs"], cl["depth"]
    budget = cl["max_concepts"] is not None or cl["max_chars"] is not None
    entries = {(x["from"], x["via"], x["target"]): x["reason"] for x in cl["left_out"]}
    if len(entries) != len({(x["from"], x["via"], x["target"], x["reason"]) for x in cl["left_out"]}):
        raise PacketError("a left_out reference has two reasons")
    carried = [(tuple(c["scope"]), c["id"]) for c in doc["concepts"]]
    keys = {qualified(k): k for k in carried}
    used: set[tuple[str, str, str]] = set()
    cut_primary = False
    for x in cl["left_out"]:
        if not x["from"]:                       # a primary the budget cut; a reference always has a source
            if x["via"] != "primary" or x["reason"] != BUDGET or not budget \
                    or x["target"] not in doc["primary"] or x["target"] in keys:
                raise PacketError(f"a left-out primary is a primary the budget cut: {x!r}")
            used.add((x["from"], x["via"], x["target"]))
            cut_primary = True
    count_only = cl["max_concepts"] is not None and cl["max_chars"] is None
    if count_only and cut_primary:              # the first max_concepts queued are admitted
        flags = [p in keys for p in doc["primary"]]
        if flags != sorted(flags, reverse=True) or len(carried) != sum(flags):
            raise PacketError("a concept-count budget admits the first concepts queued: here a primary "
                              "was cut before one that is carried, or a concept after it")
    queue = [keys[p] for p in doc["primary"] if p in keys]
    seen, level, imported = set(queue), {k: 0 for k in queue}, set()
    matched: list[tuple[tuple[str, str, str], str]] = []    # (triple, reason) in processing order
    last_append, first_budget, event = -1, None, 0
    head = 0
    while head < len(queue):
        key = queue[head]
        head += 1
        src, lv = qualified(key), level[key]
        refs, _lints = ordered_references(unit, key)
        for _ptr, via, target, res in refs:
            event += 1
            if res.cls == "resolved" and res.found and res.found[0]:
                imported.add(res.found)
                continue
            followed = (via == TEXT and text_refs) or (via != TEXT and via in follow)
            at_limit = depth is not None and lv >= depth
            triple = (src, via, target)
            if triple in entries:
                want = NOT_FOLLOWED if not followed else DEPTH if at_limit else BUDGET
                if entries[triple] == HASH_MISMATCH:      # choice 12: a pinned reference, any settings
                    pin = parse_target(target)
                    if pin is None or not pin.digest or pin.package:
                        raise PacketError(f"left_out `{src}` {via} `{target}` gives reason 'hash_mismatch', "
                                          "which needs a pinned reference without a package")
                    want = HASH_MISMATCH
                if entries[triple] != want or (want == BUDGET and not budget):
                    raise PacketError(f"left_out `{src}` {via} `{target}` gives reason "
                                      f"{entries[triple]!r}; the closure settings give {want!r}"
                                      + ("" if budget else " and there is no budget"))
                t = parse_target(target)
                if res.found and not res.found[0] and t is not None and (t.section or res.found[1][0] == key[0]):
                    raise PacketError(f"left_out `{src}` {via} `{target}`: the packet carries the concept "
                                      "this names at its nearest scope, so the sender found it there too and "
                                      "left nothing out")
                used.add(triple)
                matched.append((triple, want))
                if want == BUDGET and first_budget is None:
                    first_budget = event
                continue
            if res.cls != "resolved" or not res.found or not followed or at_limit:
                continue
            if res.found[1] not in seen:
                seen.add(res.found[1])
                level[res.found[1]] = lv + 1
                queue.append(res.found[1])
                last_append = event
    if queue != carried:
        raise PacketError("concepts must be the breadth-first closure of the primaries (spec 5): "
                          f"replayed {[qualified(k) for k in queue]}, carried {[qualified(k) for k in carried]}")
    spare = [x for x in cl["left_out"] if (x["from"], x["via"], x["target"]) not in used]
    if spare:
        raise PacketError(f"closure.left_out lists a reference no carried concept makes: {spare[0]!r}")
    listed = [((x["from"], x["via"], x["target"]), x["reason"]) for x in cl["left_out"] if x["from"]]
    if Counter(t for t, _r in listed) != Counter(t for t, _r in matched):
        raise PacketError("closure.left_out must list each left-out reference once per occurrence")
    if [t for t, r in listed if r != BUDGET] != [t for t, r in matched if r != BUDGET]:
        raise PacketError("closure.left_out entries other than budget cuts must be in discovery order (spec 5)")
    if count_only and first_budget is not None and first_budget < last_append:
        raise PacketError("a concept-count budget admits the first concepts queued: a concept was cut "
                          "before one that is carried was found")
    if cl["max_concepts"] is not None and len(carried) > cl["max_concepts"]:
        raise PacketError(f"the packet carries {len(carried)} concepts; max_concepts is {cl['max_concepts']}")
    if cl["max_concepts"] is not None and cl["max_chars"] is None \
            and any(x["reason"] == BUDGET for x in cl["left_out"]) and len(carried) != cl["max_concepts"]:
        raise PacketError("a concept-count cut leaves exactly max_concepts concepts")
    if cl["max_chars"] is not None:
        chosen = set(doc["primary"])
        size = sum(len("\n".join(_concept_lines(c, qualified((tuple(c["scope"]), c["id"])) in chosen,
                                                qualified((tuple(c["scope"]), c["id"]))))) + 1
                   for c in doc["concepts"])
        if size > cl["max_chars"]:
            raise PacketError(f"the carried concepts measure {size} characters; max_chars is {cl['max_chars']}")
    for target, res in intent_references(unit, doc["intent"]):
        if res.cls == "resolved" and res.found:
            if res.found[0]:
                imported.add(res.found)
            elif qualified(res.found[1]) not in doc["primary"]:
                raise PacketError(f"the intent refers to [[{target}]], a carried concept that is not a primary")
    for entry in doc["imports"]:
        name = entry["name"]
        if not any(pkg == name for pkg, _k in imported):
            raise PacketError(f"import {name!r}: no reference in the packet uses it")
        spare_c = [c for c in entry.get("concepts", [])
                   if (name, (tuple(c["scope"]), c["id"])) not in imported]
        if spare_c:
            raise PacketError(f"import {name!r} carries {spare_c[0]['id']!r}, which no reference uses")


# ---------------------------------------------------------------------------- markdown
def render_markdown(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None,
                    inline_depth: int = 0) -> str:
    """The default rendering for a reader (choice 8); the JSON form stays authoritative.

    ``inline_depth`` > 0 inlines in-text references (spec section 6, off by default) in the
    carried concepts' text fields, resolved against the packet; a reference the closure left out
    stays as written, so a shadowing concept is never inlined in its place (choice 1)."""
    texts: dict[int, Callable[[str], str]] = {}
    if inline_depth > 0:
        from tbs.inline import inline_concept_field
        unit = packet_unit(doc, packages)
        left = {(x["from"], x["target"]) for x in doc["closure"]["left_out"] if x["via"] == "text"}

        def skip(owner: tuple[str, Key], target: str) -> bool:
            return not owner[0] and (qualified(owner[1]), target) in left

        for i, c in enumerate(doc["concepts"]):
            key = (tuple(c["scope"]), c["id"])
            texts[i] = (lambda k: lambda s: inline_concept_field(unit, k, s, inline_depth, skip)[0])(key)
    intent = doc["intent"].strip()
    if "\n" in intent:
        lines = ["# TBS Packet", "", intent, ""]
    else:
        lines = [f"# TBS Packet: {intent}", ""]
    lines.append(f"- status: **{doc['status']}**")
    lines.append(f"- hash: `{doc['hash']}`")
    if doc["sender"] or doc["receiver"]:
        lines.append(f"- from: {doc['sender'] or '?'} to: {doc['receiver'] or '?'}")
    lines.append("")
    if "resolution" in doc:
        resolution = doc["resolution"]
    else:
        resolution = packet_resolution(packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])
    if doc["status"] != READY:
        lines.append("## Clarify before acting")
        for m in doc["mentions"]:
            lines.append(f"- [message] {_mention_question(m)}")
        for q in doc["open_questions"]:
            lines.append(f"- [{q['concept']}] {q['question']}")
        for c in doc["concepts"]:
            if not c["definition"].strip():
                lines.append(f"- [{qualified((tuple(c['scope']), c['id']))}] needs a definition")
        carried = {i["name"] for i in doc["imports"] if "concepts" in i}
        for e in resolution:
            if blocks(e):
                lines.append(f"- [{e['from'] or 'message'}] {_blocking_words(e, carried)}")
        lines.append("")
    if doc["concepts"]:
        chosen = set(doc["primary"])
        lines.append("## Concepts")
        for i, c in enumerate(doc["concepts"]):
            label = qualified((tuple(c["scope"]), c["id"]))
            lines += _concept_lines(c, label in chosen, label, text=texts.get(i, _same))
            lines.append("")
    carried = [(i, c) for i in doc["imports"] for c in i.get("concepts", [])]
    if carried:
        lines.append("## Imported concepts")
        for i, c in carried:
            label = f"{i['name']}:{qualified((tuple(c['scope']), c['id']))}"
            lines += _concept_lines(c, True, label, f" (from {i['name']} {i['version']})")
            lines.append("")
    pinned = [i for i in doc["imports"] if "concepts" not in i]
    if pinned:
        lines.append("## Imports")
        lines += [f"- `{i['name']}` {i['version']} `{i['hash']}` (not included; the package is needed)"
                  for i in pinned]
        lines.append("")
    if doc["closure"]["left_out"]:
        lines.append("## Left out")
        for x in doc["closure"]["left_out"]:
            ref = (f"`{x['from']}` mentions `{x['target']}`" if x["via"] == "text"
                   else f"primary `{x['target']}`" if x["via"] == "primary"
                   else f"`{x['from']}` {x['via']} `{x['target']}`")
            lines.append(f"- {ref}: not included ({REASON_WORDS[x['reason']]})")
        lines.append("")
    if doc["notes"]:
        lines.append("## Notes")
        lines += [f"- {n}" for n in doc["notes"]]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _same(text: str) -> str:
    return text


def _concept_lines(c: Mapping[str, Any], primary: bool, label: str, tag: str | None = None,
                   text: Callable[[str], str] = _same) -> list[str]:
    tag = ("" if primary else " (context)") if tag is None else tag
    lines = [f"### {c['name']} `{label}` · {c['kind']}{tag}"]
    if c["definition"]:
        lines.append(text(c["definition"]))
    if c["aliases"]:
        lines.append("- also called: " + "; ".join(c["aliases"]))
    lines += [f"- constraint: {text(k)}" for k in c["constraints"] if k != c["definition"]]
    for k, v in c["attributes"].items():
        if k == "answers" and isinstance(v, dict):
            lines += [f"- clarified: {q} -> {_text(a, text)}" for q, a in v.items()]
        else:
            lines.append(f"- {k}: {_text(v, text)}")
    lines += [f"- example: {text(e)}" for e in c["examples"]]
    lines += [f"- not: {text(e)}" for e in c["counterexamples"]]
    lines += [f"- {r['type']} -> `{r['target']}`" + (f" ({text(r['note'])})" if r.get("note") else "")
              for r in c["relations"]]
    return lines


def _text(value: Any, text: Callable[[str], str] = _same) -> str:
    return text(value) if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def inlining_added(doc: Mapping[str, Any], depth: int,
                   packages: Mapping[str, Mapping[str, Any]] | None = None) -> int:
    """Characters that inlining to ``depth`` adds to the default rendering (spec section 6)."""
    return len(render_markdown(doc, packages, depth)) - len(render_markdown(doc, packages))


def _mention_question(m: Mapping[str, Any]) -> str:
    if m["kind"] == "ambiguous":
        return f"Which is meant by \"{m['text']}\": " + " or ".join(f"`{c}`" for c in m["candidates"]) + "?"
    return f"What is \"{m['text']}\"? No concept in this packet defines it."


def _blocking_words(e: Mapping[str, Any], carried: set[str] = frozenset()) -> str:
    """``carried``: the packages whose import entries carry concepts (self-contained mode). There
    ``not_exported`` also covers an exported concept the packet does not carry (spec 4.4, item 2)."""
    where = "" if not e["from"] else " in its text" if e["via"] == "text" else f" ({e['via']})"
    ref = f"`{e['target']}`" + where
    if e.get("reason") == "not_exported":
        t = parse_target(e["target"])
        if t is not None and t.package in carried:
            return f"{ref} is not exported by its package, or this packet does not carry it"
    if e["class"] == "ambiguous":
        return f"{ref} could mean " + " or ".join(f"`{c}`" for c in e.get("candidates", []))
    if e["class"] == "hash_mismatch":
        return f"{ref} is pinned to a digest that `{e.get('resolved_to', '')}` does not have"
    if e["class"] == LEFT_OUT:                    # choice 12: reason hash_mismatch
        return (f"{ref} is pinned to a digest that the concept it names does not have; this packet "
                f"does not carry that concept")
    if e.get("reason") == "not_visible":
        return f"{ref} is defined at `{e['candidates'][0]}`, which is not visible from here"
    return f"{ref} {UNRESOLVED_WORDS.get(e.get('reason', ''), 'does not resolve')}"
