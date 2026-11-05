"""TBS 0.2 mention linker v2: a candidate (control: linker v1, ``tbs/linker.py``, frozen).

Linker v1 links a phrase only when it is a concept's whole name, alias or id. Two failures of
v1 are measured (EXP-0024 Q4, EXP-0034):
- **recall on descriptions.** A message says "the SDV sample we settled on", and the
  concept is named "Full-CRF SDV sample". v1 links nothing there, so the packet carries too little
  (EXP-0034's arm 3S carried 31 of 82 counted values against arm 3's 70).
- **links inside a description's source phrase.** In "the retry limit from the incident review"
  v1 links "incident review", which hands the receiver the definition of the source, not of the
  rule (EXP-0024 Q4: 6 of its 8 wrong links).

v2 reads the message as v1 does (the same masking, tokens, joins and labels, imported from v1)
and adds one step before v1's rules 6 and 7, **descriptions**:

1. A description starts where v1's rule 7 starts one: a determiner ("the", "this", "our", ...)
   or a possessive name ("Dmitri's"). Its **head** is the run of joined content words after it
   (at most ``MAX_HEAD``; no stop words), cut before a name that is followed by a verb in the
   past tense ("the hotel limit | Marta updated"; a word ending in "ed", or one of
   ``PAST_IRREGULAR``). Its **tail** is the joined run after the head, up to a clause boundary
   (a break in the join, or one of ``CLAUSE_STOPS``), at most ``MAX_TAIL`` tokens.
2. A description is **referential** by v1's clauses (``tbs.linker._referential``, on v1's own
   content run), or when its tail starts with one of ``SOURCE_WORDS`` ("from", "in", "after",
   ...): the tail then names a source or an occasion.
3. **The head is matched against every concept's labels** (name, aliases and id, as v1's
   ``labels_of`` gives them). A label's score is the number of the head's words that equal one
   of the label's content words (v1's ``tokens_equal``: case and regular plurals). A concept's
   score is its best label's. The head links the concept with the highest score when that score
   is at least ``MIN_SHARED``, or when the head is one word, the description is referential
   and the word matches. A tie between concepts at the highest score, broken by the share of
   the label's content words matched, is ``ambiguous``.
4. If the head links nothing and the description is referential, it is ``unresolved``.
5. **A description with an entry (linked, ambiguous or unresolved) is covered whole,** head and
   tail: no other entry is made inside it, so a name in its tail (a source, an owner, an
   occasion, the system it is for) is never linked. A description with no entry (its head linked
   nothing and it is not referential) covers nothing, and v1's rule 6 reads it.
6. Descriptions are taken left to right; one that starts inside a covered one is skipped.

v1's rule 6 (whole labels, longest match) then runs on the tokens no description covers. v1's
rule 7 is not run: every rule-7 start is a description start, and a referential description
with no link is already ``unresolved``. Entries are v1's ``Entry`` objects, so
``tbs.linker.primaries`` and ``questions`` read them unchanged.

Known limits, found on the development data (EXP-0045 §3): a description cut short by a word
character v1 does not join ("the F&A rate", where "&" breaks the run); a head the past-verb cut
misses ("the Fenwick Room deposit finance confirmed"; only a name before the verb cuts); a stop
word inside a hyphenated modifier ("the per-team cap", "the read-only switch": the head stops
at "per" or "only", so a source phrase after it is read as a description of its own); a
one-word label inside a head that linked nothing ("the robocall hours legal cleared" links
"robocall" by rule 6); a description with no determiner ("reservable stock net of the
warehouse holdback"); and two concepts that share the head's matched words, where the highest
share of label words picks one.

Deterministic; no model, no regular expressions of its own. It is developed on EXP-0024's and
EXP-0034's tasks only (EXP-0045); it is not tuned on any held-out set.

    from tbs.candidates.linker_v2 import link
    entries = link(text, concepts)      # concepts: mappings with scope, id, name, aliases
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from tbs import linker as v1
from tbs.linker import (AMBIGUOUS, DETERMINERS, LINKED, NOT_POSSESSIVE_NAMES, STOP_WORDS, UNRESOLVED, Entry,
                        Key, Token, concept_key, is_title_case, joined_flags, labels_of, lower_ascii, mask_of,
                        primaries, questions, tokenize, tokens_equal)

VERSION = "linker-v2"
MAX_HEAD = 4
MAX_TAIL = 10
MIN_SHARED = 2
SOURCE_WORDS = frozenset("from in after during since at".split())
CLAUSE_STOPS = frozenset("and or but then also plus please thanks".split())
PAST_IRREGULAR = frozenset("""
sent set made gave put took wrote said told chose kept held ran found got left brought built cut
drew met paid read sold spent
""".split())

__all__ = ["VERSION", "link", "primaries", "questions", "descriptions", "Description"]


def is_name(tok: Token) -> bool:
    """A capitalised word ("Marta") or an acronym of two or more capitals ("HSE")."""
    t = tok.text
    return is_title_case(t) or (len(t) >= 2 and all("A" <= c <= "Z" for c in t))


def is_past(tok: Token) -> bool:
    return (len(tok.lower) > 3 and tok.lower.endswith("ed")) or tok.lower in PAST_IRREGULAR


class Description:
    """One description: ``start`` (its determiner or possessive name), ``head`` (token indexes),
    ``tail`` (token indexes) and whether it is referential."""

    __slots__ = ("start", "head", "tail", "referential")

    def __init__(self, start: int, head: list[int], tail: list[int], referential: bool) -> None:
        self.start, self.head, self.tail, self.referential = start, head, tail, referential

    @property
    def last(self) -> int:
        return (self.tail or self.head)[-1]


def descriptions(toks: Sequence[Token], joined: Sequence[bool]) -> list[Description]:
    """Every description start of the message, in text order (they may overlap; ``link``
    takes them left to right and skips covered starts)."""
    out = []
    for i, t in enumerate(toks):
        name_start = (t.possessive and "A" <= t.text[0] <= "Z"
                      and t.lower not in STOP_WORDS and t.lower not in NOT_POSSESSIVE_NAMES)
        det_start = t.lower in DETERMINERS and not t.possessive
        if not (name_start or det_start):
            continue
        head: list[int] = []
        k = i
        while len(head) < MAX_HEAD and k + 1 < len(toks) and joined[k] and toks[k + 1].lower not in STOP_WORDS:
            nxt = k + 1
            if head and is_name(toks[nxt]) and nxt + 1 < len(toks) and joined[nxt] and is_past(toks[nxt + 1]):
                break                                      # "the hotel limit | Marta updated"
            head.append(nxt)
            k = nxt
            if toks[nxt].possessive:
                break
        if not head:
            continue
        tail: list[int] = []
        k = head[-1]
        while len(tail) < MAX_TAIL and k + 1 < len(toks) and joined[k] and toks[k + 1].lower not in CLAUSE_STOPS:
            tail.append(k + 1)
            k += 1
        # v1's rule 7 decides referential on its own content run (up to v1.MAX_CONTENT words).
        j, content = i, []
        while len(content) < v1.MAX_CONTENT and j + 1 < len(toks) and joined[j] \
                and toks[j + 1].lower not in STOP_WORDS:
            j += 1
            content.append(j)
        referential = bool(content) and v1._referential(toks, joined, i, j, content, name_start)
        if tail and toks[tail[0]].lower in SOURCE_WORDS:
            referential = True
        out.append(Description(i, head, tail, referential))
    return out


def _label_words(words: Sequence[str]) -> list[str]:
    return [w for w in words if lower_ascii(w) not in STOP_WORDS]


def _score(head_words: Sequence[str], label: Sequence[str]) -> tuple[int, float]:
    content = _label_words(label)
    if not content:
        return 0, 0.0
    matched = sum(1 for h in head_words if any(tokens_equal(h, w) for w in content))
    covered = sum(1 for w in content if any(tokens_equal(h, w) for h in head_words))
    return matched, covered / len(content)


def _match_head(head_words: Sequence[str], labels: Sequence[tuple[Key, tuple[str, ...]]],
                referential: bool) -> tuple[Key, ...]:
    best: dict[Key, tuple[int, float]] = {}
    for key, words in labels:
        s = _score(head_words, words)
        if s > best.get(key, (0, 0.0)):
            best[key] = s
    if not best:
        return ()
    top = max(best.values())
    m = top[0]
    if not (m >= MIN_SHARED or (m == 1 and len(head_words) == 1 and referential)):
        return ()
    return tuple(sorted((k for k, s in best.items() if s == top), key=lambda k: (list(k[0]), k[1])))


def link(text: str, concepts: Iterable[Mapping[str, Any] | Any]) -> list[Entry]:
    """Every entry for ``text``, in text order: v2's descriptions, then v1's rule 6 on the rest."""
    masked = mask_of(text)
    toks = tokenize(text, masked)
    joined = joined_flags(text, toks, masked)
    labels = [(concept_key(c), words) for c in concepts for words in labels_of(c)]
    entries: list[Entry] = []
    covered = [False] * len(toks)

    def span(kind: str, i: int, j: int, cands: tuple[Key, ...]) -> Entry:
        s, e = toks[i].start, toks[j].full_end
        return Entry(kind, text[s:e], cands, i, j, s, e)

    for d in descriptions(toks, joined):
        if covered[d.start] or any(covered[k] for k in d.head):
            continue
        cands = _match_head([toks[k].text for k in d.head], labels, d.referential)
        if cands:
            entries.append(span(LINKED if len(cands) == 1 else AMBIGUOUS, d.start, d.head[-1], cands))
        elif d.referential:
            entries.append(span(UNRESOLVED, d.start, d.head[-1], ()))
        else:
            continue
        for k in range(d.start, d.last + 1):
            covered[k] = True

    i = 0
    while i < len(toks):                                     # v1's rule 6 on what is left
        if covered[i]:
            i += 1
            continue
        best_n, best = 0, set()
        for key, words in labels:
            n = len(words)
            if n < best_n or i + n > len(toks) or any(covered[i:i + n]):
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

    entries.sort(key=lambda e: e.first)
    return entries
