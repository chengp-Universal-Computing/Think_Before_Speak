"""Deterministic elicitor det_v2p: ``det_v2`` ported to steps that Python and JavaScript run alike.

Candidate, not the default and not used by the gates. Its control is ``det_v2``
(``tbs/candidates/elicitation_det_v2.py``), whose word lists it reuses unchanged.

Why a port: ``det_v2`` is written as Python regexes with lookbehind, ``\\b``, ``\\w``, ``\\s`` and
``re.I``. Those mean something else in JavaScript on non-ASCII text, and ``tbs/portable_regex.py``
rejects them. The browser extension's offline checker has to give the same answers as Python, and
sessions cannot run JavaScript to compare. So det_v2p uses no regular expressions at all. Every
pattern of ``det_v2`` is rewritten as explicit character and token steps that reproduce the
regex's backtracking order, and every step uses only operations that mean the same in both
languages: indexing by code point, ASCII character tests, ASCII lowercasing and literal
comparison. ``extension/det_v2p.js`` is a line-by-line transcription of this file; the rules it
interprets (word lists, ordered literal alternatives, question texts) are exported from
``RULES`` below by ``tbs/extension_export.py``.

Character tests follow Python: ``\\w`` is ``str.isalnum()`` or "_", ``\\d`` is ``str.isdecimal()``,
and ``isalpha`` and ``isupper`` are themselves. Above U+007F they are looked up in code-point
ranges frozen from Python (``det_v2p_unicode.json``, Unicode 16.0.0 from Python 3.14), which the
JavaScript reads too, so neither side depends on its runtime's Unicode version. Where det_v2p
differs from det_v2 by design:
- Unicode spaces that Python's ``\\s`` and ``str.split()`` accept (``U+00A0`` and the others in
  ``OTHER_SPACE``) are first replaced by a plain space, so sentences and spans show a space there;
- case folding is ASCII: ``re.I`` and ``str.lower()`` also fold a few non-ASCII letters (the
  Kelvin sign, the long s, the dotted capital I), which no rule word contains;
- the character tables are frozen at Unicode 16.0.0, while det_v2 uses the running Python's
  Unicode data, so on another Python they can differ for characters assigned in between.
EXP-0026 checks the port against det_v2 on every committed elicitation text, shared cases and
seeded random texts.
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

from . import elicitation_det_v2 as v2
from ..elicitation import Ambiguity, ElicitationResult, propose_concepts

NAME = "det_v2p"

#: Python's character tests above U+007F, frozen as code-point ranges so that the JavaScript
#: does not depend on the browser's Unicode version. Regenerate with
#: ``python3 -m tbs.candidates.elicitation_det_v2p --write-unicode`` (EXP-0026).
UNICODE_FILE = Path(__file__).with_name("det_v2p_unicode.json")
_UNICODE_TESTS = {"alnum": str.isalnum, "alpha": str.isalpha, "upper": str.isupper,
                  "decimal": str.isdecimal}


def unicode_tables() -> dict:
    """For each test, the code points above U+007F where it holds: hex "lo-hi" or "cp", spaced."""
    out = {"unicode_version": unicodedata.unidata_version}
    for name, test in _UNICODE_TESTS.items():
        parts, start = [], None
        for cp in range(0x80, 0x110001):
            ok = cp <= 0x10FFFF and test(chr(cp))
            if ok and start is None:
                start = cp
            elif not ok and start is not None:
                parts.append(f"{start:x}" if start == cp - 1 else f"{start:x}-{cp - 1:x}")
                start = None
        out[name] = " ".join(parts)
    return out


def _decode(ranges: str) -> list[tuple[int, int]]:
    out = []
    for tok in ranges.split(" "):
        a, _, b = tok.partition("-")
        out.append((int(a, 16), int(b or a, 16)))
    return out


UNICODE = (json.loads(UNICODE_FILE.read_text(encoding="utf-8")) if UNICODE_FILE.exists()
           else unicode_tables())
_RANGES = {k: _decode(UNICODE[k]) for k in _UNICODE_TESTS}

WS = " \t\n\r\x0b\x0c"
#: Every other character for which ``str.isspace()`` is true (Python 3.11): mapped to " " first.
OTHER_SPACE = ("\x1c\x1d\x1e\x1f\x85\xa0         "
               "       　")

# Ordered literal alternatives, expanded from det_v2's regexes in the order the regex tries them
# (an optional suffix is tried before its absence, as a greedy "?" does).
DECISION_DETERMINERS = ["the", "that", "this", "those", "these", "whatever", "what", "which",
                        "whichever", "how"]
DECISION_STOP = ["like", "as", "the", "that", "this", "those", "these", "whatever", "what", "which"]
DECISION_ACTORS = ["we", "you", "they", "he", "she", "I", "legal", "security", "finance",
                   "management", "change management", "leadership", "product", "design",
                   "marketing", "sales", "support", "compliance", "ops", "risk", "procurement",
                   "the team", "the client", "the customer", "the vendor", "the board",
                   "my manager", "my boss", "my lead", "my team", "our manager", "our lead",
                   "our team", "our client", "our customer"]
DECISION_ADVERBS = ["usually", "already", "originally", "just", "all", "both", "last",
                    "previously", "eventually", "finally"]
DECISION_VERBS = ["agreed on", "agreed to", "agreed", "decided on", "decided", "discussed",
                  "suggested", "proposed", "mentioned", "recommended", "landed on", "settled on",
                  "came up with", "picked", "chose", "asked for", "requested", "approved",
                  "signed off on", "signed off", "gave us", "gave me", "sent over", "sent us",
                  "sent me", "sent", "shared", "wrote", "drafted", "put together", "talked about",
                  "flagged", "outlined", "specified", "said", "like", "liked", "prefer", "prefers",
                  "wanted", "told us", "told me", "quoted"]
_SECOND = ["before", "usual", "last time", "we discussed", "discussed", "we talked about", "agreed",
           "planned"]
CONTEXT_PHRASES = ([f"as {x}" for x in _SECOND] + [f"like {x}" for x in _SECOND]
                   + ["last time", "as discussed", "the usual"]
                   + [f"per {a} {b}" for a in ("our", "my", "your", "the")
                      for b in ("call", "conversation", "discussion", "chat", "meeting", "email",
                                "thread", "sync", "standup")]
                   + [f"{a} used {b}" for a in ("we", "you", "i", "they")
                      for b in ("last", "before", "previously")])
LIMIT_DETERMINERS = ["the", "our", "their", "my", "your", "its", "that", "this"]
LIMIT_NOUNS = (["budget", "deadline", "cutoff", "cut-off", "limit", "cap", "threshold", "quota",
                "sla", "slo", "timeline", "timeframe", "time frame", "ceiling", "allowance"]
               + [f"{x} window" for x in ("retention", "maintenance", "release", "change", "freeze",
                                          "deploy", "deployment", "rollout", "migration", "booking",
                                          "delivery", "return", "refund", "grace", "submission",
                                          "time")])
LIMIT_BUDGET = ["within budget", "under budget", "over budget", "on budget"]
PLACEHOLDER_MARKERS = ["TBD", "TBC", "TBA", "TODO", "FIXME", "XXX"]
PLACEHOLDER_UNITS = ["days", "day", "hours", "hour", "minutes", "minute", "mins", "min", "seconds",
                     "second", "secs", "sec", "weeks", "week", "months", "month", "years", "year",
                     "times", "items", "users", "requests", "retries", "attempts", "rows", "records",
                     "percent"]

#: Question texts as [before, after]: the question is before + span + after.
QUESTIONS = {
    "placeholder": ['"', '" is a placeholder. What value should replace it?'],
    "decision": ['"', '" points to a decision or source the receiver has not seen. What exactly is it?'],
    "context": ['"', '" assumes shared history. What exactly does it refer to?'],
    "limit": ['"', '" has no value in the text. What is it exactly?'],
    "acronym": ['What does "', '" stand for here?'],
    "pronoun": ['"', '" refers to something not stated. What does it refer to?'],
    "vague_phrase": ['"', '" is open-ended. What exactly is meant?'],
    "vague_ish": ['"', '" is approximate. What exact value is meant?'],
    "vague_comparative": ['"', '" has no target. How much, measured how?'],
    "vague_more_less": ['"', '" has no target. What would count as enough?'],
    "vague_enough": ['"', '" has no threshold. What counts as enough?'],
    "vague_degree": ['"', '" has no threshold. By how much?'],
    "vague_frequency": ['"', '" has no criterion. How often or to what standard?'],
    "vague_quality": ['"', '" is not checkable. What measurable criterion defines it?'],
    "vague_goal": ['"', '" has no success criterion. What result counts as done?'],
}

_SETS = ("SQL_HTTP", "EMPHASIS", "KNOWN_ACRONYMS", "COMPARATIVES", "MORE_LESS_ADJ", "QUALITY_ADJ",
         "REQUIREMENT_FRAME", "DEGREE_ADVERBS", "FREQUENCY_MANNER", "ENOUGH_EXCLUDE", "ISH_NOT",
         "DOCUMENT_VERBS", "LIMIT_NOT_BEFORE", "HTML_TAGS", "PRONOUNS", "PRONOUN_NEXT",
         "EXPLETIVE_NEXT", "EXPLETIVE_AFTER_IS", "DETERMINERS", "NUMBER_WORDS", "DATE_WORDS",
         "QUANT_LINKS")
_LISTS = ("GOAL_VERBS", "VAGUE_PHRASES")

#: Everything the JavaScript interprets. Sets are exported sorted; ordered lists keep their order.
RULES = {
    "name": NAME,
    "control": v2.NAME,
    "ws": WS,
    "other_space": OTHER_SPACE,
    "sets": {k: sorted(getattr(v2, k)) for k in _SETS},
    "lists": {k: list(getattr(v2, k)) for k in _LISTS},
    "decision": {"determiners": DECISION_DETERMINERS, "stop": DECISION_STOP,
                 "actors": DECISION_ACTORS, "adverbs": DECISION_ADVERBS, "verbs": DECISION_VERBS,
                 "max_fillers": 4},
    "context": CONTEXT_PHRASES,
    "limit": {"determiners": LIMIT_DETERMINERS, "nouns": LIMIT_NOUNS, "budget": LIMIT_BUDGET,
              "max_fillers": 2},
    "placeholder": {"markers": PLACEHOLDER_MARKERS, "units": PLACEHOLDER_UNITS},
    "questions": QUESTIONS,
    "unicode": UNICODE,
}

_S = {k: set(v) for k, v in RULES["sets"].items()}
COMMON_CAPS = _S["SQL_HTTP"] | _S["EMPHASIS"] | _S["KNOWN_ACRONYMS"]
NOT_BEFORE_LIMIT = _S["LIMIT_NOT_BEFORE"] | _S["DOCUMENT_VERBS"]

# ---- character steps (the JavaScript has one function per function here) -------------------


def _at(s: str, i: int) -> str:
    return s[i] if 0 <= i < len(s) else ""


def _in(c: str, chars: str) -> bool:
    return c != "" and c in chars


def _is_upper(c: str) -> bool:
    return "A" <= c <= "Z" and c != ""


def _is_lower(c: str) -> bool:
    return "a" <= c <= "z" and c != ""


def _is_digit(c: str) -> bool:
    return "0" <= c <= "9" and c != ""


def _is_alnum(c: str) -> bool:
    return _is_upper(c) or _is_lower(c) or _is_digit(c)


def _in_ranges(ranges: list, cp: int) -> bool:
    lo, hi = 0, len(ranges) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if cp < ranges[mid][0]:
            hi = mid - 1
        elif cp > ranges[mid][1]:
            lo = mid + 1
        else:
            return True
    return False


def _is_word(c: str) -> bool:
    """Python's ``\\w``: ``str.isalnum()`` or "_"."""
    return _is_alnum(c) or c == "_" or (c > "\x7f" and _in_ranges(_RANGES["alnum"], ord(c)))


def _is_letter(c: str) -> bool:
    """``str.isalpha()`` of one character."""
    return _is_upper(c) or _is_lower(c) or (c > "\x7f" and _in_ranges(_RANGES["alpha"], ord(c)))


def _is_cap(c: str) -> bool:
    """``str.isupper()`` of one character."""
    return _is_upper(c) or (c > "\x7f" and _in_ranges(_RANGES["upper"], ord(c)))


def _is_decimal(c: str) -> bool:
    """Python's ``\\d``."""
    return _is_digit(c) or (c > "\x7f" and _in_ranges(_RANGES["decimal"], ord(c)))


def _is_space(c: str) -> bool:
    return _in(c, WS)


def _boundary(s: str, i: int) -> bool:
    """``\\b`` at position i, with ASCII word characters."""
    return _is_word(_at(s, i - 1)) != _is_word(_at(s, i))


def _lower(s: str) -> str:
    return "".join(chr(ord(c) + 32) if _is_upper(c) else c for c in s)


def _starts(s: str, i: int, lit: str) -> bool:
    return s[i:i + len(lit)] == lit


def _skip_space(s: str, i: int) -> int:
    while i < len(s) and _is_space(s[i]):
        i += 1
    return i


def _strip(s: str, chars: str) -> str:
    a, b = 0, len(s)
    while a < b and _in(s[a], chars):
        a += 1
    while b > a and _in(s[b - 1], chars):
        b -= 1
    return s[a:b]


def _split_ws(s: str) -> list[str]:
    """``str.split()`` with ASCII whitespace."""
    out, i, n = [], 0, len(s)
    while i < n:
        if _is_space(s[i]):
            i += 1
            continue
        j = i
        while j < n and not _is_space(s[j]):
            j += 1
        out.append(s[i:j])
        i = j
    return out


def _find(s: str, lit: str, i: int) -> int:
    return s.find(lit, i)


def normalize(text: str) -> str:
    return "".join(" " if c in OTHER_SPACE else c for c in text)


def split_sentences(text: str) -> list[str]:
    """``tbs.elicitation.split_sentences``: split after [.!?] plus whitespace, or at newlines."""
    t = _strip(normalize(text), WS)
    parts, start, i, n = [], 0, 0, len(t)
    while i < n:
        if _is_space(t[i]) and i > 0 and _in(t[i - 1], ".!?"):
            j = _skip_space(t, i)
        elif t[i] == "\n":
            j = i
            while j < n and t[j] == "\n":
                j += 1
        else:
            i += 1
            continue
        parts.append(t[start:i])
        start = i = j
    parts.append(t[start:])
    out = []
    for p in parts:
        p = _strip(p, " -*\t")
        if p:
            out.append(p)
    return out


def _code_spans(s: str) -> list[tuple[int, int]]:
    spans, i = [], 0
    while True:
        a = _find(s, "`", i)
        if a < 0:
            return spans
        b = _find(s, "`", a + 1)
        if b < 0:
            return spans
        spans.append((a, b + 1))
        i = b + 1


def _mask_code(s: str) -> str:
    chars = list(s)
    for a, b in _code_spans(s):
        for k in range(a, b):
            chars[k] = " "
    return "".join(chars)


def _tokens(s: str) -> list[tuple[str, int, int]]:
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if _is_space(c):
            i += 1
            continue
        j = i + 1
        if _is_alnum(c):
            while j < n and (_is_alnum(s[j]) or _in(s[j], "'-")):
                j += 1
        out.append((s[i:j], i, j))
        i = j
    return out


def _scan(s: str, at) -> list[tuple[int, int]]:
    """``re.finditer``: the leftmost match, then the next one from its end."""
    out, i, n = [], 0, len(s)
    while i < n:
        e = at(s, i)
        if e > i:
            out.append((i, e))
            i = e
        else:
            i += 1
    return out


def _literal_at(s: str, i: int, lits: list[str]) -> int:
    """The first literal that matches at i and ends at a word boundary: its end, or -1."""
    for lit in lits:
        if _starts(s, i, lit) and _boundary(s, i + len(lit)):
            return i + len(lit)
    return -1


def _run(s: str, i: int, ok) -> int:
    while i < len(s) and ok(s[i]):
        i += 1
    return i


# ---- det_v2's patterns as steps --------------------------------------------------------------


def _placeholder_at(s: str, i: int) -> int:
    c, prev = s[i], _at(s, i - 1)
    if c == "{" and _at(s, i + 1) == "{":
        j = _run(s, i + 2, lambda x: not _in(x, "{}"))
        if 1 <= j - (i + 2) <= 40 and _starts(s, j, "}}"):
            return j + 2
    if c == "[" and not _is_word(prev) and prev != "]":
        first = _at(s, i + 1)
        ok = None
        if _is_upper(first):
            ok = lambda x: _is_upper(x) or _is_digit(x) or _in(x, " _/-")
        elif _is_lower(first):
            ok = lambda x: _is_lower(x) or _in(x, " _/")
        if ok is not None:
            j = _run(s, i + 2, ok)
            if 1 <= j - (i + 2) <= 30 and _at(s, j) == "]" and not _in(_at(s, j + 1), "(+*?{"):
                return j + 1
    if c == "<" and not _is_word(prev) and prev != "/" and (_is_upper(_at(s, i + 1)) or _is_lower(_at(s, i + 1))):
        j = _run(s, i + 2, lambda x: _is_word(x) or _in(x, " -"))
        if 1 <= j - (i + 2) <= 30 and _at(s, j) == ">":
            return j + 1
    if _boundary(s, i):
        e = _literal_at(s, i, PLACEHOLDER_MARKERS)
        if e > 0:
            return e
    if c == "?":
        j = _run(s, i, lambda x: x == "?")
        if j - i >= 3:
            return j
    if _boundary(s, i) and _in(c, "NX") and _at(s, i + 1) == " ":
        e = _literal_at(s, i + 2, PLACEHOLDER_UNITS)
        if e > 0:
            return e
    if _boundary(s, i) and _starts(s, i, "X%"):
        return i + 2
    if c == "$" and _at(s, i + 1) == "X":
        j = _run(s, i + 1, lambda x: x == "X")
        if _boundary(s, j):
            return j
    return -1


def _decision_tail(s: str, a: int) -> int:
    """After an actor ending at a: whitespace, an optional adverb, then a verb."""
    if not _is_space(_at(s, a)):
        return -1
    r = _skip_space(s, a)
    for adv in DECISION_ADVERBS:
        if _starts(s, r, adv) and _is_space(_at(s, r + len(adv))):
            e = _literal_at(s, _skip_space(s, r + len(adv)), DECISION_VERBS)
            if e > 0:
                return e
    return _literal_at(s, r, DECISION_VERBS)


def _decision_actor(s: str, q: int) -> int:
    for actor in DECISION_ACTORS:
        if _starts(s, q, actor):
            e = _decision_tail(s, q + len(actor))
            if e > 0:
                return e
    if _is_upper(_at(s, q)):                         # [A-Z][a-z]+(?: [A-Z][a-z]+)?
        j = _run(s, q + 1, _is_lower)
        if j > q + 1:
            if _at(s, j) == " " and _is_upper(_at(s, j + 1)):
                k = _run(s, j + 2, _is_lower)
                if k > j + 2:
                    e = _decision_tail(s, k)
                    if e > 0:
                        return e
            return _decision_tail(s, j)
    return -1


def _decision_at(s: str, i: int) -> int:
    if not _boundary(s, i):
        return -1
    q = -1
    for d in DECISION_DETERMINERS:
        if _starts(s, i, d) and _is_space(_at(s, i + len(d))):
            q = _skip_space(s, i + len(d))
            break
    if q < 0:
        return -1
    most = RULES["decision"]["max_fillers"]
    for k in range(most + 1):                        # up to 4 filler words, fewest first
        e = _decision_actor(s, q)
        if e > 0 or k == most:
            return e
        if any(_starts(s, q, w) and _boundary(s, q + len(w)) for w in DECISION_STOP):
            return -1
        j = _run(s, q, lambda x: _is_word(x) or _in(x, "'-"))
        if j == q or not _is_space(_at(s, j)):
            return -1
        q = _skip_space(s, j)
    return -1


def _context_at(low: str, i: int) -> int:
    if not _boundary(low, i):
        return -1
    return _literal_at(low, i, CONTEXT_PHRASES)


def _limit_at(low: str, i: int) -> int:
    if not _boundary(low, i):
        return -1
    for d in LIMIT_DETERMINERS:
        if _starts(low, i, d) and _is_space(_at(low, i + len(d))):
            q = _skip_space(low, i + len(d))
            most = RULES["limit"]["max_fillers"]
            for k in range(most + 1):                # up to 2 filler words, fewest first
                e = _literal_at(low, q, LIMIT_NOUNS)
                if e > 0:
                    return e
                if k == most:
                    break
                j = _run(low, q, lambda x: _is_word(x) or x == "-")
                if j == q or not _is_space(_at(low, j)):
                    break
                q = _skip_space(low, j)
            break
    return _literal_at(low, i, LIMIT_BUDGET)


def _ish_at(s: str, i: int) -> int:
    if not (_is_word(s[i]) or s[i] == ":") or not _boundary(s, i):
        return -1
    r = _run(s, i, lambda x: _is_word(x) or x == ":")
    for q in range(r, i, -1):                        # [\w:]+ gives back one character at a time
        if _at(s, q) == "-" and _lower(s[q + 1:q + 4]) == "ish" and _boundary(s, q + 4):
            return q + 4
        if _lower(s[q:q + 3]) == "ish" and _boundary(s, q + 3):
            return q + 3
    return -1


def _acronym_matches(s: str) -> list[tuple[str, int, int]]:
    out, i, n = [], 0, len(s)
    while i < n:
        prev = _at(s, i - 1)
        if _is_upper(s[i]) and not (_is_word(prev) or _in(prev, "/.-$@#")):
            j = _run(s, i, _is_upper)
            if 3 <= j - i <= 6:
                if _at(s, j) == "s" and not (_is_word(_at(s, j + 1)) or _at(s, j + 1) == "-"):
                    out.append((s[i:j], i, j + 1))
                    i = j + 1
                    continue
                if not (_is_word(_at(s, j)) or _at(s, j) == "-"):
                    out.append((s[i:j], i, j))
                    i = j
                    continue
        i += 1
    return out


def _defined_inline(text: str, ac: str) -> bool:
    """det_v2's two searches: "(AC)" or "(ACs)", or "AC (three or more characters)"."""
    i = _find(text, "(", 0)
    while i >= 0:
        j = _skip_space(text, i + 1)
        if _starts(text, j, ac):
            k = j + len(ac)
            if _at(text, k) == "s" and _at(text, _skip_space(text, k + 1)) == ")":
                return True
            if _at(text, _skip_space(text, k)) == ")":
                return True
        i = _find(text, "(", i + 1)
    i = _find(text, ac, 0)
    while i >= 0:
        if _boundary(text, i):
            k = i + len(ac)
            for k1 in ([k + 1, k] if _at(text, k) == "s" else [k]):
                k2 = _skip_space(text, k1)
                if _at(text, k2) == "(":
                    close = _find(text, ")", k2 + 1)
                    if close >= 0 and close - (k2 + 1) >= 3:
                        return True
        i = _find(text, ac, i + 1)
    return False


def _phrase_matches(low: str, ph: str) -> list[tuple[int, int]]:
    """``(?<![a-z])phrase(?![a-z])``"""
    return _scan(low, lambda s, i: i + len(ph) if _starts(s, i, ph) and not _is_lower(_at(s, i - 1))
                 and not _is_lower(_at(s, i + len(ph))) else -1)


# ---- det_v2's procedures, unchanged apart from the steps above -------------------------------


def _is_quantity(tok: str, dates: bool = False) -> bool:
    low = _lower(tok)
    return any(_is_decimal(c) for c in tok) or low in _S["NUMBER_WORDS"] or tok in ("%", "$") or \
        (dates and low in _S["DATE_WORDS"])


def _span_index(toks, start: int, end: int) -> list[int]:
    return [i for i, (_, s, e) in enumerate(toks) if s < end and e > start]


def _quantity_near(toks, start: int, end: int, before: int = 3, after: int = 6) -> bool:
    idx = _span_index(toks, start, end)
    if not idx:
        return False
    lo, hi = max(0, idx[0] - before), min(len(toks), idx[-1] + 1 + after)
    return any(_is_quantity(t, dates=True) for t, _, _ in toks[lo:hi])


def _vague_quantified(toks, start: int, end: int) -> bool:
    idx = _span_index(toks, start, end)
    if not idx:
        return False
    if any(_is_quantity(t) for t, _, _ in toks[max(0, idx[0] - 2):idx[0]]):
        return True
    after = toks[idx[-1] + 1: idx[-1] + 5]
    for k, (t, _, _) in enumerate(after):
        if _lower(t) in _S["QUANT_LINKS"] and any(_is_quantity(x) for x, _, _ in after[k + 1:k + 4]):
            return True
    return False


def _question(rule: str, span: str) -> str:
    before, after = QUESTIONS[rule]
    return before + span + after


class _Collector:
    def __init__(self) -> None:
        self.found: list[Ambiguity] = []
        self._spans: list[tuple[int, int, int]] = []
        self._seen: set[tuple[str, str]] = set()

    def add(self, kind: str, sent_idx: int, start: int, end: int, span: str, rule: str) -> None:
        key = (kind, " ".join(_split_ws(_lower(span))))
        if key in self._seen:
            return
        if any(i == sent_idx and start < e and end > s for i, s, e in self._spans):
            return
        self._seen.add(key)
        self._spans.append((sent_idx, start, end))
        self.found.append(Ambiguity(kind, span, sent_idx, _question(rule, span)))

    def has(self, kind: str, sent_idx: int) -> bool:
        return any(a.kind == kind and a.sentence_index == sent_idx for a in self.found)


def _placeholders(c: _Collector, i: int, s: str) -> None:
    code = _code_spans(s)
    for st, en in _scan(s, _placeholder_at):
        tok = s[st:en]
        if tok[0] == "<" and _lower(_strip(tok[1:-1], WS)) in _S["HTML_TAGS"]:
            continue
        if _in(tok[0], "<[") and any(a <= st < b for a, b in code):
            continue
        c.add("placeholder", i, st, en, tok, "placeholder")


def _references(c: _Collector, i: int, s: str) -> None:
    for st, en in _scan(s, _decision_at):
        c.add("dangling_reference", i, st, en, s[st:en], "decision")
    for st, en in _scan(_lower(s), _context_at):
        c.add("dangling_reference", i, st, en, s[st:en], "context")


def _limits(c: _Collector, i: int, s: str, toks) -> None:
    for st, en in _scan(_lower(s), _limit_at):
        span = s[st:en]
        before = _split_ws(s[:st])
        if before and _lower(before[-1]) in NOT_BEFORE_LIMIT:
            continue
        words = _split_ws(span)
        if len(words) >= 2 and _lower(words[-2]) in _S["LIMIT_NOT_BEFORE"]:
            continue
        if _quantity_near(toks, st, en, before=3, after=6):
            continue
        c.add("unquantified", i, st, en, span, "limit")


def _acronyms(c: _Collector, i: int, s: str, full_text: str, defined: set[str]) -> None:
    caps = _acronym_matches(_mask_code(s))
    for k, (ac, st, en) in enumerate(caps):
        if ac in COMMON_CAPS or _lower(ac) in defined:
            continue
        neighbours = [caps[j][0] for j in (k - 1, k + 1) if 0 <= j < len(caps)
                      and abs(caps[j][1] - (st if j < k else en)) <= 2 + len(caps[j][0])]
        if any(n in _S["SQL_HTTP"] or n in _S["EMPHASIS"] for n in neighbours):
            continue
        if _defined_inline(full_text, ac):
            continue
        c.add("undefined_acronym", i, st, en, ac, "acronym")


def _vague(c: _Collector, i: int, s: str) -> None:
    masked = _mask_code(s)
    low = _lower(masked)
    toks = _tokens(masked)
    words = [(_lower(t), st, en) for t, st, en in toks]

    def flag(st: int, en: int, rule: str) -> None:
        c.add("vague", i, st, en, masked[st:en], rule)

    for ph in RULES["lists"]["VAGUE_PHRASES"]:
        for st, en in _phrase_matches(low, ph):
            if ph == "or so" and _quantity_near(toks, st, en, before=3, after=0):
                continue
            flag(st, en, "vague_phrase")
    for st, en in _scan(masked, _ish_at):
        if _lower(masked[st:en]) not in _S["ISH_NOT"]:
            flag(st, en, "vague_ish")
    for k, (w, st, en) in enumerate(words):
        prev = [x[0] for x in words[max(0, k - 3):k]]
        nxt = words[k + 1][0] if k + 1 < len(words) else ""
        if w in _S["COMPARATIVES"]:
            if w == "better" and (nxt in ("yet", "off") or (prev and prev[-1] in ("had", "'d", "you'd"))):
                continue
            if not _vague_quantified(toks, st, en):
                flag(st, en, "vague_comparative")
        elif w in ("more", "less") and nxt in _S["MORE_LESS_ADJ"]:
            nen = words[k + 1][2]
            if not _vague_quantified(toks, st, nen):
                flag(st, nen, "vague_more_less")
        elif w == "enough" and k > 0 and _is_alpha(words[k - 1][0]) \
                and words[k - 1][0] not in _S["ENOUGH_EXCLUDE"] and words[k - 1][0] not in _S["DETERMINERS"]:
            if nxt == "to":
                continue
            if not _vague_quantified(toks, words[k - 1][1], en):
                flag(words[k - 1][1], en, "vague_enough")
        elif w in _S["DEGREE_ADVERBS"]:
            if not _vague_quantified(toks, st, en):
                flag(st, en, "vague_degree")
        elif w in _S["FREQUENCY_MANNER"]:
            if not _vague_quantified(toks, st, en):
                flag(st, en, "vague_frequency")
        elif w in _S["QUALITY_ADJ"] and any(p in _S["REQUIREMENT_FRAME"] for p in prev):
            if nxt == "enough":
                continue
            if not _vague_quantified(toks, st, en):
                flag(st, en, "vague_quality")
    if c.has("vague", i):
        return
    for ph in RULES["lists"]["GOAL_VERBS"]:
        for st, en in _phrase_matches(low, ph):
            if not _vague_quantified(toks, st, en):
                flag(st, en, "vague_goal")


def _is_alpha(w: str) -> bool:
    return w != "" and all(_is_letter(x) for x in w)


CLAUSE_END = ("", ".", "?", "!", ",")


def _opening_pronoun(c: _Collector, s: str, text: str) -> None:
    masked = _mask_code(s)
    toks = _tokens(masked)
    forward = _strip(s, WS).endswith(":") or _find(text, "```", 0) >= 0
    pronouns = _S["PRONOUNS"]
    for k, (t, st, en) in enumerate(toks):
        w = _lower(t)
        if w in _S["DETERMINERS"] or (k > 0 and _is_cap(t[0]) and w not in pronouns) \
                or _find(s[:st], "`", 0) >= 0:
            return
        if w not in pronouns:
            continue
        nxt = _lower(toks[k + 1][0]) if k + 1 < len(toks) else ""
        nxt2 = _lower(toks[k + 2][0]) if k + 2 < len(toks) else ""
        if k > 3 and not (w in ("it", "this", "that") and nxt in CLAUSE_END):
            continue
        if w == "it":
            if nxt in _S["EXPLETIVE_NEXT"] or (nxt in ("is", "'s", "was") and nxt2 in _S["EXPLETIVE_AFTER_IS"]):
                return
        elif w in ("this", "that", "these", "those") and nxt not in _S["PRONOUN_NEXT"]:
            return
        elif w == "that" and k > 0 and nxt not in CLAUSE_END:
            return
        if w in ("this", "these") and forward:
            return
        c.add("dangling_reference", 0, st, en, t, "pronoun")
        return


def detect_ambiguities(sentences: list[str], defined_terms: set[str] | None = None) -> list[Ambiguity]:
    sentences = [normalize(s) for s in sentences]
    defined = {_lower(t) for t in (defined_terms or set())}
    full_text = " ".join(sentences)
    c = _Collector()
    for i, s in enumerate(sentences):
        toks = _tokens(_mask_code(s))
        _placeholders(c, i, s)
        _references(c, i, s)
        _limits(c, i, s, toks)
        _acronyms(c, i, s, full_text, defined)
        _vague(c, i, s)
        if i == 0:
            _opening_pronoun(c, s, full_text)
    return [a for a in c.found if _lower(a.span) not in defined]


def elicit(text: str, defined_terms: set[str] | None = None) -> ElicitationResult:
    sentences = split_sentences(text)
    result = ElicitationResult(sentences=sentences)
    result.ambiguities = detect_ambiguities(sentences, defined_terms)
    result.concepts = propose_concepts(sentences)
    by_source = {c.source: c for c in result.concepts}
    for a in result.ambiguities:
        concept = by_source.get(f"sentence:{a.sentence_index}")
        if concept and a.question not in concept.open_questions:
            concept.open_questions.append(a.question)
    return result


__all__ = ["NAME", "RULES", "elicit", "detect_ambiguities", "split_sentences", "normalize",
           "unicode_tables"]

if __name__ == "__main__":
    if sys.argv[1:] != ["--write-unicode"]:
        sys.exit("usage: python3 -m tbs.candidates.elicitation_det_v2p --write-unicode")
    UNICODE_FILE.write_text(json.dumps(unicode_tables(), indent=1) + "\n", encoding="utf-8")
    print(f"wrote {UNICODE_FILE.name}")
