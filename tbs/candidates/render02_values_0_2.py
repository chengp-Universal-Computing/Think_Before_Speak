"""Candidate (ADR-0005 §6): a values-only rendering of a ``tbs.packet/0.2`` document, version 0.2.

Pool id ``render02_values_0_2``, kind ``representation``, role ``component``. Its control is
version 0.1, ``tbs/candidates/render02_values.py`` (pool ``render02_values_0_1``), unchanged:
0.1 failed REV-0005's held-back batch on one leak (a blank line at the end of the text) and its
code review, REV-0003, found eight defects. This file answers them (F1 to F8 below are
REV-0003's findings). The 0.2 markdown rendering, ``tbs.packet02.render_markdown``, stays the
reference for "as the control writes it". Written by runner session 47 (2026-11-04).

**What it is for** (as 0.1). A receiver that gets the message and, beside it, the packet's
concepts (as in EXP-0024's and EXP-0034's receiver prompts, which state the message apart from
the material). It keeps what the concepts say and drops what the packet records about itself
and about each concept's place in the workspace.

    from tbs.candidates.render02_values_0_2 import render_values
    text = render_values(doc)       # doc: a tbs.packet/0.2 document (packet02.build or load)

**The rendering**, in order. "As the control writes it" means the same characters as the line
of ``render_markdown(doc)``, before item 8 is applied.

1. **Dropped:** the title and the intent (the message travels beside the rendering), the status
   line, the hash, the ``from ... to ...`` line, every blank line, and for each concept its
   kind, its "(context)" tag, its aliases ("also called") and its relations (type, target and
   note).
2. **"## Clarify before acting"**, when the status is not ``ready``, then the control's lines
   under that heading, as the control writes them: the message's open mentions, the open
   questions, the concepts that need a definition and the blocking references, with the ids the
   control writes.
3. **"## Concepts"** (when the packet carries concepts of its own), then each in the packet's
   order: a heading ``### <name>`` (with its label when item 6 says so; the label is the
   concept's qualified id), the definition when not empty, each constraint that differs from
   the definition (``- constraint: <text>``), the attribute lines of item 7, each example
   (``- example: <text>``) and each counterexample (``- not: <text>``).
4. **"## Imported concepts"** (self-contained imports): each carried imported concept as in
   item 3, always headed ``### <name> `<package>:<qualified id>``` (F1).
5. **"## Imports"** (pinned imports), **"## Left out"** and **"## Notes"**, each with the
   control's lines.
6. **Ids kept where the text needs them.** A concept of the packet's own is headed
   ``### <name> `<label>``` when any of these holds, and ``### <name>`` otherwise:
   a. an entry of the packet's resolution report with ``via`` ``text`` and class ``resolved``
      names it in ``resolved_to`` (an in-text reference of the intent or of one of the
      packet's own concepts);
   b. a line kept under "## Clarify before acting" or "## Left out" names its label: the
      label is the line's bracketed source (``- [<label>] ...``), or the line, split at its
      back quotes, has a piece other than its first and its last equal to the label (F4);
   c. another carried concept (its own or imported) has the same name once both are
      normalised: Unicode NFKC, format characters (category Cf, such as a zero-width space)
      removed, every run of whitespace made one space and the ends stripped, case folded (F8);
   d. its name, written as item 8 writes a heading's name, is empty.
   In-text references (``[[...]]``) stay as written.
7. **Attributes.** An ``answers`` object gives ``- clarified: <question> -> <answer>`` lines.
   Every other key gives ``- <key>: <value>`` (non-string values as JSON), except that a key
   that could read as another line is written ``- attribute <the key as JSON>: <value>`` (F5):
   a key that is not a string, is blank, holds a ``:``, a back quote, ``->`` or a character of
   Unicode category Cc, Cf, Zl or Zp (control and format characters, line and paragraph
   separators), or that, with its whitespace collapsed and its case folded, is or starts with
   (followed by a space) ``also called``, ``constraint``, ``example``, ``not``, ``clarified``
   or ``attribute``. An attributes value that is not an object is one line
   ``- attributes: <the value as JSON>``, and no line when it is null (F7).
8. **Lines** (F2, F6). Every line break inside a field (``\\n``, ``\\r\\n``, ``\\r`` and the
   others ``str.splitlines`` knows) ends a line; trailing whitespace is removed from every line
   and lines left empty are dropped; a line that is not one of the rendering's own headings
   and whose first character other than a space or tab is ``#`` gets a backslash before that
   ``#``. A heading's name is written on one line, every run of whitespace in it made one
   space and the ends stripped. The lines are joined with ``\\n`` and the text ends with one
   newline; a packet with nothing to render gives the empty string.

The resolution report is the stored one, or recomputed as the control does (a pinned packet
without a stored report needs its packages, as for the control).

**Known limits, by design:** without aliases, a word of the message that is only an alias of a
concept is not tied to that concept; without relations, their notes are lost; without kinds, a
rule and a term read alike. Shared with the control: a written reference such as ``[[t]]``
inside a scoped concept can resolve to another concept than the one labelled ``t`` (F3); a
field's second and later lines are not indented, so one that starts with ``- `` reads like a
line of its own; a name holding back quotes can look like a label.

Deterministic; no model calls. Does not change ``tbs.packet02`` or version 0.1.
"""

from __future__ import annotations

import json
import unicodedata
from collections import Counter
from typing import Any, Iterable, Mapping

from tbs.packet02 import (READY, REASON_WORDS, _blocking_words, _mention_question, _text, blocks, packet_resolution,
                          packet_unit)
from tbs.resolver import qualified

VERSION = "render02_values/0.2"
RESERVED_KEYS = ("also called", "constraint", "example", "not", "clarified", "attribute")
MARKED_CATEGORIES = ("Cc", "Cf", "Zl", "Zp")


def resolution_of(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None
                  ) -> list[dict[str, Any]]:
    """The packet's resolution report: the stored one, or recomputed as the control does."""
    if "resolution" in doc:
        return list(doc["resolution"])
    return packet_resolution(packet_unit(doc, packages), doc["closure"]["left_out"], doc["intent"])


def clarify_lines(doc: Mapping[str, Any], resolution: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """``(bracketed source, line)`` for each of the control's lines under "## Clarify before
    acting" (empty when the packet is ready)."""
    if doc["status"] == READY:
        return []
    out = [("message", f"- [message] {_mention_question(m)}") for m in doc["mentions"]]
    out += [(q["concept"], f"- [{q['concept']}] {q['question']}") for q in doc["open_questions"]]
    for c in doc["concepts"]:
        if not c["definition"].strip():
            label = qualified((tuple(c["scope"]), c["id"]))
            out.append((label, f"- [{label}] needs a definition"))
    carried = {i["name"] for i in doc["imports"] if "concepts" in i}
    for e in resolution:
        if blocks(e):
            source = e["from"] or "message"
            out.append((source, f"- [{source}] {_blocking_words(e, carried)}"))
    return out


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


def heading_name(name: str) -> str:
    """Item 8: a heading's name on one line, each run of whitespace made one space."""
    return " ".join(name.split())


def name_key(name: str) -> str:
    """Item 6c: the form two names are compared in."""
    s = unicodedata.normalize("NFKC", name)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf")
    return unicodedata.normalize("NFKC", " ".join(s.split()).casefold())


def quoted_pieces(line: str) -> set[str]:
    """Item 6b: the pieces of ``line`` between two back quotes."""
    return set(line.split("`")[1:-1])


def labels_needed(doc: Mapping[str, Any], resolution: list[dict[str, Any]],
                  kept: Iterable[tuple[str | None, str]]) -> set[str]:
    """Item 6 (and item 4): the labels that headings show. ``kept``: ``(bracketed source or
    None, line)`` for each line kept under "## Clarify before acting" and "## Left out"."""
    carried = carried_concepts(doc)
    keys = Counter(name_key(c["name"]) for _l, c, _p in carried)
    need = {label for label, c, pkg in carried
            if pkg or keys[name_key(c["name"])] > 1 or not heading_name(c["name"])}
    need |= {e["resolved_to"] for e in resolution
             if e.get("via") == "text" and e.get("class") == "resolved" and e.get("resolved_to")}
    named: set[str] = set()
    for source, line in kept:
        if source is not None:
            named.add(source)
        named |= quoted_pieces(line)
    need |= {label for label, _c, _p in carried if label in named}
    return need


def key_text(key: Any) -> str:
    """Item 7: an attribute key as its line writes it."""
    if (isinstance(key, str) and key.strip() and ":" not in key and "`" not in key and "->" not in key
            and not any(unicodedata.category(ch) in MARKED_CATEGORIES for ch in key)):
        norm = " ".join(key.split()).casefold()
        if not any(norm == w or norm.startswith(w + " ") for w in RESERVED_KEYS):
            return key
    return "attribute " + json.dumps(key, ensure_ascii=False)


def attribute_lines(attrs: Any) -> list[str]:
    """Item 7's lines for one concept's attributes value."""
    if attrs is None:
        return []
    if not isinstance(attrs, Mapping):
        return [f"- attributes: {json.dumps(attrs, ensure_ascii=False)}"]
    lines = []
    for k, v in attrs.items():
        if k == "answers" and isinstance(v, Mapping):
            lines += [f"- clarified: {q} -> {_text(a)}" for q, a in v.items()]
        else:
            lines.append(f"- {key_text(k)}: {_text(v)}")
    return lines


def concept_value_lines(c: Mapping[str, Any]) -> list[str]:
    """Item 3's lines after the heading, before item 8."""
    lines = []
    if c["definition"]:
        lines.append(c["definition"])
    lines += [f"- constraint: {k}" for k in c["constraints"] if k != c["definition"]]
    lines += attribute_lines(c.get("attributes"))
    lines += [f"- example: {e}" for e in c["examples"]]
    lines += [f"- not: {e}" for e in c["counterexamples"]]
    return lines


def text_lines(entries: Iterable[str]) -> list[str]:
    """Item 8 for lines that are not the rendering's own headings."""
    out = []
    for entry in entries:
        for line in entry.splitlines():
            line = line.rstrip()
            body = line.lstrip(" \t")
            if not line:
                continue
            if body.startswith("#"):
                line = line[:len(line) - len(body)] + "\\" + body
            out.append(line)
    return out


def concept_heading(c: Mapping[str, Any], label: str, labelled: bool) -> str:
    parts = [p for p in (heading_name(c["name"]), f"`{label}`" if labelled else "") if p]
    return "### " + " ".join(parts)


def render_values(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    """The values-only rendering, version 0.2, of a 0.2 packet document (module docstring)."""
    resolution = resolution_of(doc, packages)
    clarify = clarify_lines(doc, resolution)
    left = left_out_lines(doc)
    need = labels_needed(doc, resolution, list(clarify) + [(None, line) for line in left])
    lines: list[str] = []
    if clarify:
        lines.append("## Clarify before acting")
        lines += text_lines(line for _s, line in clarify)
    carried = carried_concepts(doc)
    own = [(label, c) for label, c, pkg in carried if not pkg]
    imported = [(label, c) for label, c, pkg in carried if pkg]
    for heading, group in (("## Concepts", own), ("## Imported concepts", imported)):
        if group:
            lines.append(heading)
            for label, c in group:
                lines.append(concept_heading(c, label, label in need))
                lines += text_lines(concept_value_lines(c))
    pinned = [i for i in doc["imports"] if "concepts" not in i]
    if pinned:
        lines.append("## Imports")
        lines += text_lines(f"- `{i['name']}` {i['version']} `{i['hash']}` (not included; the package is needed)"
                            for i in pinned)
    if left:
        lines.append("## Left out")
        lines += text_lines(left)
    if doc["notes"]:
        lines.append("## Notes")
        lines += text_lines(f"- {n}" for n in doc["notes"])
    return "\n".join(lines) + "\n" if lines else ""
