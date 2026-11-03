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

Deterministic; no model calls.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Iterable, Mapping, Sequence

from tbs.canonical import concept_digest, digest
from tbs.closure import BUDGET, DEFAULT_FOLLOW, DEPTH, NOT_FOLLOWED, Closure, _primary_key, close
from tbs.package import CONCEPT_SCHEMA, as_unit, concept_document
from tbs.references import parse_target, scan_text
from tbs.resolver import BLOCKING, Entry, Key, Resolution, Unit, qualified, resolve, resolve_target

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
                DEPTH: "beyond the depth limit", BUDGET: "over the size budget"}
UNRESOLVED_WORDS = {"not_defined": "is not defined in this packet",
                    "not_imported": "names a package this packet does not import",
                    "not_exported": "is not exported by its package",
                    "malformed": "is not a valid reference"}


class PacketError(ValueError):
    """A packet document that is malformed or does not verify."""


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
    cut = {x["target"]: x["reason"] for x in left_out if x["via"] == "primary"}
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
               or any(e["class"] in BLOCKING for e in resolution))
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
    held |= {x["target"] for x in doc["closure"]["left_out"] if x["via"] == "primary"}
    if len(set(doc["primary"])) != len(doc["primary"]) or not set(doc["primary"]) <= held:
        raise PacketError("primary must name distinct concepts the packet carries or left out")
    resolution = packet_resolution(packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])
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
            if e["class"] in BLOCKING:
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
    if e.get("reason") == "not_visible":
        return f"{ref} is defined at `{e['candidates'][0]}`, which is not visible from here"
    return f"{ref} {UNRESOLVED_WORDS.get(e.get('reason', ''), 'does not resolve')}"
