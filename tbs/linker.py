"""TBS 0.2 mention linker v1 (``docs/protocol/tbs-0.2.md`` section 3.4; provisional, decision D5).

A message written in prose has no ``[[id]]`` references, so the resolver (spec section 4) sees
nothing in it. The linker reads such a message against the workspace's concepts and reports:

- ``linked``: a phrase that is one concept's name, alias or id;
- ``ambiguous``: a phrase that names two or more concepts;
- ``unresolved``: a referential definite description ("the retention rule from the March
  review", "Priya's numbers") that matches no concept.

It never changes the message. The CLI and the extension offer ``linked`` entries for the sender
to accept as ``[[id]]``, and the other two kinds as questions.

v1 was frozen for EXP-0024 before any task of that benchmark existed. It is not tuned on that
benchmark: a change is a new version, and v1 stays as the control. It is deterministic and uses
no model.

Portability. The rules are character and token steps with no regular expressions of their own;
masking reuses the reference parser (``tbs.references``). Lengths count code points. The shared
cases are ``docs/protocol/conformance/linker-0.2.json``. Offsets are diagnostics only.

    from tbs.linker import link, primaries
    entries = link(text, concepts)      # concepts: mappings with scope, id, name, aliases
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .references import masked_spans, scan_text

VERSION = "linker-v1"
LINKED, AMBIGUOUS, UNRESOLVED = "linked", "ambiguous", "unresolved"

DETERMINERS = frozenset("the this that these those our your their my".split())
POSSESSIVE_DETERMINERS = frozenset("our your their my".split())
STOP_WORDS = frozenset("""
a an the this that these those our your their my its and or but nor so to for with from in on at
by of as into onto over under per via about after before between during through within without
than then if when while where which who whom whose what why how is are was were be been being am
do does did has have had will would shall should can could may might must not no it we you they
i he she him her them us me there here also just only very
""".split())
ANCHOR_WORDS = frozenset("""
last previous earlier prior original agreed approved same usual old existing current latest
revised updated final new other standard
""".split())
PRONOUNS = frozenset("we you they i he she".split())
NOT_POSSESSIVE_NAMES = frozenset({"let"})
JOINERS = frozenset("-_./–")
APOSTROPHES = frozenset("'’")
MAX_CONTENT = 4
MIN_CODE_POINTS = 3


# ---------------------------------------------------------------------------- characters
def is_word_char(ch: str) -> bool:
    """Rule 2: ASCII letters and digits, and code points from U+00C0 up, less some symbol blocks."""
    o = ord(ch)
    if o < 0x80:
        return "0" <= ch <= "9" or "A" <= ch <= "Z" or "a" <= ch <= "z"
    if o < 0xC0 or o in (0xD7, 0xF7):
        return False
    return not (0x2000 <= o <= 0x2BFF or 0x3000 <= o <= 0x303F)


def lower_ascii(s: str) -> str:
    """Rule 3: only A to Z change case."""
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)


def tokens_equal(a: str, b: str) -> bool:
    """Rule 3: equal lowercase forms, or a regular ``s``, ``es`` or ``y``-to-``ies`` plural."""
    la, lb = lower_ascii(a), lower_ascii(b)
    if la == lb:
        return True
    short, long_ = (la, lb) if len(la) < len(lb) else (lb, la)
    if len(short) < MIN_CODE_POINTS or len(short) == len(long_):
        return False
    if long_ in (short + "s", short + "es"):
        return True
    return short.endswith("y") and long_ == short[:-1] + "ies"


def is_title_case(s: str) -> bool:
    """Rule 7.3: an ASCII capital followed by an ASCII lowercase letter."""
    return len(s) >= 2 and "A" <= s[0] <= "Z" and "a" <= s[1] <= "z"


# ---------------------------------------------------------------------------- tokens
@dataclass(frozen=True)
class Token:
    text: str
    lower: str
    start: int
    end: int            # end of the token's own characters
    full_end: int       # end including a possessive ending
    possessive: bool = False


def mask_of(text: str) -> list[bool]:
    """Rule 1: characters masked by spec section 3.2, references and ``malformed`` lints."""
    masked = [False] * len(text)
    spans = [(s, e) for s, e, _kind in masked_spans(text)]
    scan = scan_text(text)
    spans += [(r.start, r.end) for r in scan.references] + [(x.start, x.end) for x in scan.lints]
    for s, e in spans:
        for k in range(s, e):
            masked[k] = True
    return masked


def tokenize(text: str, masked: Sequence[bool] | None = None) -> list[Token]:
    """Rule 2: maximal runs of word characters outside masked text, with possessive endings."""
    n = len(text)
    if masked is None:
        masked = [False] * n
    out: list[Token] = []
    i = 0
    while i < n:
        if masked[i] or not is_word_char(text[i]):
            i += 1
            continue
        j = i
        while j < n and not masked[j] and is_word_char(text[j]):
            j += 1
        possessive = (j + 1 < n and text[j] in APOSTROPHES and text[j + 1] in "sS"
                      and not masked[j] and not masked[j + 1]
                      and (j + 2 == n or not is_word_char(text[j + 2])))
        full_end = j + 2 if possessive else j
        word = text[i:j]
        out.append(Token(word, lower_ascii(word), i, j, full_end, possessive))
        i = full_end
    return out


def joined_flags(text: str, toks: Sequence[Token], masked: Sequence[bool]) -> list[bool]:
    """Rule 4: whether token k is joined to token k + 1."""
    flags = []
    for a, b in zip(toks, toks[1:]):
        between = text[a.full_end:b.start]
        if any(masked[a.full_end:b.start]):
            flags.append(False)
        elif len(between) == 1 and between in JOINERS:
            flags.append(True)
        else:
            flags.append(bool(between) and all(c in " \t" for c in between))
    return flags


# ---------------------------------------------------------------------------- labels
Key = tuple[tuple[str, ...], str]   # (scope path, id)


def concept_key(concept: Mapping[str, Any] | Any) -> Key:
    scope = _get(concept, "scope", []) or []
    return tuple(scope), _get(concept, "id", "")


def labels_of(concept: Mapping[str, Any] | Any) -> list[tuple[str, ...]]:
    """Rule 5: name, aliases and id as token sequences, without the dropped labels."""
    raw = [_get(concept, "name", "") or "", *(_get(concept, "aliases", []) or []),
           _get(concept, "id", "") or ""]
    out: list[tuple[str, ...]] = []
    for label in raw:
        words = tuple(t.text for t in tokenize(label))
        if not words:
            continue
        if len(words) == 1 and (len(words[0]) < MIN_CODE_POINTS or lower_ascii(words[0]) in STOP_WORDS):
            continue
        if words not in out:
            out.append(words)
    return out


def _get(concept: Mapping[str, Any] | Any, key: str, default: Any) -> Any:
    if isinstance(concept, Mapping):
        return concept.get(key, default)
    return getattr(concept, key, default)


# ---------------------------------------------------------------------------- linking
@dataclass(frozen=True)
class Entry:
    kind: str
    text: str
    candidates: tuple[Key, ...]
    first: int           # index of the first token
    last: int            # index of the last token
    start: int = 0       # diagnostics only (code points)
    end: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "text": self.text,
                "candidates": [[list(scope), cid] for scope, cid in self.candidates]}


def link(text: str, concepts: Iterable[Mapping[str, Any] | Any]) -> list[Entry]:
    """Every entry of spec section 3.4 for ``text``, in text order."""
    masked = mask_of(text)
    toks = tokenize(text, masked)
    joined = joined_flags(text, toks, masked)
    labels = [(concept_key(c), words) for c in concepts for words in labels_of(c)]
    entries: list[Entry] = []
    covered = [False] * len(toks)

    def span(kind: str, i: int, j: int, cands: tuple[Key, ...]) -> Entry:
        s, e = toks[i].start, toks[j].full_end
        return Entry(kind, text[s:e], cands, i, j, s, e)

    i = 0
    while i < len(toks):                                     # rule 6
        best_n, best = 0, set()
        for key, words in labels:
            n = len(words)
            if n < best_n or i + n > len(toks):
                continue
            if all(tokens_equal(words[k], toks[i + k].text) for k in range(n)) \
                    and all(joined[i + k] for k in range(n - 1)):
                if n > best_n:
                    best_n, best = n, {key}
                else:
                    best.add(key)
        if not best_n:
            i += 1
            continue
        cands = tuple(sorted(best, key=lambda k: (list(k[0]), k[1])))
        entries.append(span(LINKED if len(cands) == 1 else AMBIGUOUS, i, i + best_n - 1, cands))
        for k in range(i, i + best_n):
            covered[k] = True
        i += best_n

    i = 0
    while i < len(toks):                                     # rule 7
        t = toks[i]
        name_start = (t.possessive and "A" <= t.text[0] <= "Z"
                      and t.lower not in STOP_WORDS and t.lower not in NOT_POSSESSIVE_NAMES)
        det_start = t.lower in DETERMINERS and not t.possessive
        if not (name_start or det_start):
            i += 1
            continue
        j, content = i, []
        while len(content) < MAX_CONTENT and j + 1 < len(toks) and joined[j] \
                and toks[j + 1].lower not in STOP_WORDS:
            j += 1
            content.append(j)
        if not content:
            i += 1
            continue
        if _referential(toks, joined, i, j, content, name_start) and not any(covered[i:j + 1]):
            entries.append(span(UNRESOLVED, i, j, ()))
        i = j + 1

    entries.sort(key=lambda e: e.first)
    return entries


def _referential(toks: Sequence[Token], joined: Sequence[bool], i: int, j: int,
                 content: Sequence[int], name_start: bool) -> bool:
    """Rule 7, clauses 1 to 4."""
    if name_start or toks[i].lower in POSSESSIVE_DETERMINERS:
        return True
    if any(toks[k].lower in ANCHOR_WORDS or is_title_case(toks[k].text) for k in content):
        return True
    nxt = j + 1
    if nxt >= len(toks) or not joined[j]:
        return False
    word = toks[nxt].lower
    if word == "from" or word in PRONOUNS:
        return True
    return (word in ("that", "which") and nxt + 1 < len(toks) and joined[nxt]
            and toks[nxt + 1].lower in PRONOUNS)


def primaries(entries: Iterable[Entry]) -> list[Key]:
    """Rule 9: linked concepts in order of first mention, each once."""
    out: list[Key] = []
    for e in entries:
        if e.kind == LINKED and e.candidates[0] not in out:
            out.append(e.candidates[0])
    return out


def questions(entries: Iterable[Entry]) -> list[Entry]:
    """Rule 9: the entries that become open questions (``ambiguous`` and ``unresolved``)."""
    return [e for e in entries if e.kind != LINKED]
