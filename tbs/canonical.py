"""TBS 0.2 canonical JSON, digests and concept normalisation (``docs/protocol/tbs-0.2.md`` §1, §7.2).

One rule for every 0.2 hash: ``json.dumps(x, sort_keys=True, separators=(",", ":"),
ensure_ascii=False)``, encoded as UTF-8, and the digest is ``"sha256:"`` followed by all 64
lowercase hex digits.

The 0.2 concept digest is the 0.1 field rule (``tbs.concept.Concept.content_hash``) applied to the
0.2 fields: every field except ``version``, ``source`` and ``confidence``, relations as sorted
``[type, target, note]`` triples, plus ``scope`` and ``aliases``, with the full digest.
``tests/test_resolver.py`` checks on every committed Cycle 1 concept that dropping ``scope`` and
``aliases`` and cutting the digest to 16 hex digits gives back the 0.1 hash.

This module is new and imports nothing from the 0.1 packet code, so the runner's
``tbs.packet/0.1`` path is untouched.

Portability (for a JavaScript verifier):

- keys sort by code point; JavaScript's default sort compares UTF-16 units (spec §7.1);
- relation triples sort by code point too, item by item;
- ``NaN`` and infinities are rejected (Python would write ``NaN``, which is not JSON);
- a lone surrogate cannot be encoded as UTF-8 and is rejected; JavaScript's ``TextEncoder``
  would silently write U+FFFD instead, so a port has to reject it as well;
- floats and integers beyond 2**53 are written differently by the two languages (spec §7.2).
  They are not rejected here, but they break cross-language verification.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping

CONCEPT_SCHEMA_01 = "tbs.concept/0.1"
CONCEPT_SCHEMA_02 = "tbs.concept/0.2"

#: Fields of a ``tbs.concept/0.2`` document, in schema order (0.1's fields, then the two new ones).
CONCEPT_FIELDS = ("id", "name", "kind", "definition", "attributes", "constraints", "examples",
                  "counterexamples", "relations", "open_questions", "confidence", "source",
                  "version", "scope", "aliases")
#: Fields that do not enter the concept digest (as in 0.1).
UNHASHED_FIELDS = ("version", "source", "confidence")

_LIST_FIELDS = ("constraints", "examples", "counterexamples", "open_questions")
_SLUG_RE = re.compile(r"[a-z0-9]+(?:[-_.][a-z0-9]+)*")


def canonical_json(value: Any) -> bytes:
    """The canonical bytes of ``value`` (spec §7.2). Raises ``ValueError`` on NaN, infinities and
    lone surrogates, which have no portable canonical form."""
    try:
        text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False)
        return text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"not encodable as UTF-8 (lone surrogate?): {exc}") from None


def digest(value: Any) -> str:
    """``"sha256:"`` and the 64 hex digits of the SHA-256 of ``canonical_json(value)``."""
    return "sha256:" + hashlib.sha256(canonical_json(value)).hexdigest()


def is_slug(text: Any) -> bool:
    return isinstance(text, str) and _SLUG_RE.fullmatch(text) is not None


def normalize_concept(concept: Mapping[str, Any] | Any) -> dict[str, Any]:
    """A ``tbs.concept/0.2`` dict with every field present, in schema order, without ``hash``.

    Accepts a 0.1 or 0.2 concept dict or a ``tbs.concept.Concept``. A 0.1 concept is upgraded
    mechanically (spec §1, item 4): ``scope: []`` and ``aliases: []`` are added. Missing fields
    take the 0.1 dataclass defaults, so a sparse dict and its filled-in form normalise (and hash)
    alike. Raises ``ValueError`` on unknown fields (spec §1, item 3), on a 0.1 document that
    carries ``scope`` or ``aliases``, and on an id, scope or alias of the wrong form.
    """
    d = dict(concept) if isinstance(concept, Mapping) else dict(concept.to_dict(include_hash=False))
    schema = d.pop("schema", CONCEPT_SCHEMA_02)
    d.pop("hash", None)
    if schema not in (CONCEPT_SCHEMA_01, CONCEPT_SCHEMA_02):
        raise ValueError(f"unknown concept schema {schema!r}")
    unknown = sorted(set(d) - set(CONCEPT_FIELDS))
    if unknown:
        raise ValueError(f"unknown concept fields: {unknown}")
    if schema == CONCEPT_SCHEMA_01 and ("scope" in d or "aliases" in d):
        raise ValueError("a tbs.concept/0.1 document has no scope or aliases")
    for name in ("id", "name"):
        if not isinstance(d.get(name), str):
            raise ValueError(f"concept field {name!r} must be a string")
    if not is_slug(d["id"]):
        raise ValueError(f"concept id {d['id']!r} is not a slug")
    scope = d.get("scope", [])
    if not isinstance(scope, (list, tuple)) or not all(is_slug(s) for s in scope):
        raise ValueError(f"concept {d['id']!r}: scope must be a list of slugs, got {scope!r}")
    aliases = d.get("aliases", [])
    if not isinstance(aliases, (list, tuple)) or not all(isinstance(a, str) for a in aliases):
        raise ValueError(f"concept {d['id']!r}: aliases must be a list of strings")
    relations = []
    for rel in d.get("relations", []) or []:
        r = dict(rel) if isinstance(rel, Mapping) else {"type": rel.type, "target": rel.target,
                                                          "note": rel.note}
        extra = sorted(set(r) - {"type", "target", "note"})
        if extra:
            raise ValueError(f"concept {d['id']!r}: unknown relation fields {extra}")
        if not all(isinstance(r.get(k, ""), str) for k in ("type", "target", "note")):
            raise ValueError(f"concept {d['id']!r}: relation fields must be strings")
        relations.append({"type": r.get("type", ""), "target": r.get("target", ""),
                          "note": r.get("note", "")})
    out = {
        "id": d["id"],
        "name": d["name"],
        "kind": d.get("kind", "term"),
        "definition": d.get("definition", ""),
        "attributes": d.get("attributes", {}),
        **{k: list(d.get(k, [])) for k in ("constraints", "examples", "counterexamples")},
        "relations": relations,
        "open_questions": list(d.get("open_questions", [])),
        "confidence": d.get("confidence", 0.5),
        "source": d.get("source", ""),
        "version": d.get("version", 1),
        "scope": list(scope),
        "aliases": list(aliases),
    }
    for k in _LIST_FIELDS:
        if not all(isinstance(x, str) for x in out[k]):
            raise ValueError(f"concept {d['id']!r}: {k} must be a list of strings")
    return out


def concept_hash_fields(concept: Mapping[str, Any] | Any) -> dict[str, Any]:
    """The object whose canonical JSON the 0.2 concept digest hashes."""
    d = normalize_concept(concept)
    for k in UNHASHED_FIELDS:
        d.pop(k)
    d["relations"] = sorted([r["type"], r["target"], r["note"]] for r in d["relations"])
    return d


def concept_digest(concept: Mapping[str, Any] | Any) -> str:
    """The full 0.2 concept digest (spec §7.2): 64 hex digits, ``scope`` and ``aliases`` included."""
    return digest(concept_hash_fields(concept))
