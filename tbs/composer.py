"""Concept Composer.

The Composer turns an intent plus a set of workspace concepts into a Concept
Packet: a self-describing message that carries the meaning the receiver needs,
not just the words. It also enforces the core TBS rule: do not speak while the
meaning is unsettled. A packet whose concepts still have open questions is
marked ``needs_clarification`` and lists the questions to ask first.

Cycle 1 includes direct (one-hop) relation targets so the receiver is not
handed dangling references. Full transitive closure, lexical scope and
recursive inlining are Cycle 2 work.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Iterable

from .concept import Concept
from .workspace import Workspace

PACKET_SCHEMA = "tbs.packet/0.1"


@dataclass
class ConceptPacket:
    intent: str
    concepts: list[Concept]
    primary: list[str]                       # ids the sender selected
    sender: str = ""
    receiver: str = ""
    notes: list[str] = field(default_factory=list)

    @property
    def open_questions(self) -> list[tuple[str, str]]:
        return [(c.id, q) for c in self.concepts for q in c.open_questions]

    @property
    def constraints(self) -> list[tuple[str, str]]:
        out = []
        for c in self.concepts:
            for k in c.constraints:
                out.append((c.id, k))
        return out

    @property
    def missing_definitions(self) -> list[str]:
        return [c.id for c in self.concepts if not c.definition.strip()]

    @property
    def status(self) -> str:
        if self.open_questions or self.missing_definitions:
            return "needs_clarification"
        return "ready"

    def packet_hash(self) -> str:
        body = {
            "intent": self.intent,
            "concepts": sorted(c.content_hash() for c in self.concepts),
            "primary": sorted(self.primary),
        }
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        return "sha256:" + hashlib.sha256(raw).hexdigest()[:16]

    # ---- serialization ------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": PACKET_SCHEMA,
            "intent": self.intent,
            "sender": self.sender,
            "receiver": self.receiver,
            "status": self.status,
            "primary": self.primary,
            "concepts": [c.to_dict() for c in self.concepts],
            "open_questions": [{"concept": cid, "question": q} for cid, q in self.open_questions],
            "notes": self.notes,
            "hash": self.packet_hash(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any], verify: bool = True) -> "ConceptPacket":
        if data.get("schema") != PACKET_SCHEMA:
            raise ValueError(f"unsupported packet schema {data.get('schema')!r}")
        concepts = []
        for cd in data["concepts"]:
            c = Concept.from_dict(cd)
            if verify and cd.get("hash") and cd["hash"] != c.content_hash():
                raise ValueError(f"concept {c.id!r} hash mismatch: content changed in transit")
            concepts.append(c)
        pkt = cls(intent=data["intent"], concepts=concepts, primary=list(data.get("primary", [])),
                  sender=data.get("sender", ""), receiver=data.get("receiver", ""),
                  notes=list(data.get("notes", [])))
        if verify and data.get("hash") and data["hash"] != pkt.packet_hash():
            raise ValueError("packet hash mismatch")
        return pkt

    @classmethod
    def from_json(cls, text: str, verify: bool = True) -> "ConceptPacket":
        return cls.from_dict(json.loads(text), verify=verify)

    def render_markdown(self) -> str:
        """Human/LLM-readable rendering; the JSON form stays authoritative."""
        lines = [f"# TBS Packet: {self.intent}", ""]
        lines.append(f"- status: **{self.status}**")
        lines.append(f"- hash: `{self.packet_hash()}`")
        if self.sender or self.receiver:
            lines.append(f"- from: {self.sender or '?'} to: {self.receiver or '?'}")
        lines.append("")
        if self.status != "ready":
            lines.append("## Clarify before acting")
            for cid, q in self.open_questions:
                lines.append(f"- [{cid}] {q}")
            for cid in self.missing_definitions:
                lines.append(f"- [{cid}] needs a definition")
            lines.append("")
        lines.append("## Concepts")
        for c in self.concepts:
            tag = "" if c.id in self.primary else " (context)"
            lines.append(f"### {c.name} `{c.id}` · {c.kind}{tag}")
            if c.definition:
                lines.append(c.definition)
            for k in c.constraints:
                if k != c.definition:
                    lines.append(f"- constraint: {k}")
            for k, v in c.attributes.items():
                if k == "answers":
                    for q, a in v.items():
                        lines.append(f"- clarified: {q} -> {a}")
                else:
                    lines.append(f"- {k}: {v}")
            for e in c.examples:
                lines.append(f"- example: {e}")
            for e in c.counterexamples:
                lines.append(f"- not: {e}")
            for r in c.relations:
                lines.append(f"- {r.type} -> `{r.target}`" + (f" ({r.note})" if r.note else ""))
            lines.append("")
        if self.notes:
            lines.append("## Notes")
            lines.extend(f"- {n}" for n in self.notes)
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def render_compact(self) -> str:
        """Plain-text rendering with the meaning of ``render_markdown`` and none of its structure.

        One line per concept (``Name (kind): definition`` then labelled fields); relations named
        by the target's name; no hash, sender, receiver, ids or headings (the JSON form stays
        authoritative and carries the hashes). The status line and questions appear only when
        the packet is not ready. Every example and counterexample has its own label, so no item
        is read outside its label's scope.

        EXP-0017 (24 condensed packets, haiku receivers, concurrent markdown control): 7.2% fewer
        receiver input tokens, required failures 6/792 vs 7/792 (non-inferior at a 1-point
        margin), no real forbidden-value use in either form. Costs: receivers copied
        counterexamples into "excluded" lists far more often (51 set-aside matches vs 13), and
        (exploratory) wrote about 6% more output tokens, so input plus output was flat (+0.6%)
        and cost per call rose. Opt-in only: ``render_markdown`` stays the default.
        """
        names = {c.id: c.name for c in self.concepts}
        lines = [f"Handoff: {self.intent}"]
        if self.status != "ready":
            lines.append("Not ready. Clarify before acting:")
            lines += [f"- {names.get(cid, cid)}: {q}" for cid, q in self.open_questions]
            lines += [f"- {names.get(cid, cid)} needs a definition" for cid in self.missing_definitions]
        for c in self.concepts:
            kind = c.kind if c.id in self.primary else f"{c.kind}, context"
            parts = [f"{c.name} ({kind}):" + (f" {c.definition}" if c.definition else "")]
            cons = [k for k in c.constraints if k != c.definition]
            if cons:
                parts.append("Must: " + " ".join(_end(k) for k in cons))
            for k, v in c.attributes.items():
                if k == "answers" and isinstance(v, dict):
                    parts.append("Clarified: " + " ".join(_end(f"{q} -> {a}") for q, a in v.items()))
                else:
                    parts.append(f"{_label(k)}: {v}")
            parts += [f"Example: {e}" for e in c.examples]
            parts += [f"Not: {e}" for e in c.counterexamples]
            by_type: dict[str, list[str]] = {}
            for r in c.relations:
                by_type.setdefault(r.type, []).append(names.get(r.target, r.target)
                                                      + (f" ({r.note})" if r.note else ""))
            for t, targets in by_type.items():
                parts.append(f"{_label(t)}: " + "; ".join(targets))
            lines.append(" ".join(_end(p) for p in parts))
        if self.notes:
            lines.append("Notes: " + " ".join(self.notes))
        return "\n".join(lines) + "\n"


def _label(key: str) -> str:
    text = key.replace("_", " ").strip()
    return text[:1].upper() + text[1:]


def _end(part: str) -> str:
    part = part.rstrip()
    return part if part.endswith((".", "!", "?", ":")) else part + "."


class Composer:
    def __init__(self, workspace: Workspace):
        self.ws = workspace

    def compose(self, intent: str, concept_ids: Iterable[str], sender: str = "",
                receiver: str = "", include_context: bool = True, notes: Iterable[str] = ()) -> ConceptPacket:
        primary = list(dict.fromkeys(concept_ids))
        if not intent.strip():
            raise ValueError("a packet needs an intent")
        if not primary:
            raise ValueError("a packet needs at least one concept")
        selected: dict[str, Concept] = {}
        for cid in primary:
            selected[cid] = self.ws.get(cid)
        notes = list(notes)
        if include_context:
            for cid in primary:
                for r in self.ws.get(cid).relations:
                    if r.target in self.ws:
                        selected.setdefault(r.target, self.ws.get(r.target))
                    else:
                        notes.append(f"`{cid}` {r.type} `{r.target}`, which is not defined in the workspace")
            # Cycle 1 closure is one hop. Say what was left out rather than drop it silently.
            for cid in list(selected):
                if cid in primary:
                    continue
                for r in self.ws.get(cid).relations:
                    if r.target not in selected:
                        notes.append(f"context `{cid}` {r.type} `{r.target}`, not included (closure depth 1)")
        return ConceptPacket(intent=intent, concepts=list(selected.values()), primary=primary,
                             sender=sender, receiver=receiver, notes=notes)


def compose_from_text(text: str, intent: str, workspace: Workspace | None = None) -> ConceptPacket:
    """Elicit concepts from free text and compose them in one step."""
    from .elicitation import elicit

    ws = workspace or Workspace(name="adhoc")
    res = elicit(text, defined_terms=set(ws.concepts))
    ids = []
    for c in res.concepts:
        ws.upsert(c, note="elicited")
        ids.append(c.id)
    notes = [f"unattached ambiguity: {a.question}" for a in res.ambiguities
             if not any(c.source == f"sentence:{a.sentence_index}" for c in res.concepts)]
    if not ids:
        c = Concept.new(intent, kind="goal", definition=text.strip(), source="text",
                        open_questions=res.questions)
        ws.upsert(c)
        ids = [c.id]
    return Composer(ws).compose(intent, ids, notes=notes)
