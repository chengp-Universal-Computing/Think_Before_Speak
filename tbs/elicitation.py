"""Concept Elicitation.

Before speaking, find what the speaker has not yet pinned down. This module is
deliberately deterministic (no model calls) so it can serve as a trusted
baseline and run inside evaluation gates. It:

* splits a natural-language request into sentences,
* proposes candidate concepts (goals, constraints, named terms),
* flags ambiguities (vague qualifiers, unquantified amounts, dangling
  references, unresolved placeholders, undefined acronyms),
* turns each ambiguity into a clarification question.

A model-backed elicitor can later be compared against this baseline; it must
beat it on the benchmark in research/benchmarks before replacing it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .concept import Concept, slugify

# Words that sound like requirements but carry no checkable meaning.
VAGUE_TERMS = {
    "fast", "faster", "quick", "quickly", "soon", "asap", "slow",
    "better", "best", "good", "nice", "clean", "simple", "easy", "intuitive",
    "robust", "scalable", "efficient", "performant", "secure", "reliable",
    "appropriate", "reasonable", "properly", "optimal", "optimized",
    "user-friendly", "modern", "flexible", "lightweight", "seamless",
    "large", "small", "big", "huge", "many", "few", "several", "some",
    "various", "most", "often", "usually", "sometimes", "high", "low",
}
VAGUE_PHRASES = (
    "a few", "a lot", "a bit", "as needed", "if possible", "and so on",
    "etc", "and stuff", "or something", "kind of", "sort of",
    "as soon as possible", "where appropriate", "when needed", "for now",
)
# Leading words that refer back to something not in this text.
DANGLING_STARTS = ("it", "this", "that", "they", "these", "those", "the same")
PLACEHOLDER_RE = re.compile(r"\b(TBD|TODO|TBA|XXX|\?\?\?)\b|<[^>]+>|\[\s*\]")
ACRONYM_RE = re.compile(r"\b[A-Z]{2,6}s?\b")
GOAL_RE = re.compile(r"\b(need(s)? to|want(s)? to|should|goal is|so that|in order to|aim to)\b", re.I)
CONSTRAINT_RE = re.compile(
    r"\b(must|must not|never|always|only|at most|at least|no more than|"
    r"no less than|within|without|required|forbidden|don't|do not)\b",
    re.I,
)
NUMBER_RE = re.compile(r"\d")
QUOTED_RE = re.compile(r"[\"“`']([^\"”`']{2,60})[\"”`']")
COMMON_ACRONYMS = {
    "OK", "ID", "IDS", "UI", "API", "URL", "JSON", "HTTP", "HTTPS", "PR", "CI", "CLI", "AI", "I",
    # widely known formats, units and standards
    "CSV", "PDF", "HTML", "CSS", "SQL", "XML", "YAML", "SSH", "DNS", "TCP", "UDP", "IP",
    "CPU", "GPU", "RAM", "KB", "MB", "GB", "TB", "KIB", "MIB", "GIB", "TIB",
    "UTC", "GMT", "USD", "EUR", "GBP", "AM", "PM",
}
# Phrases that point at shared history the receiver may not have.
CONTEXT_PHRASES = ("the same", "as before", "last time", "like before", "as usual", "as discussed")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass
class Ambiguity:
    kind: str          # vague | unquantified | dangling_reference | placeholder | undefined_acronym
    span: str
    sentence_index: int
    question: str

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "span": self.span,
            "sentence_index": self.sentence_index,
            "question": self.question,
        }


@dataclass
class ElicitationResult:
    sentences: list[str]
    concepts: list[Concept] = field(default_factory=list)
    ambiguities: list[Ambiguity] = field(default_factory=list)

    @property
    def questions(self) -> list[str]:
        seen, out = set(), []
        for a in self.ambiguities:
            if a.question not in seen:
                seen.add(a.question)
                out.append(a.question)
        return out

    @property
    def ready(self) -> bool:
        return not self.ambiguities

    def to_dict(self) -> dict:
        return {
            "sentences": self.sentences,
            "concepts": [c.to_dict() for c in self.concepts],
            "ambiguities": [a.to_dict() for a in self.ambiguities],
            "questions": self.questions,
            "ready": self.ready,
        }


def split_sentences(text: str) -> list[str]:
    parts = [p.strip(" -*\t") for p in SENT_SPLIT_RE.split(text.strip())]
    return [p for p in parts if p]


def _words(sentence: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'\-]*", sentence)


def detect_ambiguities(sentences: list[str], defined_terms: set[str] | None = None) -> list[Ambiguity]:
    defined = {t.lower() for t in (defined_terms or set())}
    found: list[Ambiguity] = []
    full_text = " ".join(sentences)
    for i, s in enumerate(sentences):
        low = s.lower()
        # vague phrases first so "a few" is not also reported as "few"
        consumed: set[str] = set()
        for ph in VAGUE_PHRASES:
            if re.search(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])", low):
                found.append(Ambiguity("vague", ph, i, f'What exactly is meant by "{ph}" in: "{s}"?'))
                consumed.update(ph.split())
        for w in _words(s):
            lw = w.lower()
            if lw in VAGUE_TERMS and lw not in consumed and lw not in defined:
                consumed.add(lw)
                if NUMBER_RE.search(s) and lw in {"fast", "faster", "quick", "quickly", "slow", "large", "small", "high", "low", "many", "few", "soon"}:
                    continue  # already quantified in the same sentence
                found.append(Ambiguity(
                    "vague", w, i,
                    f'"{w}" is not checkable. What measurable threshold or criterion defines it?',
                ))
        # requirement with a comparative but no number
        if re.search(r"\b(more than|less than|fewer than|under|over|limit|limits|maximum|minimum|budget|cap|deadline|threshold)\b", low) and not NUMBER_RE.search(s):
            found.append(Ambiguity(
                "unquantified", s, i,
                f'This constraint has no number. What is the limit in: "{s}"?',
            ))
        words = _words(s)
        if i == 0 and words:
            # In the opening sentence a pronoun among the first three words has
            # no antecedent in this text ("It should...", "Make it better").
            for w in words[:3]:
                if w.lower() in DANGLING_STARTS:
                    found.append(Ambiguity(
                        "dangling_reference", w, i,
                        f'"{w}" refers to something not stated. What does it refer to?',
                    ))
                    break
        for ph in CONTEXT_PHRASES:
            if re.search(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])", low):
                found.append(Ambiguity(
                    "dangling_reference", ph, i,
                    f'"{ph}" assumes shared history. What exactly does it refer to?',
                ))
        for m in PLACEHOLDER_RE.finditer(s):
            found.append(Ambiguity(
                "placeholder", m.group(0), i,
                f'"{m.group(0)}" is a placeholder. What value should replace it?',
            ))
        for m in ACRONYM_RE.finditer(s):
            ac = m.group(0).rstrip("s") if m.group(0).endswith("s") and m.group(0)[:-1].isupper() else m.group(0)
            if ac in COMMON_ACRONYMS or ac.lower() in defined or PLACEHOLDER_RE.fullmatch(ac):
                continue
            # defined inline like "Think Before Speak (TBS)" or "TBS (Think Before Speak)"
            if re.search(r"\(\s*" + re.escape(ac) + r"\s*\)", full_text) or re.search(re.escape(ac) + r"\s*\([^)]{3,}\)", full_text):
                continue
            if any(a.kind == "undefined_acronym" and a.span == ac for a in found):
                continue
            found.append(Ambiguity(
                "undefined_acronym", ac, i,
                f'What does "{ac}" stand for here?',
            ))
    return found


def propose_concepts(sentences: list[str]) -> list[Concept]:
    concepts: dict[str, Concept] = {}

    def add(c: Concept) -> None:
        if c.id in concepts:
            return
        concepts[c.id] = c

    for i, s in enumerate(sentences):
        src = f"sentence:{i}"
        if CONSTRAINT_RE.search(s):
            add(Concept.new(_title(s), kind="constraint", definition=s, constraints=[s],
                            source=src, confidence=0.4))
        elif GOAL_RE.search(s):
            add(Concept.new(_title(s), kind="goal", definition=s, source=src, confidence=0.4))
        for m in QUOTED_RE.finditer(s):
            term = m.group(1).strip()
            add(Concept.new(term, kind="term", definition="",
                            open_questions=[f'Define "{term}".'], source=src, confidence=0.2))
    return list(concepts.values())


def _title(sentence: str, max_words: int = 6) -> str:
    words = _words(sentence)
    return " ".join(words[:max_words]) or sentence[:40]


def elicit(text: str, defined_terms: set[str] | None = None) -> ElicitationResult:
    sentences = split_sentences(text)
    result = ElicitationResult(sentences=sentences)
    result.ambiguities = detect_ambiguities(sentences, defined_terms)
    result.concepts = propose_concepts(sentences)
    # attach each ambiguity to the concept built from its sentence
    by_source = {c.source: c for c in result.concepts}
    for a in result.ambiguities:
        c = by_source.get(f"sentence:{a.sentence_index}")
        if c and a.question not in c.open_questions:
            c.open_questions.append(a.question)
    return result


__all__ = ["Ambiguity", "ElicitationResult", "elicit", "split_sentences", "detect_ambiguities", "propose_concepts", "slugify"]
