"""Concept Workspace.

A Workspace is where concepts are refined before they are communicated. It
keeps the current version of every concept plus an append-only history, so a
reader can see how a meaning changed and why. It persists to one JSON file.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .concept import Concept

WORKSPACE_SCHEMA = "tbs.workspace/0.1"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class HistoryEntry:
    at: str
    op: str            # add | update | remove | resolve
    concept_id: str
    version: int
    hash: str
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


@dataclass
class Workspace:
    name: str = "default"
    concepts: dict[str, Concept] = field(default_factory=dict)
    history: list[HistoryEntry] = field(default_factory=list)

    # ---- mutation -----------------------------------------------------
    def add(self, concept: Concept, note: str = "") -> Concept:
        if concept.id in self.concepts:
            raise KeyError(f"concept {concept.id!r} already exists; use update()")
        issues = [i for i in concept.validate() if i != "definition is empty"]
        if issues:
            raise ValueError(f"invalid concept {concept.id!r}: {issues}")
        self.concepts[concept.id] = concept
        self._log("add", concept, note)
        return concept

    def upsert(self, concept: Concept, note: str = "") -> Concept:
        if concept.id in self.concepts:
            return self.update(concept.id, note=note, **_fields(concept))
        return self.add(concept, note)

    def update(self, concept_id: str, note: str = "", **changes: Any) -> Concept:
        old = self.get(concept_id)
        data = old.to_dict(include_hash=False)
        data.update({k: (v if k != "relations" else [r.to_dict() if hasattr(r, "to_dict") else r for r in v])
                     for k, v in changes.items()})
        data["id"] = concept_id
        new = Concept.from_dict(data)
        if new.content_hash() == old.content_hash() and new.confidence == old.confidence:
            return old  # no change in meaning; no new version
        new.version = old.version + 1
        self.concepts[concept_id] = new
        self._log("update", new, note)
        return new

    def resolve_question(self, concept_id: str, question: str, answer: str) -> Concept:
        """Close an open question by recording its answer as an attribute."""
        c = self.get(concept_id)
        if question not in c.open_questions:
            raise KeyError(f"{concept_id!r} has no open question {question!r}")
        remaining = [q for q in c.open_questions if q != question]
        answers = dict(c.attributes.get("answers", {}))
        answers[question] = answer
        attrs = {**c.attributes, "answers": answers}
        updated = self.update(concept_id, note=f"resolved: {question}",
                              open_questions=remaining, attributes=attrs)
        self.history[-1].op = "resolve"
        return updated

    def remove(self, concept_id: str, note: str = "") -> None:
        c = self.concepts.pop(concept_id)
        self._log("remove", c, note)

    def _log(self, op: str, c: Concept, note: str) -> None:
        self.history.append(HistoryEntry(_now(), op, c.id, c.version, c.content_hash(), note))

    # ---- queries ------------------------------------------------------
    def get(self, concept_id: str) -> Concept:
        try:
            return self.concepts[concept_id]
        except KeyError:
            raise KeyError(f"no concept {concept_id!r} in workspace {self.name!r}") from None

    def __contains__(self, concept_id: str) -> bool:
        return concept_id in self.concepts

    def __len__(self) -> int:
        return len(self.concepts)

    def open_questions(self) -> list[tuple[str, str]]:
        return [(c.id, q) for c in self.concepts.values() for q in c.open_questions]

    def dangling_relations(self) -> list[tuple[str, str]]:
        return [(c.id, r.target) for c in self.concepts.values()
                for r in c.relations if r.target not in self.concepts]

    def neighbors(self, concept_id: str) -> list[str]:
        return [r.target for r in self.get(concept_id).relations if r.target in self.concepts]

    def validate(self) -> dict[str, list]:
        report: dict[str, list] = {"invalid": [], "dangling": self.dangling_relations()}
        for c in self.concepts.values():
            for issue in c.validate():
                report["invalid"].append((c.id, issue))
        return report

    # ---- persistence --------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": WORKSPACE_SCHEMA,
            "name": self.name,
            "concepts": [c.to_dict() for c in sorted(self.concepts.values(), key=lambda c: c.id)],
            "history": [h.to_dict() for h in self.history],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Workspace":
        if data.get("schema") != WORKSPACE_SCHEMA:
            raise ValueError(f"unsupported workspace schema {data.get('schema')!r}")
        ws = cls(name=data.get("name", "default"))
        for cd in data.get("concepts", []):
            c = Concept.from_dict(cd)
            if "hash" in cd and cd["hash"] != c.content_hash():
                raise ValueError(f"hash mismatch for concept {c.id!r}: file was edited inconsistently")
            ws.concepts[c.id] = c
        ws.history = [HistoryEntry(**h) for h in data.get("history", [])]
        return ws

    def save(self, path: str | os.PathLike) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".ws-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)
        return path

    @classmethod
    def load(cls, path: str | os.PathLike) -> "Workspace":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    @classmethod
    def load_or_new(cls, path: str | os.PathLike, name: str = "default") -> "Workspace":
        return cls.load(path) if Path(path).exists() else cls(name=name)

    def extend(self, concepts: Iterable[Concept], note: str = "") -> None:
        for c in concepts:
            self.upsert(c, note)


def _fields(c: Concept) -> dict[str, Any]:
    d = c.to_dict(include_hash=False)
    for k in ("schema", "id", "version"):
        d.pop(k, None)
    return d
