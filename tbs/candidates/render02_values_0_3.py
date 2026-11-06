"""Candidate (ADR-0005 §6): a values-only rendering of a ``tbs.packet/0.2`` document, version 0.3.

Pool id ``render02_values_0_3``, kind ``representation``, role ``component``. Its control is
version 0.2, ``tbs/candidates/render02_values_0_2.py`` (pool ``render02_values_0_2``), frozen and
unchanged. 0.3 is 0.2 with one defect fixed: REV-0006's F1 (high). Nothing else of REV-0006 (F2
to F10) is answered here. 0.2's specification (its module docstring: items 1 to 8 and its known
limits) holds for 0.3 word for word, except for the JSON form of item 7 below. Written in Cycle 05
(EXP-0049, 2026-11-06) as the isolated F1 fix that the founder's taskbook asks for (decision D-02);
it is not promoted, and promotion is the owner's decision.

    from tbs.candidates.render02_values_0_3 import render_values
    text = render_values(doc)       # doc: a tbs.packet/0.2 document (packet02.build or load)

**The defect (F1).** 0.2's item 7 writes four kinds of text as one JSON token: a marked attribute
key (``- attribute <the key as JSON>: <value>``), an attribute value that is not a string
(``- <key>: <JSON>``), an attributes value that is not an object (``- attributes: <JSON>``) and a
clarified answer that is not a string (``- clarified: <question> -> <JSON>``). It writes them with
``json.dumps(..., ensure_ascii=False)``, which escapes U+0000 to U+001F but leaves U+0085 (next
line), U+2028 (line separator) and U+2029 (paragraph separator) raw. Item 8 then ends a line at
every ``str.splitlines`` boundary, so the token is cut and its tail becomes a line of its own that
can read as any line: a constraint, an example or a heading the packet does not have.

**The change (item 7's JSON form).** Each of those four tokens is ``json_token(value)``: the text
``json.dumps(value, ensure_ascii=False)`` with every character of Unicode category Cc (control),
Cf (format), Zl (line separator), Zp (paragraph separator) or Cs (surrogate) written as a JSON
escape: a backslash, ``u`` and four lowercase hex digits, as ``json.dumps`` writes its own
escapes, and a character above U+FFFF as the escapes of its two UTF-16 surrogates. This is safe
because, outside its string literals, ``json.dumps`` writes only ASCII punctuation, spaces, digits
and the letters of numbers, ``true``, ``false`` and ``null``, none of them in those categories, and
its own escapes inside a string literal are ASCII as well.
So each such character stands raw inside a string literal, where its escape is valid JSON for the
same character. Hence:

- the token holds no line boundary (every ``str.splitlines`` boundary, ``\\n``, ``\\r``, ``\\v``,
  ``\\f``, U+001C to U+001E, U+0085, U+2028 and U+2029, is of category Cc, Zl or Zp), so item 8
  never cuts it;
- ``json.loads(json_token(value)) == value`` for every value of a packet document: strings,
  numbers, booleans, null, and lists and objects with string keys, as ``packet02.load`` gives
  them (``build`` and ``load`` refuse NaN, infinities and lone surrogates). A hand-made document
  that holds a lone surrogate in a JSON-written token gets its escape too, so the text stays
  encodable as UTF-8 and the surrogate decodes back (except that a high surrogate directly
  followed by a low one decodes as the one character the pair stands for, as in any JSON); a lone
  surrogate in text written raw, an unmarked key included, stays raw, as in 0.2;
- no format character (a bidirectional override such as U+202E, a zero-width space, a tag
  character) stands raw inside a token, so none can reorder or hide part of a key or value written
  as JSON;
- a token is 0.2's token whenever 0.2's holds none of those characters, so on every packet whose
  JSON-written tokens hold none, 0.3's text is byte-identical to 0.2's.

Which keys are marked is 0.2's rule, unchanged (``render02_values_0_2.key_text`` decides), and
everything else is 0.2's code: imported, or copied where it calls the two changed functions.

**Input domain.** Every string is legal in every field: ``docs/protocol/tbs-0.2.md`` (§2, §7.2)
sets no limit on the characters of names, definitions, attribute keys or values. 0.3 drops no
character and changes none in meaning: an escaped character is still there, written the way JSON
writes it, and decodes back to itself.

**What 0.3 guarantees beyond 0.2:** no JSON token of item 7 is cut. Each stands whole on one line
of the text and decodes exactly to the packet's key or value, so a marked key's line, a line with
an attribute value that is not a string, the ``- attributes:`` line and the line of a clarified
answer that is not a string are each one line, unless raw text on the same line (a string value
after a marked key, a clarified question) holds a line boundary of its own: that text keeps 0.2's
handling.

**Residual limits, stated and not fixed (0.2's, unchanged):** text written raw is not escaped. A
definition, constraint, example, counterexample, string attribute value, string clarified answer,
clarified question, note, open question or mention text that holds a line boundary still ends a
line there, and its second and later lines are not indented, so one that starts with ``- `` reads
like a line of its own (0.2's known limit, shared with the markdown control). An empty string
answer leaves ``- clarified: <question> ->``, since item 8 strips the line's end (0.2's too).
REV-0006's F2 to F10 stand as they stand on 0.2. The categories come from the running Python's
Unicode database (``unicodedata.unidata_version``), as 0.2's marking rule does.

Deterministic; no model calls. Does not change ``tbs.packet02`` or version 0.2: it imports 0.2's
functions and re-implements only the two that write a JSON token (``key_text`` and
``attribute_lines``) and the two that call them (``concept_value_lines`` and ``render_values``).
"""

from __future__ import annotations

import json
import unicodedata
from typing import Any, Mapping

from tbs.candidates import render02_values_0_2 as v02
from tbs.candidates.render02_values_0_2 import (MARKED_CATEGORIES, RESERVED_KEYS, carried_concepts, clarify_lines,
                                                concept_heading, heading_name, labels_needed, left_out_lines,
                                                name_key, quoted_pieces, resolution_of, text_lines)

VERSION = "render02_values/0.3"
#: the categories whose characters a JSON token writes as escapes: 0.2's marking categories and Cs
ESCAPED_CATEGORIES = MARKED_CATEGORIES + ("Cs",)
BACKSLASH = chr(0x5C)

__all__ = ["VERSION", "ESCAPED_CATEGORIES", "RESERVED_KEYS", "MARKED_CATEGORIES", "json_token", "text_of",
           "key_text", "attribute_lines", "concept_value_lines", "render_values", "carried_concepts",
           "clarify_lines", "concept_heading", "heading_name", "labels_needed", "left_out_lines", "name_key",
           "quoted_pieces", "resolution_of", "text_lines"]


def _hex4(n: int) -> str:
    return BACKSLASH + "u" + format(n, "04x")


def escape(ch: str) -> str:
    """One character as a JSON escape (two surrogate escapes above U+FFFF)."""
    n = ord(ch)
    if n > 0xFFFF:
        n -= 0x10000
        return _hex4(0xD800 + (n >> 10)) + _hex4(0xDC00 + (n & 0x3FF))
    return _hex4(n)


def json_token(value: Any) -> str:
    """Item 7's JSON form: ``json.dumps(value, ensure_ascii=False)`` with every character of
    ``ESCAPED_CATEGORIES`` written as its escape (module docstring)."""
    text = json.dumps(value, ensure_ascii=False)
    return "".join(escape(ch) if unicodedata.category(ch) in ESCAPED_CATEGORIES else ch for ch in text)


def text_of(value: Any) -> str:
    """Item 7: a value as its line writes it: a string as it is, any other value as ``json_token``."""
    return value if isinstance(value, str) else json_token(value)


def key_text(key: Any) -> str:
    """Item 7: an attribute key as its line writes it. 0.2's rule decides whether the key is
    marked; a marked key is ``attribute`` and the key as ``json_token``."""
    if isinstance(key, str) and v02.key_text(key) == key:
        return key
    return "attribute " + json_token(key)


def attribute_lines(attrs: Any) -> list[str]:
    """Item 7's lines for one concept's attributes value."""
    if attrs is None:
        return []
    if not isinstance(attrs, Mapping):
        return [f"- attributes: {json_token(attrs)}"]
    lines = []
    for k, v in attrs.items():
        if k == "answers" and isinstance(v, Mapping):
            lines += [f"- clarified: {q} -> {text_of(a)}" for q, a in v.items()]
        else:
            lines.append(f"- {key_text(k)}: {text_of(v)}")
    return lines


def concept_value_lines(c: Mapping[str, Any]) -> list[str]:
    """Item 3's lines after the heading, before item 8 (0.2's, with this module's item 7)."""
    lines = []
    if c["definition"]:
        lines.append(c["definition"])
    lines += [f"- constraint: {k}" for k in c["constraints"] if k != c["definition"]]
    lines += attribute_lines(c.get("attributes"))
    lines += [f"- example: {e}" for e in c["examples"]]
    lines += [f"- not: {e}" for e in c["counterexamples"]]
    return lines


def render_values(doc: Mapping[str, Any], packages: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    """The values-only rendering, version 0.3, of a 0.2 packet document (module docstring): 0.2's
    ``render_values`` with this module's ``concept_value_lines``."""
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
