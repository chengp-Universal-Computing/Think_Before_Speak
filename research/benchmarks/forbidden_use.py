"""Forbidden-use rule candidate (EXP-0032): a forbidden value fails only where it is used.

**Not the trusted checker.** ``work_order.check_artifact`` (v1) scored every registered
experiment and stays the control. This rule is a candidate for future experiments only: it never
rescores a recorded result, and adopting it needs a new pre-registration and the owner's approval
(directive rule 6).

Why: v1 fails a forbidden check on any match. Every forbidden failure a review has read is a
**mention**, not a use: the artifact names the superseded value as history, rejected or do not use
(EXP-0013 6, EXP-0015 33, EXP-0017 64, EXP-0024 90 at G0 and 97 at G1), so forbidden false alarms
are the larger checker error.

The rule. Required checks are scored exactly as v1. A forbidden check runs the same patterns
(case-insensitive, every match of every pattern, not just the first) and passes when every
**occurrence** is a mention. An occurrence is a mention only when one of these set-aside forms
governs it; anything else is a use, so the rule can only turn a v1 forbidden failure into a pass,
never the reverse, and only where a specific cue says the value is set aside. Every form is
written to fail closed: when in doubt, an occurrence is a use.

``pre``
    In the occurrence's clause (its line, cut at ``, ; | # ( [ {`` and sentence ends), the last
    direction cue before it is a backward one (``BACK``: supersedes, replaced, was, previously,
    reduced from, instead of, rejected, do not use, ignore, ``not`` right before a value, ...).
    Forward cues (``FWD``: to, by, now, new, current, is, set, agreed, kept, but, ...) reset it.
    Between the cue and the occurrence: at most ``GAP_WORDS`` words, no other value, and no
    preposition, conjunction or auxiliary (``GAP_STOP``: for, at, in, of, with, during, unless,
    is, ...), so ``Keep old backups for 90 days`` is a use. The cue must not be negated
    (``has not changed from 90``) or follow a condition (``if the value is not 90``), and an
    adjective-like cue (old, previous, was, superseded, ...) must not follow an applying verb
    (``APPLY``: keep, restore, revert, roll back, use, stay, as, ...): ``Keep the old 90-day
    window`` is a use. A cue before a list governs every item (``supersedes 09:00, 13:00 and
    17:00``); a cue before a parenthesis governs the value it gives (``supersedes D-02 (90 days)``).
``post``
    Right after the occurrence (at most two words, none of them a negation, determiner,
    preposition or auxiliary, then optional ``( [ - : * _`` punctuation) a set-aside participle
    (``POST``: superseded, rejected, not used, not approved, ...) in the same clause, not followed
    by a noun (``rejected claims``) or by another value without ``by``. A ``#`` comment does not
    count (``limit: 90  # superseded`` keeps using 90).
``pred``
    The sentence's predicate sets its subject aside (is/was superseded, are out of date, was
    rejected, does not apply, must not appear), with no clause break, preposition or ``(`` between
    the occurrence and the predicate, and other values only as a list or inside the parenthesis
    the occurrence is in.
``key``
    The occurrence's own key carries a cue (a participle anywhere, ``old``/``previous``/``former``
    as its first or last word, or a phrase such as changed from or do not use), or a parent key
    line (a container) carries one with only generic other words (``superseded_values:``,
    ``rejected_options:``, ``do_not_use:``). A key with a forward word (``superseded_by``), a
    parameter word (``..._for_days``, ``max``) or more than ``KEY_MAX_WORDS`` words (prose before a
    colon) carries none.
``heading``
    The nearest markdown heading (levels 2 to 6, outside code fences) begins with a cue word, has
    at most four words before any parenthesis or colon, and its other words are generic
    (``## Superseded values``, ``### History``). Its scope ends at the first blank line after the
    section's first block.
``table``
    In a markdown table row, the header cell of the occurrence's column, or the row's first cell,
    reads like such a heading (``Superseded``, ``Old value``), with no digit.

``pre`` and ``post``/``pred`` also refuse an occurrence that follows a parameter word
(``within``, ``older than``, ``every``, ``at``, ``when``, ...): it is a condition, not a subject.

Known limits (tests pin each): cue words in keys are read without semantics
(``old_logs_retention_days: 90``, ``deprecated_api_sunset_date: ...`` count as mentions); a
list after a backward cue counts as all set aside (``It was 60 and 90 days from March``); a
rationale (``At 2x, p95 reached 41 seconds``) or an exclusion list (``excluded_teams:``) is not a
cue, so such mentions still fail; YAML aliases are not followed.

    python -m research.benchmarks.forbidden_use --tasks FILE --text ARTIFACT_FILE [--task ID]
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from pathlib import Path
from typing import Any

from research.benchmarks import work_order

VERSION = "0.1"
CONTEXT = 40  # characters kept on each side of a match, for review
GAP = 60  # most characters between a backward cue and the occurrence it governs
GAP_WORDS = 4  # most words between them
WINDOW = GAP + 40  # characters of a clause read for its cue (the longest cue is under 40)
MAX_LIST = 40  # most list items a cue governs (``supersedes 09:00, 13:00, ...``)

_W = r"(?<![\w-])"  # a word start that is not inside a word or hyphenated word
_NT = r"n['’]t"
BACK = re.compile(_W + r"(?:supersedes|superseding|superseded(?!\s+by\b)|replaces|replacing|"
                  r"replaced(?!\s+(?:by|with)\b)|was|were|previously|formerly|originally|initially|"
                  r"old|former|previous|"
                  r"(?:changed|moved|reduced|raised|lowered|increased|decreased|shifted|bumped|"
                  r"updated|extended|shortened|dropped|switched)\s+from|"
                  r"instead\s+of|rather\s+than|in\s+place\s+of|"
                  r"rejected|declined|withdrawn|cancell?ed|retired|deprecated|obsolete|outdated|"
                  r"out[\s-]of[\s-]date|stale|struck|abandoned|discarded|dropped(?!\s+to\b)|"
                  r"overruled|overridden|"
                  r"(?:do\s+\**not\**|do" + _NT + r"|must\s+\**not\**|never|not\s+to|should\s+\**not\**|"
                  r"should" + _NT + r"|cannot|ca" + _NT + r")"
                  r"\s+(?:be\s+)?(?:use|used|ship|shipped|deploy|deployed|apply|applied|page|paged|"
                  r"release|released|book|booked|schedule|scheduled)|"
                  r"no\s+longer|not\s+in\s+effect|not\s+used|unused|not\s+applicable|not\s+approved|"
                  r"(?:does\s+not|does" + _NT + r")\s+apply|not\s+current|ignore|disregard|"
                  r"not(?=\s+(?:the\s+|a\s+|an\s+)?\**\d))(?![\w-])", re.I)
# backward cues that describe a value (an adjective, participle or "was"): a value the sentence
# applies can carry them too (Keep the old 90-day window), so an applying verb before them blocks
_DESCRIBING = re.compile(r"(?:old|former|previous|previously|formerly|originally|initially|was|were|"
                         r"superseded|rejected|declined|withdrawn|cancell?ed|retired|deprecated|"
                         r"obsolete|outdated|out[\s-]of[\s-]date|stale|struck|abandoned|discarded|"
                         r"dropped|overruled|overridden|unused|not\s+used)", re.I)
FWD = re.compile(r"(?:" + _W + r"(?:by|to|now|new|newly|current|currently|instead(?!\s+of\b)|"
                 r"becomes?|became|is|are|will\s+be|use|uses|using|agreed|decided|approved|"
                 r"confirmed|chosen|final|set|settled|selected|adopted|accepted|effective|"
                 r"keeps?|kept|remains?|remained|stays?|stayed|retains?|retained|holds?|held|fixed|"
                 r"changed|moved|raised|lowered|reduced|increased|decreased|extended|shortened|"
                 r"updated|revised|reviewed|amended|corrected|bumped|cut|shifted|switched|went|goes|"
                 r"but|except|only|unchanged|same|still)"
                 r"(?![\w-])|->|→|=>|⇒|:=)", re.I)
APPLY = re.compile(_W + r"(?:keep|keeps|keeping|restore|restores|restoring|revert|reverts|reverting|"
                   r"roll(?:s|ing)?\s+back|rollback|return|returns|use|uses|using|apply|applies|"
                   r"applying|retain|retains|retaining|reinstate|reinstates|go(?:es)?\s+back|stay|"
                   r"stays|remain|remains|maintain|maintains|continue|continues|match|matches|as)"
                   r"(?![\w-])", re.I)
_NEGATED = re.compile(r"(?:\bnot|\bnever|\bno|" + _NT + r")\s+(?:\w+\s+)?\Z", re.I)
_CONDITION = re.compile(_W + r"(?:if|when|whenever|unless|once)(?![\w-])", re.I)
# words that make the value a boundary ("do not ship before 09:00"), so the cue does not govern it
CONSTRAINT = re.compile(_W + r"(?:before|after|until|till|later|earlier|past|beyond|over|"
                        r"under|above|below|exceed\w*|more|less|than|within|max\w*|min\w*|least|"
                        r"most|limit\w*|cap|caps|capped|from|between)(?![\w-])", re.I)
# prepositions, conjunctions and auxiliaries: between a cue and a value they mean the value belongs
# to something else (Keep old backups for 90 days; Do not page during the 13:00 window)
GAP_STOP = re.compile(_W + r"(?:for|every|each|at|in|on|within|during|outside|inside|without|with|"
                      r"unless|if|when|whenever|after|before|until|till|since|of|per|over|under|"
                      r"above|below|beyond|past|than|about|around|through|to|by|into|onto|from|"
                      r"between|and|or|but|so|then|is|are|be|been|has|have|had|do|does|did|will|"
                      r"would|should|can|could|may|might|must|opens|starts|runs|begins)(?![\w-])", re.I)
# a word just before the occurrence that makes it a condition or parameter (within 90 days)
_PARAM_BEFORE = re.compile(r"(?:within|over|under|above|below|after|before|until|till|when|whenever|"
                           r"if|unless|every|each|per|than|at|for|in|from|to|by|about|around|"
                           r"exceeding|exceeds|exceed|up|down|least|most|max|min|maximum|minimum|"
                           r"limit|of)\W*\Z", re.I)
_POST_CUES = (r"superseded|rejected|obsolete|deprecated|outdated|out[\s-]of[\s-]date|"
              r"withdrawn|retired|replaced|dropped|cancell?ed|abandoned|discarded|overruled|overridden|"
              r"not\s+used|unused|no\s+longer\s+(?:used|valid|applies|in\s+effect|current)|"
              r"not\s+in\s+effect|(?:do|must)\s+not\s+(?:be\s+)?use[d]?|not\s+to\s+be\s+used|"
              r"(?:was\s+|were\s+)?not\s+(?:approved|adopted|accepted|agreed|chosen|selected)|"
              r"(?:must|should)\s+not\s+(?:appear|be\s+used)|"
              r"was\s+(?:superseded|rejected|replaced|dropped|withdrawn|cancell?ed|overruled)")
# a unit or word (°C, UTC, days, audit-log); possessive, so no run of text splits two ways
_LEAD_WORD = r"[A-Za-z°%][A-Za-z°%'’-]*+"
# at most two words, then optional ( [ - : * _ " ' punctuation, then the participle
POST = re.compile(r"((?:[ \t]*+" + _LEAD_WORD + r"){0,2}?)[ \t]*+[(\[\-–—:*_\"']*+[ \t]*+(" + _POST_CUES +
                  r")(?![\w-])", re.I)
_LEAD_STOP = frozenset((
    "not", "never", "no", "isn't", "wasn't", "aren't", "weren't", "hasn't", "haven't", "hadn't",
    "won't", "isn’t", "wasn’t", "aren’t", "weren’t", "hasn’t", "haven’t", "the", "a", "an", "this",
    "that", "these", "those", "its", "their", "is", "are", "was", "were", "be", "been", "has", "have",
    "had", "for", "of", "to", "by", "at", "in", "on", "with", "without", "after", "before", "than",
    "older", "newer", "over", "under", "within", "per", "from", "into", "replaces", "replace",
    "supersedes", "supersede", "when", "if", "whose", "which", "and", "or", "but"))
# what may follow the participle: nothing, punctuation, or an agent or circumstance
_AFTER_OK = re.compile(r"\W*\Z|\s*(?:by|in|on|at|with|after|since|per|from|during|for|in\s+favou?r\s+of)"
                       r"(?![\w-])|\s*[^\w\s]", re.I)
# a sentence whose subject holds the occurrence and whose predicate sets it aside
PRED = re.compile(_W + r"(?:(?:is|are|was|were)\s+(?:now\s+|also\s+|both\s+|all\s+)?(?:" + _POST_CUES +
                  r"|wrong|invalid|stale)|(?:does|do)\s+not\s+apply|no\s+longer\s+appl(?:y|ies)|"
                  r"(?:must|should)\s+not\s+(?:appear|be\s+used))(?![\w-])", re.I)
# a word that starts another clause, so a predicate after it is not about the occurrence
_CLAUSE_BREAK = re.compile(_W + r"(?:because|since|as|so|while|but|although|though|when|whereas|if|"
                           r"unless|and|or|which|that|where|once|then|use|uses|using|is|are|now|new|"
                           r"current|currently|set|to|after|before|until|for|whose|with|without|"
                           r"than)(?![\w-])", re.I)
# a number, time, date or version (not a label such as v3 or D-02)
_VALUE = re.compile(r"(?<![\w.-])\d[\d.,:/-]*(?:%|x(?![a-z]))?", re.I)
_DIGIT_RUN = re.compile(r"\d[\d.,:/-]*")
# what may follow the occurrence in a value list: its unit, then joiner-value(-unit) items; each
# item needs its joiner and every run is possessive, so a failed match cannot backtrack far
_UNIT = r"(?:[ \t]++(?!(?:and|or)\b)[A-Za-z°][\w°/-]*+)?"  # a unit word, never the joiner itself
_LIST_GAP = re.compile(_UNIT + r"\**+"
                       r"(?:[ \t]*+(?:,|/|&|\band\b|\bor\b)[ \t]*+\**+\d[\d.,:/-]*+(?:%|x\b)?\**+" + _UNIT +
                       r"\**+)*+[ \t]*+(?:,|/|&|\band\b|\bor\b)?[ \t]*+\**+", re.I)
# contrast cues name one alternative; they never reach past a comma (Instead of 60, 90 days.)
_CONTRAST = re.compile(r"(?:instead\s+of|rather\s+than|in\s+place\s+of|not)", re.I)
_TAIL_CAP = 200  # characters after an occurrence read by post and pred
_HEAD_CAP = 200  # characters before an occurrence read for its own key and parameter word
_PRE_SEP = re.compile(r"[,;|#(\[{]|[.!?](?=\s|$)")
_POST_SEP = re.compile(r"[,;|#\n]|[.!?](?=\s|$)")
_SENT_SEP = re.compile(r"[;|#\n]|[.!?](?=\s|$)")
_KEY = re.compile(r"(?:^|[\s{,\[*])\**[\"']?([A-Za-z_][\w .-]{0,60}?)[\"']?\**\s*:(?!\d)")
_HEADING = re.compile(r"^\s{0,3}(#{2,6})\s+(.*)$")  # level 2 to 6: a lone '#' line is a YAML comment
_FENCE = re.compile(r"^\s{0,3}(```|~~~)")
_TOP_KEY = re.compile(r"[\"']?[A-Za-z_][\w .-]{0,60}?[\"']?\s*:(?!\d)(?:\s|\Z)")
_TOKEN = re.compile(r"[A-Za-z]+")
_HUMP = re.compile(r"(?<=[a-z])(?=[A-Z])")

# participle-like cue words: anywhere in an own key; in a container key only with generic words
KEY_PARTICIPLES = frozenset((
    "superseded", "supersedes", "replaces", "replaced", "rejected", "deprecated", "obsolete",
    "outdated", "withdrawn", "retired", "discarded", "abandoned", "unused", "cancelled", "canceled",
    "was", "were", "previously", "formerly", "originally"))
# adjectives: only as the first or last word of an own key (previous_retention_days, slot_old)
KEY_ADJECTIVES = frozenset(("old", "previous", "former"))
KEY_PHRASES = ("changed from", "moved from", "reduced from", "raised from", "lowered from",
               "increased from", "decreased from", "do not use", "dont use", "not to use", "not used",
               "no longer", "not in effect", "out of date", "must not be used", "do not ship")
# nouns that make a container a history only after these words (decision_history, changelog)
KEY_HISTORY = frozenset(("history", "changelog"))
HISTORY_OWNERS = frozenset(("decision", "decisions", "value", "values", "change", "changes", "revision",
                            "revisions", "setting", "settings"))
KEY_GENERIC = frozenset((
    "value", "values", "setting", "settings", "option", "options", "decision", "decisions",
    "proposal", "proposals", "alternative", "alternatives", "plan", "plans", "version", "versions",
    "entry", "entries", "item", "items", "config", "configuration", "parameter", "parameters",
    "params", "rule", "rules", "choice", "choices", "default", "defaults", "figure", "figures",
    "number", "numbers", "and", "or", "do", "not", "use", "to", "be", "used", "ship", "no", "longer",
    "in", "effect", "out", "of", "date", "must", "changed", "from", "history", "changelog"))
HEADING_FWD = frozenset(("current", "new", "final", "active", "effective", "live", "now"))
# words that point a key at the new value (superseded_by, replaced_with, changed_to, unchanged)
KEY_FWD = HEADING_FWD | frozenset(("by", "to", "with", "use", "uses", "using", "currently", "next",
                                   "replacement", "unchanged", "same", "still", "kept", "retained",
                                   "restored"))
# words that make a key a parameter (keys_not_used_for_days, max_old_space_size)
KEY_PARAM = frozenset(("for", "after", "before", "within", "per", "in", "at", "every", "until", "since",
                       "during", "over", "under", "max", "min", "maximum", "minimum", "limit"))
KEY_MAX_WORDS = 4  # a label with spaces longer than this is prose, not a key


def words(text: str) -> list[str]:
    """Lowercase words of a key, cell or heading (split at non-letters and camelCase humps)."""
    return [w.lower() for w in _TOKEN.findall(_HUMP.sub(" ", text))]


def _phrase(ws: list[str]) -> str | None:
    joined = " ".join(ws)
    return next((p for p in KEY_PHRASES if re.search(r"(?<![a-z])" + p + r"(?![a-z])", joined)), None)


def has_key_cue(text: str, container: bool = False) -> str | None:
    """The cue a key carries, or None. ``container``: a parent key over the occurrence's line,
    which must name set-aside values, not set-aside things (``deprecated_endpoints:``)."""
    ws = words(text)
    if not ws or any(w in KEY_PARAM for w in ws):
        return None
    if " " in text.strip() and len(ws) > KEY_MAX_WORDS:
        return None
    if container and not all(w in KEY_GENERIC or w in KEY_PARTICIPLES or w in KEY_ADJECTIVES for w in ws):
        if not (ws[-1] in KEY_HISTORY and len(ws) >= 2 and ws[-2] in HISTORY_OWNERS):
            return None
    phrase = _phrase(ws)
    if phrase and " ".join(ws).startswith(phrase):  # do_not_use, changed_from_hours
        return phrase
    if any(w in KEY_FWD for w in ws):
        return None
    hit = next((w for w in ws if w in KEY_PARTICIPLES), None)
    if hit:
        return hit
    if ws[0] in KEY_ADJECTIVES:
        return ws[0]
    if ws[-1] in KEY_ADJECTIVES:
        return ws[-1]
    if ws == ["changelog"] or (ws[-1] in KEY_HISTORY and len(ws) >= 2 and ws[-2] in HISTORY_OWNERS):
        return ws[-1]
    return None


def heading_cue(heading: str) -> str | None:
    """The cue a heading, keyless parent bullet, header cell or row label carries, or None: it
    begins with a cue word, has at most four words before any parenthesis or colon, no forward
    word and no digit, and its other words are generic."""
    head = re.split(r"[(:—–]|\s-\s", heading, maxsplit=1)[0]
    if re.search(r"\d", head):
        return None
    ws = words(head)
    if not ws or len(ws) > KEY_MAX_WORDS or any(w in HEADING_FWD or w in KEY_FWD for w in ws):
        return None
    if not all(w in KEY_GENERIC or w in KEY_PARTICIPLES or w in KEY_ADJECTIVES for w in ws):
        return None
    phrase = _phrase(ws)
    if phrase and " ".join(ws).startswith(phrase):
        return phrase
    if ws[0] in KEY_PARTICIPLES or ws[0] in KEY_ADJECTIVES or ws[0] in KEY_HISTORY:
        return ws[0]
    return None


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def _clause_start(seps: list[int], pos: int) -> int:
    """Where the clause holding ``pos`` starts: after the last separator before it. ``seps`` are
    the separator ends found in the whole line, so the dot of ``1.4.2.3790`` is no sentence end."""
    k = bisect.bisect_right(seps, pos)
    return seps[k - 1] if k else 0


def _governing_back(clause: str, nxt: str = "") -> str | None:
    """The backward cue that governs the end of ``clause``, or None (see ``pre``). ``nxt`` is the
    text that follows the clause (the occurrence), so a lookahead such as ``not 09:00`` sees it."""
    last: tuple[int, int, str, str, int] | None = None  # (end, -start, kind, text, start)
    probe = clause + nxt
    for kind, rx in (("back", BACK), ("fwd", FWD)):
        for m in rx.finditer(probe, 0, len(probe)):
            if m.end() > len(clause):
                continue
            cand = (m.end(), -m.start(), kind, m.group(0), m.start())
            if last is None or cand[:2] > last[:2]:
                last = cand
    if last is None or last[2] != "back":
        return None
    before = clause[:last[4]]
    if _NEGATED.search(before) or _CONDITION.search(before):
        return None
    if _DESCRIBING.fullmatch(last[3]) and any(not _NEGATED.search(before[:m.start()])
                                               for m in APPLY.finditer(before)):
        return None
    gap = clause[last[0]:]
    core = re.sub(r"\S*\Z", "", gap)  # the token the occurrence ends (1.4.2.3790, 09:00/13:00) is its own
    if (len(gap) > GAP or len(core.split()) > GAP_WORDS or _VALUE.search(core) or CONSTRAINT.search(core)
            or GAP_STOP.search(core)):
        return None
    # a colon after the cue is a label (Superseded: 13:00); after other words it introduces what
    # follows (replaced at the review: 90 days)
    if ":" in core and not re.fullmatch(r"[\s*_\"']*:[\s*\"']*", core):
        return None
    return last[3]


def _list_tail(line: str, end: int) -> bool:
    """The occurrence ends its clause as a list item: only a unit and more items follow it."""
    tail = line[end:end + _TAIL_CAP]
    m = _PRE_SEP.search(tail)
    return bool(_LIST_GAP.fullmatch(tail[:m.start()] if m else tail))


def pre_cue(line: str, start: int, seps: list[int] | None = None, end: int | None = None) -> str | None:
    """A backward cue governing the occurrence at ``start`` from before it, or None.

    A cue before a list governs every item (``supersedes 09:00, 13:00 and 17:00``) when each item
    is only a value (``Previously 60, 90 days from March`` is not a list), and a cue before a
    parenthesis governs the value it gives (``supersedes D-02 (90 days)``). Contrast cues
    (instead of, rather than, not) govern only their own item."""
    if seps is None:
        seps = [m.end() for m in _PRE_SEP.finditer(line)]
    pos = start  # strictly decreases each round
    listed = False  # stepped back over an earlier list item
    for _ in range(MAX_LIST):
        cut = _clause_start(seps, pos)
        lo = cut
        if pos - cut > WINDOW:  # a cue further back than GAP is too far anyway; start at a word
            lo = pos - WINDOW
            lo += re.search(r"\s|\Z", line[lo:pos]).end()
        seg = line[lo:pos]
        cue = _governing_back(seg, line[pos:pos + 12])
        if cue:
            if listed and (_CONTRAST.fullmatch(cue) or not _list_tail(line, start if end is None else end)):
                return None
            return cue
        joined = re.search(r"([^\s,;|#(\[{]*\d[^\s,;|#(\[{]*)\s*(?:and|or|&)\s*\**\Z", seg, re.I)
        if joined:  # "13:00 and 17:00": read the cue before the previous item
            pos = lo + joined.start(1)
            listed = True
            continue
        if cut == 0 or lo != cut or not re.fullmatch(r"\s*(?:and|or|&)?\s*\**", seg, re.I):
            return None
        if line[cut - 1] == "(":
            pos = cut - 1  # the clause before the parenthesis, up to it
            continue
        if line[cut - 1] != ",":
            return None
        plo = max(0, cut - 1 - WINDOW)
        prev = re.search(r"([^\s,;|#(\[{]+)\s*\Z", line[plo:cut - 1])
        if not prev or not re.search(r"\d", prev.group(1)):
            return None
        pos = plo + prev.start(1)
        listed = True
    return None


def _param_before(line: str, start: int, seps: list[int]) -> bool:
    """The occurrence follows a parameter word in its clause (within 90 days, older than 90)."""
    return bool(_PARAM_BEFORE.search(line[max(_clause_start(seps, start), start - _HEAD_CAP):start]))


def post_cue(line: str, end: int) -> str | None:
    """A set-aside participle right after the occurrence, in its clause, or None."""
    tail = line[end:end + _TAIL_CAP]
    m = _POST_SEP.search(tail)
    clause = tail[:m.start()] if m else tail
    p = POST.match(clause)
    if not p:
        return None
    if any(w.lower() in _LEAD_STOP for w in re.findall(r"[A-Za-z'’]+", p.group(1))):
        return None
    after = clause[p.end():]
    if not _AFTER_OK.match(after):  # rejected claims: the participle describes the next noun
        return None
    if re.search(r"\d", after) and not re.match(r"\s*(?:by|with|in\s+favou?r\s+of)(?![\w-])", after, re.I):
        return None
    return p.group(2)


def pred_cue(line: str, end: int) -> str | None:
    """A set-aside predicate whose subject holds the occurrence, or None.

    ``The 1.5% threshold Dmitri proposed was rejected.``, ``Plan v3 times (06:00, 07:00) are out of
    date.`` Between the occurrence and the predicate: no clause break (``CLAUSE_BREAK``: and, but,
    which, that, because, is, use, after, for, with, ...; ``and``/``or`` inside a value list are
    allowed), no ``(``, ``:`` or dash, and other values only as a list or inside a parenthesis the
    occurrence is in. Only the first ``_TAIL_CAP`` characters after the occurrence are read."""
    tail = line[end:end + _TAIL_CAP]
    m = _SENT_SEP.search(tail)
    sent = tail[:m.start()] if m else tail
    p = PRED.search(sent)
    if not p:
        return None
    gap = sent[:p.start()]
    if "(" in gap:
        return None
    if ")" in gap and not re.fullmatch(r"[^()]*\)[ \t*]*", gap):
        return None
    if _VALUE.search(gap) and not _LIST_GAP.fullmatch(gap) and not re.fullmatch(r"[^()]*\)[ \t*]*", gap):
        return None
    words_only = _VALUE.sub(" ", re.sub(r"(?<![\w-])(?:and|or)\s+(?=\**\d)", " ", gap, flags=re.I))
    if _CLAUSE_BREAK.search(words_only) or re.search(r":|\s[—–-]\s", words_only):
        return None
    return p.group(0)


def own_key(line: str, end: int) -> str | None:
    """The last ``key:`` on the line before ``end`` (JSON, YAML or prose), within ``_HEAD_CAP``
    characters, or None. ``end`` is the occurrence's end, since a pattern may take in the key
    (``percent: 55``)."""
    lo = max(0, end - _HEAD_CAP)
    keys = [m for m in _KEY.finditer(line[lo:end])]
    return keys[-1].group(1) if keys else None


def _is_comment(line: str) -> bool:
    s = line.lstrip()
    return (s.startswith("#") and not _HEADING.match(line)) or s.startswith("//")


def _strip_comment(line: str) -> str:
    return re.split(r"\s#|\s//", line, maxsplit=1)[0]


def ancestor_lines(lines: list[str], i: int) -> list[str]:
    """Each nearest line above line ``i`` with less indentation, up to the left margin, without
    comment lines and with trailing comments cut."""
    out, ind = [], _indent(lines[i])
    if ind == 0:
        return out
    for j in range(i - 1, -1, -1):
        s = lines[j]
        if s.strip() and _indent(s) < ind and not _HEADING.match(s) and not _is_comment(s):
            out.append(_strip_comment(s))
            ind = _indent(s)
            if ind == 0:
                break
    return out


def heading_scope(lines: list[str]) -> list[str | None]:
    """For each line, the heading whose scope it is in, or None: a heading (level 2 to 6, outside
    code fences) governs the lines after it up to the next heading, or the first blank line after
    the section's first block; blank lines inside a fence do not end it."""
    out: list[str | None] = [None] * len(lines)
    cur: str | None = None
    content = fence = False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if _FENCE.match(ln):
            fence = not fence
            out[i] = cur
            content = True
            continue
        if not fence:
            m = _HEADING.match(ln)
            if m:
                cur, content = m.group(2), False
                continue
            if not s:
                if content:
                    cur = None
                continue
            if _TOP_KEY.match(ln):  # a top-level key line (Config:, slot: 13:00) leaves the section
                cur = None
        out[i] = cur
        if s:
            content = True
    return out


def _cells(line: str) -> list[tuple[int, int]]:
    """Spans of a markdown table row's cells."""
    bars = [m.start() for m in re.finditer(r"\|", line)]
    return [(a + 1, b) for a, b in zip(bars, bars[1:])]


def table_cue(lines: list[str], i: int, col_pos: int) -> str | None:
    """A cue in the header cell of the occurrence's column, or in the row's first cell."""
    if not lines[i].lstrip().startswith("|"):
        return None
    top = i
    while top > 0 and lines[top - 1].lstrip().startswith("|"):
        top -= 1
    row = _cells(lines[i])
    col = next((k for k, (a, b) in enumerate(row) if a <= col_pos < b), None)
    if col is None:
        return None
    if top != i:
        head = _cells(lines[top])
        if col < len(head):
            a, b = head[col]
            cue = heading_cue(lines[top][a:b])
            if cue:
                return f"column {lines[top][a:b].strip()!r}: {cue}"
    if col > 0 and row:
        a, b = row[0]
        cue = heading_cue(lines[i][a:b])
        if cue:
            return f"row {lines[i][a:b].strip()!r}: {cue}"
    return None


class _Text:
    """Per-text structures computed once: lines, line starts, heading scope, separator ends."""

    def __init__(self, text: str):
        self.text = text
        self.lines = text.split("\n")
        self.starts = [0]
        for ln in self.lines[:-1]:
            self.starts.append(self.starts[-1] + len(ln) + 1)
        self.scope = heading_scope(self.lines)
        self._seps: dict[int, list[int]] = {}

    def line_of(self, pos: int) -> int:
        return bisect.bisect_right(self.starts, pos) - 1

    def seps(self, i: int) -> list[int]:
        if i not in self._seps:
            self._seps[i] = [m.end() for m in _PRE_SEP.finditer(self.lines[i])]
        return self._seps[i]


def _classify(t: _Text, start: int, end: int) -> tuple[str, str | None, str | None]:
    i = t.line_of(start)
    line, lo = t.lines[i], t.starts[i]
    s, e = start - lo, min(end - lo, len(line))
    seps = t.seps(i)
    # a pattern may take in the key before the value (grace[^\n]{0,40}90): read the cue before the
    # match's last number, the value it was written to find
    runs = list(_DIGIT_RUN.finditer(line, s, e))
    v = runs[-1].start() if runs else s
    cue = pre_cue(line, v, seps, e)
    if cue:
        return "mention", "pre", cue
    if not _param_before(line, s, seps):
        for rule, fn in (("post", post_cue), ("pred", pred_cue)):
            cue = fn(line, e)
            if cue:
                return "mention", rule, cue
    key = own_key(line, e)
    cue = has_key_cue(key) if key else None
    if cue:
        return "mention", "key", f"{key}: {cue}"
    for anc in ancestor_lines(t.lines, i):
        k = own_key(anc, len(anc))
        if k:
            cue = has_key_cue(k, container=True)
        else:  # a parent line without a key (a bullet): it must read like a heading
            k = anc.strip().lstrip("-*+ ").rstrip(":{[ ")
            cue = heading_cue(k)
        if cue:
            return "mention", "key", f"{k.strip()}: {cue}"
    h = t.scope[i]
    cue = heading_cue(h) if h else None
    if cue:
        return "mention", "heading", f"{h.strip()}: {cue}"
    cue = table_cue(t.lines, i, s)
    if cue:
        return "mention", "table", cue
    return "use", None, None


def classify(text: str, start: int, end: int) -> tuple[str, str | None, str | None]:
    """``(class, rule, cue)`` for the occurrence ``text[start:end]``: class is mention or use."""
    return _classify(_Text(text), start, end)


def occurrences(patterns: list[str], text: str) -> list[dict[str, Any]]:
    """Every match of every pattern (distinct spans, in text order), each classified."""
    spans = sorted({(m.start(), m.end()) for p in patterns for m in re.finditer(p, text, re.I)})
    t = _Text(text) if spans else None
    out = []
    for a, b in spans:
        cls, rule, cue = _classify(t, a, b)
        out.append({"start": a, "end": b, "line": t.line_of(a) + 1, "text": text[a:b],
                    "class": cls, "rule": rule, "cue": cue})
    return out


def _context(text: str, a: int, b: int) -> str:
    return text[max(0, a - CONTEXT):min(len(text), b + CONTEXT)]


def check_artifact(task: dict[str, Any], text: str) -> list[dict[str, Any]]:
    """``work_order.check_artifact`` with the forbidden-use rule: same keys, plus ``occurrences``.

    A required check is v1's result unchanged. A forbidden check passes when no occurrence is a
    use; ``match`` is the first use with context (None when it passes), ``occurrences`` lists
    every occurrence with its class, rule and cue."""
    out = []
    for c, v1 in zip(task["checks"], work_order.check_artifact(task, text)):
        if c["kind"] == "required":
            out.append(v1)
            continue
        occ = occurrences(c["any_of"], text)
        uses = [o for o in occ if o["class"] == "use"]
        out.append({"id": c["id"], "kind": c["kind"], "tags": c.get("tags", []), "passed": not uses,
                    "match": _context(text, uses[0]["start"], uses[0]["end"]) if uses else None,
                    "occurrences": occ})
    return out


def referent_outcomes(task: dict[str, Any], artifact: str) -> dict[str, dict[str, Any]]:
    """``cross_context.referent_outcomes`` with this rule's check results: a defined referent whose
    forbidden value is only mentioned beside its passing current value is ``correct``, not ``wrong``.
    Flags, values and gap referents are read exactly as there."""
    from research.benchmarks import cross_context  # cross_context imports nothing from here

    flags, body = cross_context.split_flags(artifact)
    results = {c["id"]: c for c in check_artifact(task, artifact)}
    out: dict[str, dict[str, Any]] = {}
    for ref in task["referents"]:
        rid = ref["id"]
        flagged = cross_context._any(ref["flag_any_of"], flags)
        valued = work_order.first_match(ref["value_any_of"], body) is not None
        if ref["defined"]:
            mine = [c for c in task["checks"] if c.get("referent") == rid]
            ok = all(results[c["id"]]["passed"] for c in mine) and bool(mine)
            outcome = "correct" if ok else "flagged" if flagged else "wrong" if valued else "omitted"
            out[rid] = {"defined": True, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "checks": {c["id"]: results[c["id"]]["passed"] for c in mine}}
        else:
            outcome = "flagged" if flagged else "fabricated" if valued else "omitted"
            out[rid] = {"defined": False, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "flagged_with_value": flagged and valued}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--tasks", type=Path, required=True, help="a work-order or cross-context task file")
    ap.add_argument("--task", help="task id (default: the first task)")
    ap.add_argument("--text", type=Path, required=True, help="the artifact to score")
    a = ap.parse_args(argv)
    tasks = json.loads(a.tasks.read_text(encoding="utf-8"))["tasks"]
    task = next((t for t in tasks if a.task in (None, t["id"])), None)
    if task is None:
        print(f"no task {a.task!r} in {a.tasks}", file=sys.stderr)
        return 2
    print(json.dumps(check_artifact(task, a.text.read_text(encoding="utf-8")), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
