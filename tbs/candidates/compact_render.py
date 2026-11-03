"""Candidate: a compact plain-text rendering of a Concept Packet.

EXP-0008 found that about 43% of the tokens in ``ConceptPacket.render_markdown`` are structure:
headings, the packet hash, sender and receiver, concept ids in backticks, and one bullet per
relation. Against a prose digest with the same facts, the structure added 356 input tokens per
handoff and bought nothing measurable on paired-handoff v2, which is at a ceiling.

This candidate keeps every piece of meaning that ``render_markdown`` shows and drops the rest:

- one line per concept: ``Name (kind): definition`` followed by labelled fields;
- relations grouped by type and named by the target's name, not its id;
- no hash, sender, receiver, ids or markdown headings (the JSON form stays authoritative and
  carries the hashes);
- the status line and open questions appear only when the packet is not ready.

It is **not** the default. ``render_markdown`` is unchanged. Adopt this only if a pre-registered
comparison on a benchmark that can detect harm (one that is off the ceiling) shows no loss in
accuracy or clarification quality.
"""

from __future__ import annotations

from tbs.composer import ConceptPacket


def _label(key: str) -> str:
    text = key.replace("_", " ").strip()
    return text[:1].upper() + text[1:]


def _end(part: str) -> str:
    part = part.rstrip()
    return part if part.endswith((".", "!", "?", ":")) else part + "."


def render_compact(pkt: ConceptPacket) -> str:
    names = {c.id: c.name for c in pkt.concepts}
    lines = [f"Handoff: {pkt.intent}"]
    if pkt.status != "ready":
        lines.append("Not ready. Clarify before acting:")
        lines += [f"- {names.get(cid, cid)}: {q}" for cid, q in pkt.open_questions]
        lines += [f"- {names.get(cid, cid)} needs a definition" for cid in pkt.missing_definitions]
    for c in pkt.concepts:
        parts = [f"{c.name} ({c.kind}):" + (f" {c.definition}" if c.definition else "")]
        cons = [k for k in c.constraints if k != c.definition]
        if cons:
            parts.append("Must: " + " ".join(_end(k) for k in cons))
        for k, v in c.attributes.items():
            if k == "answers" and isinstance(v, dict):
                parts.append("Clarified: " + " ".join(_end(f"{q} -> {a}") for q, a in v.items()))
            else:
                parts.append(f"{_label(k)}: {v}")
        if c.examples:
            parts.append("Example: " + " ".join(_end(e) for e in c.examples))
        if c.counterexamples:
            parts.append("Not: " + " ".join(_end(e) for e in c.counterexamples))
        by_type: dict[str, list[str]] = {}
        for r in c.relations:
            by_type.setdefault(r.type, []).append(names.get(r.target, r.target)
                                                  + (f" ({r.note})" if r.note else ""))
        for t, targets in by_type.items():
            parts.append(f"{_label(t)}: " + "; ".join(targets))
        lines.append(" ".join(_end(p) for p in parts))
    if pkt.notes:
        lines.append("Notes: " + " ".join(pkt.notes))
    return "\n".join(lines) + "\n"
