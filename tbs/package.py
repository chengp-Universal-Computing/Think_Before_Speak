"""TBS portable packages: ``tbs.package/0.1`` (``docs/protocol/tbs-0.2.md`` section 8).

A package is a named, versioned set of ``tbs.concept/0.2`` concepts with exports and pinned
imports, so a receiver can load a shared vocabulary offline and check that it is unchanged.

- ``build`` makes a package document, deterministically. Concepts are listed in canonical order
  (by qualified key), exports are sorted, imports are sorted by name.
- ``to_json`` writes the file bytes (spec section 7.3): ``json.dumps(doc, indent=2,
  ensure_ascii=False)`` in schema field order, then one newline.
- ``load`` parses and verifies: the schema and the exact field set, every concept's full digest,
  the package digest, the exports and the import entries. Any failure raises ``PackageError``.
- ``as_unit`` gives a ``tbs.resolver.Unit`` with the package's exports, so ``[[pkg:id]]`` resolves.
- ``import_cycles`` finds import cycles among packages (an error, spec section 8).

The package digest is the canonical JSON digest (spec section 7.2) of ``{name, version, exports
(sorted), concepts (sorted concept digests), imports (sorted by name)}``. It covers every
concept's meaning fields, every export and every import. A concept's ``confidence``, ``source`` and
``version`` are outside the concept digest, as in 0.1, so they are outside the package digest
too.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable, Mapping

from tbs.canonical import concept_digest, digest, is_slug, normalize_concept
from tbs.references import parse_target
from tbs.resolver import Unit, qualified, strongly_connected

SCHEMA = "tbs.package/0.1"
CONCEPT_SCHEMA = "tbs.concept/0.2"
FIELDS = ("schema", "name", "version", "exports", "concepts", "imports", "hash")
IMPORT_FIELDS = ("name", "version", "hash")
_VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
_DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}")


class PackageError(ValueError):
    """A package document that is malformed or does not verify."""


def concept_document(concept: Mapping[str, Any] | Any) -> dict[str, Any]:
    """A ``tbs.concept/0.2`` document: schema, the fields in schema order, then its full digest.
    As in 0.1 documents, a relation's empty ``note`` is left out."""
    d = normalize_concept(concept)
    d["relations"] = [{k: v for k, v in r.items() if k != "note" or v} for r in d["relations"]]
    return {"schema": CONCEPT_SCHEMA, **d, "hash": concept_digest(d)}


def package_digest(name: str, version: str, exports: Iterable[str], concept_digests: Iterable[str],
                   imports: Iterable[Mapping[str, str]]) -> str:
    return digest({"name": name, "version": version, "exports": sorted(exports),
                   "concepts": sorted(concept_digests),
                   "imports": [dict(i) for i in sorted(imports, key=lambda i: i["name"])]})


def _check_imports(name: str, imports: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    out, seen = [], set()
    for i in imports:
        if not isinstance(i, Mapping) or set(i) != set(IMPORT_FIELDS):
            raise PackageError(f"an import must have exactly the fields {IMPORT_FIELDS}: {i!r}")
        if not is_slug(i["name"]) or not isinstance(i["version"], str) \
                or not _VERSION_RE.fullmatch(i["version"]) \
                or not isinstance(i["hash"], str) or not _DIGEST_RE.fullmatch(i["hash"]):
            raise PackageError(f"bad import entry {dict(i)!r}")
        if i["name"] == name:
            raise PackageError(f"package {name!r} imports itself")
        if i["name"] in seen:
            raise PackageError(f"package {i['name']!r} is imported twice")
        seen.add(i["name"])
        out.append({k: i[k] for k in IMPORT_FIELDS})
    return sorted(out, key=lambda i: i["name"])


def build(name: str, version: str, concepts: Iterable[Mapping[str, Any] | Any], exports: Iterable[str],
          imports: Iterable[Mapping[str, str]] = ()) -> dict[str, Any]:
    """A package document. Raises ``PackageError`` (or ``ValueError`` from normalisation)."""
    if not is_slug(name):
        raise PackageError(f"package name {name!r} is not a slug")
    if not isinstance(version, str) or not _VERSION_RE.fullmatch(version):
        raise PackageError(f"package version {version!r} is not MAJOR.MINOR.PATCH")
    concepts = list(concepts)
    exports = sorted(set(exports))
    try:
        unit = Unit(concepts, exports=exports, name=name)
    except ValueError as e:
        raise PackageError(str(e)) from None
    docs = [concept_document(unit.concepts[k]) for k in unit.keys()]
    imps = _check_imports(name, imports)
    return {"schema": SCHEMA, "name": name, "version": version, "exports": exports, "concepts": docs,
            "imports": imps, "hash": package_digest(name, version, exports, [d["hash"] for d in docs], imps)}


def to_json(pkg: Mapping[str, Any]) -> str:
    return json.dumps({k: pkg[k] for k in FIELDS}, indent=2, ensure_ascii=False) + "\n"


def load(text: str) -> dict[str, Any]:
    """Parse and verify a package file. Returns the document; raises ``PackageError``."""
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as e:
        raise PackageError(f"not JSON: {e}") from None
    if not isinstance(doc, dict):
        raise PackageError("a package is a JSON object")
    if doc.get("schema") != SCHEMA:
        raise PackageError(f"unsupported package schema {doc.get('schema')!r}")
    if set(doc) != set(FIELDS):
        raise PackageError(f"package fields must be exactly {FIELDS}; got {sorted(doc)}")
    if not isinstance(doc["concepts"], list) or not isinstance(doc["exports"], list) \
            or not isinstance(doc["imports"], list):
        raise PackageError("concepts, exports and imports must be lists")
    digests = []
    for c in doc["concepts"]:
        if not isinstance(c, dict) or c.get("schema") != CONCEPT_SCHEMA:
            raise PackageError(f"every package concept is {CONCEPT_SCHEMA}")
        try:
            want = concept_digest(c)
        except ValueError as e:
            raise PackageError(f"concept {c.get('id')!r}: {e}") from None
        if c.get("hash") != want:
            raise PackageError(f"concept {c.get('id')!r}: hash {c.get('hash')!r} is not its digest {want}")
        digests.append(want)
    rebuilt = build(doc["name"], doc["version"], doc["concepts"], doc["exports"], doc["imports"])
    if doc["hash"] != rebuilt["hash"]:
        raise PackageError(f"package hash {doc['hash']!r} is not its digest {rebuilt['hash']}")
    if doc["exports"] != rebuilt["exports"] or doc["imports"] != rebuilt["imports"]:
        raise PackageError("exports and imports must be sorted and without repeats")
    return doc


def as_unit(pkg: Mapping[str, Any], imports: Mapping[str, Unit] | None = None) -> Unit:
    """The package as a resolver unit with its exports (its own references resolve inside it)."""
    return Unit(pkg["concepts"], imports=imports, exports=pkg["exports"], name=pkg["name"])


def resolve_imports(pkg: Mapping[str, Any], available: Iterable[Mapping[str, Any]]) -> dict[str, Unit]:
    """Units for ``pkg``'s imports, from verified packages in ``available``. Each import must match
    a package's name, version and hash exactly."""
    by_key = {(p["name"], p["version"]): p for p in available}
    out: dict[str, Unit] = {}
    for i in pkg["imports"]:
        found = by_key.get((i["name"], i["version"]))
        if found is None:
            raise PackageError(f"import {i['name']} {i['version']} is not available")
        if found["hash"] != i["hash"]:
            raise PackageError(f"import {i['name']} {i['version']}: pinned {i['hash']}, found {found['hash']}")
        out[i["name"]] = as_unit(found)
    return out


def import_cycles(packages: Iterable[Mapping[str, Any]]) -> list[list[str]]:
    """Import cycles among ``packages`` (by name), each sorted; an empty list means none."""
    pkgs = list(packages)
    names = [p["name"] for p in pkgs]
    known = set(names)
    edges = {p["name"]: [i["name"] for i in p["imports"] if i["name"] in known] for p in pkgs}
    return sorted(sorted(c) for c in strongly_connected(names, edges) if len(c) > 1)


def exported_keys(pkg: Mapping[str, Any]) -> list[str]:
    """The exports as qualified targets, in order (diagnostics)."""
    out = []
    for e in pkg["exports"]:
        t = parse_target(e)
        out.append(qualified((t.section, t.id)) if t else e)
    return out
