"""Concept Representation.

A Concept is the unit TBS communicates instead of loose prose: a named idea with
an explicit definition, the constraints that bound it, examples and
counterexamples that pin down its edges, typed relations to other concepts, and
the questions that are still open about it.

Concepts serialize to canonical JSON so that two agents can check, by content
hash, that they are talking about the same thing.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA_VERSION = "tbs.concept/0.1"

KINDS = (
    "term",        # a word or name whose meaning must be shared
    "entity",      # a thing in the domain
    "goal",        # an outcome someone wants
    "constraint",  # a rule the work must respect
    "action",      # a step or operation
    "metric",      # something measured
    "decision",    # a choice that was made, with its rationale
)

RELATION_TYPES = (
    "depends_on",
    "part_of",
    "refines",
    "conflicts_with",
    "example_of",
    "measured_by",
    "related_to",
)

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:[-_.][a-z0-9]+)*$")


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "concept"


@dataclass
class Relation:
    type: str
    target: str  # concept id
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = {"type": self.type, "target": self.target}
        if self.note:
            d["note"] = self.note
        return d


@dataclass
class Concept:
    id: str
    name: str
    kind: str = "term"
    definition: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)
    constraints: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    counterexamples: list[str] = field(default_factory=list)
    relations: list[Relation] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    confidence: float = 0.5
    source: str = ""
    version: int = 1

    # ---- construction -------------------------------------------------
    @classmethod
    def new(cls, name: str, **kw: Any) -> "Concept":
        return cls(id=kw.pop("id", None) or slugify(name), name=name, **kw)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Concept":
        data = dict(data)
        data.pop("schema", None)
        data.pop("hash", None)
        rels = [r if isinstance(r, Relation) else Relation(**r) for r in data.pop("relations", [])]
        known = {f for f in cls.__dataclass_fields__}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown concept fields: {sorted(unknown)}")
        return cls(relations=rels, **data)

    # ---- serialization ------------------------------------------------
    def to_dict(self, include_hash: bool = True) -> dict[str, Any]:
        d = asdict(self)
        d["relations"] = [r.to_dict() for r in self.relations]
        d = {"schema": SCHEMA_VERSION, **d}
        if include_hash:
            d["hash"] = self.content_hash()
        return d

    def content_hash(self) -> str:
        """Hash of the meaning-bearing content.

        Version, source and confidence are excluded: two agents holding the
        same definition, constraints, examples and relations hold the same
        concept even if they reached it by different routes.
        """
        d = asdict(self)
        for k in ("version", "source", "confidence"):
            d.pop(k)
        d["relations"] = sorted(
            (r.type, r.target, r.note) for r in self.relations
        )
        canonical = json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    # ---- checks -------------------------------------------------------
    def validate(self) -> list[str]:
        """Return a list of problems; empty means structurally valid."""
        issues: list[str] = []
        if not _SLUG_RE.match(self.id):
            issues.append(f"id {self.id!r} is not a lowercase slug")
        if not self.name.strip():
            issues.append("name is empty")
        if self.kind not in KINDS:
            issues.append(f"kind {self.kind!r} not in {KINDS}")
        if not 0.0 <= float(self.confidence) <= 1.0:
            issues.append("confidence must be within [0, 1]")
        if not self.definition.strip():
            issues.append("definition is empty")
        for r in self.relations:
            if r.type not in RELATION_TYPES:
                issues.append(f"relation type {r.type!r} not in {RELATION_TYPES}")
            if r.target == self.id:
                issues.append("concept relates to itself")
        if set(self.examples) & set(self.counterexamples):
            issues.append("an item is listed as both example and counterexample")
        return issues

    def is_settled(self) -> bool:
        """A concept is settled when it is valid and has no open questions."""
        return not self.validate() and not self.open_questions

    def relate(self, rel_type: str, target: str, note: str = "") -> "Concept":
        self.relations.append(Relation(rel_type, target, note))
        return self
