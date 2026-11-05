"""Candidate (ADR-0005 §6): a compact rendering of a ``tbs.packet/0.2`` document.

Pool id ``render02_compact_0_1``, kind ``representation``, role ``component``. Its control is the
0.2 markdown rendering, ``tbs.packet02.render_markdown`` (EXP-0024's arms 3 and 3L; EXP-0034's 3,
3L and 3S). Written by runner session 46 (2026-11-04).

**What it is.** The content of the control without its markdown structure: EXP-0017's compact
rendering of 0.1 packets (``tbs.composer.ConceptPacket.render_compact``) carried over to 0.2. One
line per concept; no headings, hash, status line (when ready), sender, receiver, or concept ids
(except as item 8 says). Where the values-only candidate (``render02_values``) changes what is
rendered, this one changes only how: the two vary one factor each against the same control.

    from tbs.candidates.render02_compact import render_compact
    text = render_compact(doc)      # doc: a tbs.packet/0.2 document (packet02.build or load)

**Lines**, in order. A "part" is ended with a full stop unless it already ends with ``.``,
``!``, ``?`` or ``:`` (EXP-0017's ``_end``), and parts are joined by one space. Labels are the
control's words, not re-cased, so an attribute key reads exactly as written.

1. ``Handoff: <intent>``, the intent stripped. A multi-line intent goes on the lines below a
   bare ``Handoff:``.
2. When the status is not ``ready``: ``Not ready. Clarify before acting:``, then the control's
   lines under "## Clarify before acting", as the control writes them (with its ids).
3. One line per carried concept, in the packet's order. The first part is
   ``<name> (<kind>): <definition>``, or ``<name> (<kind>, context): ...`` for a concept that is
   not a primary, or ``<name> (<kind>):`` when the definition is empty. Then these parts:
   - ``also called: <alias>; <alias>``, when the concept has aliases;
   - ``constraint: <text>``, for each constraint that differs from the definition;
   - ``<key>: <value>`` for each attribute (non-string values as JSON, as the control), and
     ``clarified: <question> -> <answer>`` for each entry of an ``answers`` mapping;
   - ``example: <text>`` and ``not: <text>``, one part each;
   - one part per relation type, in order of first appearance:
     ``<type>: <target>[ (<note>)]; <target>[ (<note>)]``, targets in the concept's order.
4. **A relation target** is written as the name the packet gives it: the concept that the
   resolution report says it resolves to (``resolved_to``), when that concept is carried.
   Otherwise (left out, unresolved, ambiguous, or no report entry, as for an imported concept's
   relations) it is written as in the packet.
5. **Imported concepts** (self-contained imports): one line each, as item 3, with the first
   part ``<name> (<kind>, from <package> <version>): ...``.
6. **Pinned imports:** one line, ``Imports not included (the package is needed): <name>
   <version> <hash>; ...``.
7. **Left out:** one line, ``Left out: <entry>; <entry>``, each entry in the control's words
   with the referring concept named as item 8 says and no backticks: ``<from> mentions
   <target>: not included (<reason>)``, ``primary <target>: ...``, ``<from> <type> <target>: ...``.
8. **Names.** A concept is named ``<name>`` wherever this rendering names it (its own line,
   relation targets, left-out entries), or ``<name> [<label>]`` (its qualified id, or
   ``<package>:<qualified id>``) when an entry of the packet's resolution report with ``via``
   ``text`` and class ``resolved`` names it in ``resolved_to`` (an in-text reference ``[[...]]``
   of the intent or of one of the packet's own concepts, a concept's reference to itself
   included; the reference is kept as written), or when another carried concept has the same
   name.
9. ``Notes: <note> <note>``, each note a part.
10. The text ends with one newline. A field whose text holds a line break keeps it, so such a
    concept takes more than one line.

The resolution report is the stored one, or recomputed as the control does (a pinned packet
without a stored report needs its packages, as for the control).

Deterministic; no model calls. Does not change ``tbs.packet02``.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping

from tbs.packet02 import READY, REASON_WORDS, _blocking_words, _mention_question, _text, blocks, packet_resolution, \
    packet_unit
from tbs.resolver import qualified

VERSION = "render02_compact/0.1"


def _end(part: str) -> str:
    part = part.rstrip()
    return part if part.endswith((".", "!", "?", ":")) else part + "."


def resolution_of(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None
                  ) -> list[dict[str, Any]]:
    if "resolution" in doc:
        return list(doc["resolution"])
    return packet_resolution(packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])


def carried_concepts(doc: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any], Mapping[str, Any] | None]]:
    """``(label, concept, import entry or None)`` for each carried concept, in the control's order."""
    out: list[tuple[str, Mapping[str, Any], Mapping[str, Any] | None]] = [
        (qualified((tuple(c["scope"]), c["id"])), c, None) for c in doc["concepts"]]
    out += [(f"{i['name']}:{qualified((tuple(c['scope']), c['id']))}", c, i)
            for i in doc["imports"] for c in i.get("concepts", [])]
    return out


def display_names(doc: Mapping[str, Any], resolution: list[dict[str, Any]]) -> dict[str, str]:
    """Item 8: the name to write for each carried concept's label."""
    carried = carried_concepts(doc)
    counts = Counter(c["name"] for _l, c, _i in carried)
    referred = {e["resolved_to"] for e in resolution
                if e.get("via") == "text" and e.get("class") == "resolved" and e.get("resolved_to")}
    return {label: (f"{c['name']} [{label}]" if counts[c["name"]] > 1 or label in referred else c["name"])
            for label, c, _i in carried}


def concept_line(c: Mapping[str, Any], head: str, targets: Mapping[tuple[str, str], str]) -> str:
    """Item 3: one concept's line. ``targets`` maps ``(type, target as written)`` to the name to write."""
    parts = [f"{head}:" + (f" {c['definition']}" if c["definition"] else "")]
    if c["aliases"]:
        parts.append("also called: " + "; ".join(c["aliases"]))
    parts += [f"constraint: {k}" for k in c["constraints"] if k != c["definition"]]
    for k, v in c["attributes"].items():
        if k == "answers" and isinstance(v, dict):
            parts += [f"clarified: {q} -> {_text(a)}" for q, a in v.items()]
        else:
            parts.append(f"{k}: {_text(v)}")
    parts += [f"example: {e}" for e in c["examples"]]
    parts += [f"not: {e}" for e in c["counterexamples"]]
    by_type: dict[str, list[str]] = {}
    for r in c["relations"]:
        name = targets.get((r["type"], r["target"]), r["target"])
        by_type.setdefault(r["type"], []).append(name + (f" ({r['note']})" if r.get("note") else ""))
    parts += [f"{t}: " + "; ".join(names) for t, names in by_type.items()]
    return " ".join(_end(p) for p in parts)


def render_compact(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    """The compact rendering of a 0.2 packet document (module docstring, items 1 to 10)."""
    resolution = resolution_of(doc, packages)
    names = display_names(doc, resolution)
    intent = doc["intent"].strip()
    lines = ["Handoff:", intent] if "\n" in intent else [f"Handoff: {intent}"]
    if doc["status"] != READY:
        lines.append("Not ready. Clarify before acting:")
        lines += [f"- [message] {_mention_question(m)}" for m in doc["mentions"]]
        lines += [f"- [{q['concept']}] {q['question']}" for q in doc["open_questions"]]
        lines += [f"- [{qualified((tuple(c['scope']), c['id']))}] needs a definition"
                  for c in doc["concepts"] if not c["definition"].strip()]
        with_concepts = {i["name"] for i in doc["imports"] if "concepts" in i}
        lines += [f"- [{e['from'] or 'message'}] {_blocking_words(e, with_concepts)}"
                  for e in resolution if blocks(e)]
    chosen = set(doc["primary"])
    for label, c, entry in carried_concepts(doc):
        if entry is None:
            owned = {(e["via"], e["target"]): names[e["resolved_to"]] for e in resolution
                     if e.get("from") == label and e.get("class") == "resolved" and e.get("resolved_to") in names}
            kind = c["kind"] if label in chosen else f"{c['kind']}, context"
        else:
            owned = {}
            kind = f"{c['kind']}, from {entry['name']} {entry['version']}"
        lines.append(concept_line(c, f"{names[label]} ({kind})", owned))
    pinned = [i for i in doc["imports"] if "concepts" not in i]
    if pinned:
        lines.append("Imports not included (the package is needed): "
                     + "; ".join(f"{i['name']} {i['version']} {i['hash']}" for i in pinned) + ".")
    if doc["closure"]["left_out"]:
        entries = []
        for x in doc["closure"]["left_out"]:
            src = names.get(x["from"], x["from"])
            ref = (f"{src} mentions {x['target']}" if x["via"] == "text"
                   else f"primary {x['target']}" if x["via"] == "primary"
                   else f"{src} {x['via']} {x['target']}")
            entries.append(f"{ref}: not included ({REASON_WORDS[x['reason']]})")
        lines.append("Left out: " + "; ".join(entries) + ".")
    if doc["notes"]:
        lines.append("Notes: " + " ".join(_end(n) for n in doc["notes"]))
    return "\n".join(lines) + "\n"
