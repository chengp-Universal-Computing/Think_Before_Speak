"""Candidate (ADR-0005 §6): a values-only rendering of a ``tbs.packet/0.2`` document.

Pool id ``render02_values_0_1``, kind ``representation``, role ``component``. Its control is the
0.2 markdown rendering, ``tbs.packet02.render_markdown`` (EXP-0024's arms 3 and 3L; EXP-0034's 3,
3L and 3S). Written by runner session 46 (2026-11-04).

**What it is for.** A receiver that gets the message and, beside it, the packet's concepts (as in
EXP-0024's and EXP-0034's receiver prompts, which state the message apart from the material). It
keeps what the concepts say and drops what the packet records about itself and about each
concept's place in the workspace. EXP-0036 estimated its size by cutting the control's lines
(``research/experiments/exp_0036_renderings.values_view``: x0.633 and x0.648 of the control's
characters on EXP-0024's packets, every required value kept). This module renders the packet
document itself; on a packet without sender, receiver, multi-line intent, multi-line field or
in-text reference, its text is the estimate's plus a final newline.

    from tbs.candidates.render02_values import render_values
    text = render_values(doc)       # doc: a tbs.packet/0.2 document (packet02.build or load)

**The rendering**, in order. "As the control writes it" means the same characters as the line
of ``render_markdown(doc)``.

1. **Dropped:** the title and the intent (the message travels beside the rendering), the status
   line, the hash, the ``from ... to ...`` line, and every blank line between blocks.
2. **"## Clarify before acting"**, when the status is not ``ready``, then the control's lines
   under that heading, as the control writes them: the message's open mentions, the open
   questions, the concepts that need a definition and the blocking references, with the ids the
   control writes.
3. **"## Concepts"** (when the packet carries concepts), then each carried concept in the
   packet's order:
   - ``### <name>``: no id, kind or "(context)" tag, except as item 6 says;
   - the definition, when not empty;
   - then, as the control writes them: each constraint that differs from the definition
     (``- constraint: ...``), each attribute (``- <key>: <value>``; non-string values as JSON;
     ``answers`` as ``- clarified: <question> -> <answer>`` lines), each example
     (``- example: ...``) and each counterexample (``- not: ...``).
   - **Dropped:** the aliases ("also called") and the relations (type, target and note).
4. **"## Imported concepts"** (self-contained imports): each carried imported concept as in
   item 3, headed ``### <name>`` with no package tag.
5. **"## Imports"** (pinned imports), **"## Left out"** and **"## Notes"**, each with the
   control's lines. They tell the reader what the packet does not carry.
6. **Ids kept where the text needs them.** A concept is headed ``### <name> `<label>``` (its
   qualified id, or ``<package>:<qualified id>`` for an imported one) when an entry of the
   packet's resolution report with ``via`` ``text`` and class ``resolved`` names it in
   ``resolved_to`` (an in-text reference ``[[...]]`` of the intent or of one of the packet's own
   concepts, a concept's reference to itself included; the reference is kept as written), or
   when another carried concept has the same name. Every other heading has the name alone.
7. The text ends with one newline; a packet with nothing to render gives the empty string.

The resolution report is the stored one, or recomputed as the control does (a pinned packet
without a stored report needs its packages, as for the control).

**Known limits, by design:** without aliases, a word of the message that is only an alias of a
concept is not tied to that concept in the rendering; without relations, their notes (which
can carry meaning no check tests) are lost; without kinds, a rule and a term read alike.

Deterministic; no model calls. Does not change ``tbs.packet02``.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping

from tbs.packet02 import (READY, REASON_WORDS, _blocking_words, _mention_question, _text, blocks, packet_resolution,
                          packet_unit)
from tbs.resolver import qualified

VERSION = "render02_values/0.1"


def resolution_of(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None
                  ) -> list[dict[str, Any]]:
    """The packet's resolution report: the stored one, or recomputed as the control does."""
    if "resolution" in doc:
        return list(doc["resolution"])
    return packet_resolution(packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])


def clarify_lines(doc: Mapping[str, Any], resolution: list[dict[str, Any]]) -> list[str]:
    """The control's lines under "## Clarify before acting" (empty when the packet is ready)."""
    if doc["status"] == READY:
        return []
    lines = [f"- [message] {_mention_question(m)}" for m in doc["mentions"]]
    lines += [f"- [{q['concept']}] {q['question']}" for q in doc["open_questions"]]
    lines += [f"- [{qualified((tuple(c['scope']), c['id']))}] needs a definition"
              for c in doc["concepts"] if not c["definition"].strip()]
    carried = {i["name"] for i in doc["imports"] if "concepts" in i}
    lines += [f"- [{e['from'] or 'message'}] {_blocking_words(e, carried)}" for e in resolution if blocks(e)]
    return lines


def left_out_lines(doc: Mapping[str, Any]) -> list[str]:
    """The control's lines under "## Left out"."""
    out = []
    for x in doc["closure"]["left_out"]:
        ref = (f"`{x['from']}` mentions `{x['target']}`" if x["via"] == "text"
               else f"primary `{x['target']}`" if x["via"] == "primary"
               else f"`{x['from']}` {x['via']} `{x['target']}`")
        out.append(f"- {ref}: not included ({REASON_WORDS[x['reason']]})")
    return out


def carried_concepts(doc: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any], str]]:
    """``(label, concept, package)`` for each carried concept: the packet's own (package ``""``),
    then each self-contained import's, as the control lists them."""
    out = [(qualified((tuple(c["scope"]), c["id"])), c, "") for c in doc["concepts"]]
    out += [(f"{i['name']}:{qualified((tuple(c['scope']), c['id']))}", c, i["name"])
            for i in doc["imports"] for c in i.get("concepts", [])]
    return out


def labels_needed(doc: Mapping[str, Any], resolution: list[dict[str, Any]]) -> set[str]:
    """Item 6: the labels of carried concepts that a resolved in-text reference names, and of
    carried concepts whose name another carried concept also has."""
    carried = carried_concepts(doc)
    names = Counter(c["name"] for _l, c, _p in carried)
    need = {label for label, c, _p in carried if names[c["name"]] > 1}
    need |= {e["resolved_to"] for e in resolution
             if e.get("via") == "text" and e.get("class") == "resolved" and e.get("resolved_to")}
    return need


def concept_value_lines(c: Mapping[str, Any]) -> list[str]:
    """Item 3's lines after the heading, as the control writes them, without aliases or relations."""
    lines = []
    if c["definition"]:
        lines.append(c["definition"])
    lines += [f"- constraint: {k}" for k in c["constraints"] if k != c["definition"]]
    for k, v in c["attributes"].items():
        if k == "answers" and isinstance(v, dict):
            lines += [f"- clarified: {q} -> {_text(a)}" for q, a in v.items()]
        else:
            lines.append(f"- {k}: {_text(v)}")
    lines += [f"- example: {e}" for e in c["examples"]]
    lines += [f"- not: {e}" for e in c["counterexamples"]]
    return lines


def render_values(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    """The values-only rendering of a 0.2 packet document (module docstring, items 1 to 7)."""
    resolution = resolution_of(doc, packages)
    need = labels_needed(doc, resolution)
    lines: list[str] = []
    clarify = clarify_lines(doc, resolution)
    if clarify:
        lines.append("## Clarify before acting")
        lines += clarify
    carried = carried_concepts(doc)
    own = [(label, c) for label, c, pkg in carried if not pkg]
    imported = [(label, c) for label, c, pkg in carried if pkg]
    for heading, group in (("## Concepts", own), ("## Imported concepts", imported)):
        if group:
            lines.append(heading)
            for label, c in group:
                lines.append(f"### {c['name']} `{label}`" if label in need else f"### {c['name']}")
                lines += concept_value_lines(c)
    pinned = [i for i in doc["imports"] if "concepts" not in i]
    if pinned:
        lines.append("## Imports")
        lines += [f"- `{i['name']}` {i['version']} `{i['hash']}` (not included; the package is needed)"
                  for i in pinned]
    if doc["closure"]["left_out"]:
        lines.append("## Left out")
        lines += left_out_lines(doc)
    if doc["notes"]:
        lines.append("## Notes")
        lines += [f"- {n}" for n in doc["notes"]]
    return "\n".join(lines) + "\n" if lines else ""
