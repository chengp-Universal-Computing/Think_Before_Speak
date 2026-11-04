"""TBS 0.2 concept references: the reference parser (``docs/protocol/tbs-0.2.md``, section 3).

A reference names a concept from inside a text field:

- ``[[id]]``: unqualified, resolved by lexical scope;
- ``[[a/b/id]]``: section-qualified, the path absolute from the root;
- ``[[pkg:id]]``: exported by an imported package;
- any of these pinned to a content hash with ``@sha256:<64 lowercase hex digits>``.

Relation targets use the same grammar without the brackets, so a 0.1 target (a plain id) is
the unqualified case.

This module only finds and parses references. Resolving them (scope, packages, pins and
cycles) is the resolver's job (spec section 4). It is deterministic, and it imports nothing from
the 0.1 packet code, so the runner's 0.1 path (``tbs.composer``) is untouched.

Portability. A JavaScript port (the MV3 extension) has to find exactly the same references:

- ``REF_PATTERN``, ``URL_PATTERN`` and ``MALFORMED_PATTERN`` use only the common subset of
  Python ``re`` and JavaScript ``RegExp``: no flags, no named groups, no lookaround, no ``.``,
  ``\\s``, ``\\w``, ``\\d`` or ``\\b``. ``tests/test_references.py`` checks this.
- The masking rules (fenced blocks, code spans, paragraphs) are line and run based, so a port
  can follow them step by step. Lines are split at ``\\n`` only.
- ``docs/protocol/conformance/references-0.2.json`` holds shared cases that both
  implementations must pass.
- Offsets (``start`` and ``end``) count Python code points; JavaScript counts UTF-16 code
  units. They are diagnostics only and must never enter a hash or a report a receiver compares.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterator, Mapping

SLUG = r"[a-z0-9]+(?:[-_.][a-z0-9]+)*"
_DIGEST_HEX = r"[0-9a-f]{64}"
_TARGET_BODY = (r"(?:(" + SLUG + r"):)?((?:" + SLUG + r"/)*)(" + SLUG + r")"
                r"(?:@sha256:(" + _DIGEST_HEX + r"))?")

#: A reference in text. Groups: 1 package, 2 section path with its trailing ``/``, 3 id, 4 digest.
REF_PATTERN = r"\[\[" + _TARGET_BODY + r"\]\]"
#: A relation target: the reference grammar without the brackets. Match it in full.
TARGET_PATTERN = _TARGET_BODY
#: A URL: a scheme of either case, ``://``, then everything up to ASCII whitespace. The scheme
#: is capped at 32 characters: with ``*`` instead, every start position in a long run of letters
#: would rescan the run, which is quadratic in Python and in JavaScript alike.
URL_PATTERN = r"[A-Za-z][A-Za-z0-9+.-]{0,31}://[^ \t\n\r\f\v]+"
#: Bracketed text that a ``malformed`` lint reports when it is not a reference.
MALFORMED_PATTERN = r"\[\[[^\[\]\n]{1,200}\]\]"

#: Text fields of a concept, in the order their references are listed (spec section 3.3).
TEXT_FIELDS = ("definition", "constraints", "examples", "counterexamples", "open_questions")

_REF_RE = re.compile(REF_PATTERN)
_TARGET_RE = re.compile(TARGET_PATTERN)
_URL_RE = re.compile(URL_PATTERN)
_MALFORMED_RE = re.compile(MALFORMED_PATTERN)
_RUN_RE = re.compile(r"`+")
# Internal line rules (Python only; a port implements the same rules, not these regexes).
_FENCE_OPEN_RE = re.compile(r" {0,3}(`{3,}|~{3,})([^\n]*)")
_FENCE_CLOSE_RE = re.compile(r" {0,3}(`{3,}|~{3,})[ \t\r]*")
_BLANK_RE = re.compile(r"[ \t\r]*")


@dataclass(frozen=True)
class Target:
    """A parsed reference target. ``digest`` keeps its ``sha256:`` prefix ("" when unpinned)."""

    id: str
    section: tuple[str, ...] = ()
    package: str = ""
    digest: str = ""

    @property
    def form(self) -> str:
        """``package``, ``section`` or ``unqualified`` (spec section 4.2, steps 1 to 3)."""
        if self.package:
            return "package"
        return "section" if self.section else "unqualified"

    @property
    def qualified(self) -> str:
        """The target without its pin."""
        pkg = self.package + ":" if self.package else ""
        return pkg + "".join(s + "/" for s in self.section) + self.id

    def __str__(self) -> str:
        return self.qualified + ("@" + self.digest if self.digest else "")

    def reference(self) -> str:
        """The canonical in-text form, ``[[...]]``."""
        return "[[" + str(self) + "]]"

    def to_dict(self) -> dict[str, Any]:
        return {"package": self.package, "section": list(self.section), "id": self.id,
                "digest": self.digest}


@dataclass(frozen=True)
class Occurrence:
    """One reference of a concept or packet.

    ``via`` is the relation type for a relation target and ``text`` for an in-text reference.
    ``field`` is a JSON Pointer (RFC 6901) to the string inside the concept or packet object.
    """

    target: Target
    via: str
    field: str
    raw: str
    start: int = 0
    end: int = 0

    def to_dict(self) -> dict[str, Any]:
        """The portable part: no offsets."""
        return {"field": self.field, "via": self.via, "target": str(self.target)}


@dataclass(frozen=True)
class Lint:
    """Text that looks like a reference but is not one. It stays literal text."""

    kind: str
    field: str
    via: str
    raw: str
    start: int = 0
    end: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "field": self.field, "via": self.via, "raw": self.raw}


@dataclass
class Scan:
    references: list[Occurrence] = field(default_factory=list)
    lints: list[Lint] = field(default_factory=list)

    def extend(self, other: "Scan") -> None:
        self.references.extend(other.references)
        self.lints.extend(other.lints)

    def to_dict(self) -> dict[str, Any]:
        return {"references": [r.to_dict() for r in self.references],
                "lints": [x.to_dict() for x in self.lints]}


# ---------------------------------------------------------------------------- targets
def parse_target(text: str) -> Target | None:
    """Parse a relation target (no brackets); ``None`` if it is not in the grammar."""
    m = _TARGET_RE.fullmatch(text)
    return _target(m) if m else None


def _target(m: "re.Match[str]") -> Target:
    pkg, path, ident, digest = m.group(1, 2, 3, 4)
    return Target(id=ident, section=tuple(path.split("/")[:-1]) if path else (),
                  package=pkg or "", digest="sha256:" + digest if digest else "")


# ---------------------------------------------------------------------------- masking
def masked_spans(text: str) -> list[tuple[int, int, str]]:
    """Where references are not recognised, as sorted ``(start, end, kind)`` spans.

    The rules (spec section 3.2), applied in this order:

    1. ``fence``: a line that starts, after at most 3 spaces, with 3 or more backticks or
       tildes opens a fenced block, except that a backtick opener whose rest of line contains a
       backtick is not one (it is inline code). The block runs to the first later line that is,
       after at most 3 spaces, a run of the same character at least as long followed only by
       spaces, tabs or ``\\r``. An unclosed block runs to the end of the text. Indented code
       blocks are not masked.
    2. ``code``: outside fenced blocks, text is cut into paragraphs at blank lines (lines of
       only spaces, tabs and ``\\r``) and at fence lines. Within a paragraph, a backtick run of
       length n opens a code span and the next run of exactly length n closes it, as in
       CommonMark. An opener with no closer is literal text, and the scan goes on after it.
       Backslash escapes are not recognised.
    3. ``url``: in the text left over, each ``URL_PATTERN`` match.
    """
    lines = text.split("\n")
    starts: list[int] = []
    pos = 0
    for line in lines:
        starts.append(pos)
        pos += len(line) + 1
    spans: list[tuple[int, int, str]] = []
    para: list[int] = []

    def flush() -> None:
        if para:
            spans.extend(_code_spans(text, starts[para[0]], starts[para[-1]] + len(lines[para[-1]])))
            para.clear()

    i = 0
    while i < len(lines):
        opener = _FENCE_OPEN_RE.fullmatch(lines[i])
        if opener and not (opener.group(1)[0] == "`" and "`" in opener.group(2)):
            flush()
            char, length = opener.group(1)[0], len(opener.group(1))
            j = i + 1
            while j < len(lines):
                closer = _FENCE_CLOSE_RE.fullmatch(lines[j])
                if closer and closer.group(1)[0] == char and len(closer.group(1)) >= length:
                    break
                j += 1
            last = min(j, len(lines) - 1)
            spans.append((starts[i], starts[last] + len(lines[last]), "fence"))
            i = last + 1
            continue
        if _BLANK_RE.fullmatch(lines[i]):
            flush()
        else:
            para.append(i)
        i += 1
    flush()
    spans.sort()
    urls = [(m.start(), m.end(), "url") for gs, ge in _gaps(spans, len(text))
            for m in _URL_RE.finditer(text, gs, ge)]
    return sorted(spans + urls)


def _code_spans(text: str, start: int, end: int) -> list[tuple[int, int, str]]:
    runs = [(m.start(), m.end()) for m in _RUN_RE.finditer(text, start, end)]
    nxt: list[int | None] = [None] * len(runs)   # index of the next run of the same length
    last_of: dict[int, int] = {}
    for k in range(len(runs) - 1, -1, -1):
        n = runs[k][1] - runs[k][0]
        nxt[k] = last_of.get(n)
        last_of[n] = k
    out = []
    k = 0
    while k < len(runs):
        q = nxt[k]
        if q is None:
            k += 1            # no closer: the opener is literal text
            continue
        out.append((runs[k][0], runs[q][1], "code"))
        k = q + 1
    return out


def _gaps(spans: list[tuple[int, int, str]], length: int) -> Iterator[tuple[int, int]]:
    pos = 0
    for s, e, _kind in spans:
        if s > pos:
            yield pos, s
        pos = max(pos, e)
    if pos < length:
        yield pos, length


# ---------------------------------------------------------------------------- scanning
def scan_text(text: str, field: str = "", via: str = "text") -> Scan:
    """References and ``malformed`` lints in one string, in order of position."""
    out = Scan()
    for gs, ge in _gaps(masked_spans(text), len(text)):
        found = set()
        for m in _REF_RE.finditer(text, gs, ge):
            found.add((m.start(), m.end()))
            out.references.append(Occurrence(_target(m), via, field, m.group(0), m.start(), m.end()))
        for m in _MALFORMED_RE.finditer(text, gs, ge):
            if (m.start(), m.end()) not in found:
                out.lints.append(Lint("malformed", field, via, m.group(0), m.start(), m.end()))
    out.references.sort(key=lambda r: r.start)
    out.lints.sort(key=lambda x: x.start)
    return out


def text_fields(concept: Mapping[str, Any] | Any) -> Iterator[tuple[str, str]]:
    """``(JSON Pointer, string)`` for every text field of a concept, in reference order.

    Order: ``definition``; ``constraints``, ``examples``, ``counterexamples`` and
    ``open_questions`` item by item; string attribute values, recursively, with object keys in
    code-point order and list items in order; then each relation's ``note``. ``id``, ``name``,
    ``kind``, ``source``, ``scope`` and ``aliases`` are not text fields.
    """
    d = _as_dict(concept)
    for name in TEXT_FIELDS:
        value = d.get(name)
        if isinstance(value, str):
            yield "/" + name, value
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    yield f"/{name}/{i}", item
    yield from _strings(d.get("attributes"), "/attributes")
    for i, rel in enumerate(d.get("relations") or []):
        note = _rel_field(rel, "note")
        if isinstance(note, str) and note:
            yield f"/relations/{i}/note", note


def concept_references(concept: Mapping[str, Any] | Any) -> Scan:
    """A concept's references (spec section 3.3): its relations in the order written, then its
    in-text references in field order and then by position.

    A relation target outside the grammar (for example ``Bad Id``) is reported as a
    ``malformed`` lint with the relation type as ``via``; the resolver decides what it means.
    Accepts a concept dict (0.1 or 0.2) or a ``tbs.concept.Concept``.
    """
    d = _as_dict(concept)
    out = Scan()
    for i, rel in enumerate(d.get("relations") or []):
        target, rtype = _rel_field(rel, "target"), _rel_field(rel, "type")
        ptr = f"/relations/{i}/target"
        parsed = parse_target(target) if isinstance(target, str) else None
        if parsed is None:
            out.lints.append(Lint("malformed", ptr, rtype, str(target), 0, len(str(target))))
        else:
            out.references.append(Occurrence(parsed, rtype, ptr, target, 0, len(target)))
    for ptr, text in text_fields(d):
        out.extend(scan_text(text, ptr))
    return out


def _as_dict(concept: Mapping[str, Any] | Any) -> Mapping[str, Any]:
    if isinstance(concept, Mapping):
        return concept
    return concept.to_dict(include_hash=False)


def _rel_field(rel: Any, key: str) -> Any:
    """A relation's field, whether the relation is a dict or a ``tbs.concept.Relation``."""
    return rel.get(key, "") if isinstance(rel, Mapping) else getattr(rel, key, "")


def _strings(value: Any, ptr: str) -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield ptr, value
    elif isinstance(value, Mapping):
        for key in sorted(value):
            yield from _strings(value[key], ptr + "/" + _escape(str(key)))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _strings(item, f"{ptr}/{i}")


def _escape(key: str) -> str:
    """JSON Pointer token escaping (RFC 6901): ``~`` as ``~0``, ``/`` as ``~1``."""
    return key.replace("~", "~0").replace("/", "~1")
