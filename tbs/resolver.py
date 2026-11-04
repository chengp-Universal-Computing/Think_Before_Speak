"""TBS 0.2 resolution: scope, packages, pins and cycles (``docs/protocol/tbs-0.2.md`` §4).

A ``Unit`` is a set of ``tbs.concept/0.2`` concepts with one root: a workspace, a package, or (once
the closure is built) the concepts a packet carries. ``resolve(unit)`` classifies every reference
of every concept in it:

- ``resolved``: the target was found; flags ``shadowed`` and ``cycle`` may be set;
- ``unresolved``: with a ``reason``, one of ``not_imported``, ``not_exported``, ``not_defined``,
  ``not_visible`` (the id is defined at exactly one path the scope rule cannot see, given as the
  single ``candidates`` entry) or ``malformed`` (a relation target outside the grammar);
- ``ambiguous``: the id is defined at two or more paths the scope rule cannot see (``candidates``);
- ``hash_mismatch``: the target carries a pin that is not the found concept's 0.2 digest; the
  found concept is still reported (``resolved_to`` and its ``digest``).

In-text ``malformed`` lints (spec §3.2) stay literal text: they are listed in ``Report.lints`` and
do not block a packet. ``Report.cycles`` lists the ``depends_on`` cycles (Tarjan's algorithm).

Choices this module makes where spec draft 1 is open or silent (each is in spec draft 2, §4.4):

1. A relation target outside the grammar is ``unresolved`` with reason ``malformed``: a relation
   has to point at a concept. In-text malformed text stays a lint (spec §3.2: "not an error").
2. A package-qualified target that the package does not export is ``not_exported`` whether or not
   the package defines it. A finer reason would break receiver parity: a self-contained packet
   carries only the imported concepts it uses, so a receiver cannot tell the two cases apart.
3. Flags are set on every reference that found a concept, ``hash_mismatch`` included.
4. The ``cycle`` flag is set on a reference of any ``via`` (any relation type or ``text``) whose
   two ends are in one cycle, as §4.2 step 6 reads. Only ``depends_on`` edges make cycles.
   ``depends_on`` edges that found a concept count, ``hash_mismatch`` included. A self-loop is a
   component of one member and is not a cycle (``Concept.validate`` reports it in 0.1).
5. The report is in a canonical order: concepts by qualified form in code-point order, and each
   concept's references in §3.3 order (relations as written, then text fields). Sender and
   receiver then get the same list however they store their concepts.

Defaults implemented, not settled (spec §11): D1 (unqualified names never fall back to imports)
and D2 (section-qualified references exist). Deterministic; no model calls.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from tbs.canonical import concept_digest, normalize_concept
from tbs.references import Lint, Occurrence, Target, concept_references, parse_target

CLASSES = ("resolved", "unresolved", "ambiguous", "hash_mismatch")
FLAGS = ("shadowed", "cycle")
REASONS = ("not_imported", "not_exported", "not_defined", "not_visible", "malformed")
BLOCKING = ("unresolved", "ambiguous", "hash_mismatch")

Key = tuple[tuple[str, ...], str]  # (scope path, id)


def qualified(key: Key) -> str:
    """``a/b/id`` for the concept with scope ``["a", "b"]`` and id ``id``."""
    scope, ident = key
    return "".join(s + "/" for s in scope) + ident


class Unit:
    """Concepts with one root, their imports, and (for a package) the exports.

    ``concepts``: 0.1 or 0.2 concept dicts, or ``tbs.concept.Concept`` objects; 0.1 concepts are
    upgraded with ``scope: []`` (spec §1, item 4). At most one concept per (scope path, id).
    ``imports``: package name to ``Unit``. ``exports``: targets (``id`` or ``a/b/id``, no package,
    no pin), each naming a concept of the unit (spec §8); ``None`` for a workspace.
    """

    def __init__(self, concepts: Iterable[Mapping[str, Any] | Any] = (),
                 imports: Mapping[str, "Unit"] | None = None,
                 exports: Iterable[str] | None = None, name: str = ""):
        self.name = name
        self.concepts: dict[Key, dict[str, Any]] = {}
        self.paths: dict[str, set[tuple[str, ...]]] = {}  # id -> scope paths that define it
        for c in concepts:
            d = normalize_concept(c)
            key = (tuple(d["scope"]), d["id"])
            if key in self.concepts:
                raise ValueError(f"two concepts at {qualified(key)!r} (spec §2)")
            self.concepts[key] = d
            self.paths.setdefault(d["id"], set()).add(key[0])
        self.imports: dict[str, Unit] = dict(imports or {})
        self.exports: frozenset[Key] | None = None
        if exports is not None:
            keys = set()
            for e in exports:
                t = parse_target(e) if isinstance(e, str) else None
                if t is None or t.package or t.digest:
                    raise ValueError(f"export {e!r} is not an id or a section path")
                if (t.section, t.id) not in self.concepts:
                    raise ValueError(f"export {e!r} names no concept of the package (spec §8)")
                keys.add((t.section, t.id))
            self.exports = frozenset(keys)
        self._digests: dict[Key, str] = {}

    def digest_of(self, key: Key) -> str:
        if key not in self._digests:
            self._digests[key] = concept_digest(self.concepts[key])
        return self._digests[key]

    def keys(self) -> list[Key]:
        """Concept keys in canonical order: by qualified form, in code-point order."""
        return sorted(self.concepts, key=qualified)


@dataclass(frozen=True)
class Resolution:
    """How one target resolves from one scope path. ``found`` is the concept's key and the
    package name (``""`` for the unit itself); it is set for ``resolved`` and ``hash_mismatch``."""

    cls: str
    reason: str = ""
    found: tuple[str, Key] | None = None
    candidates: tuple[str, ...] = ()
    shadowed: bool = False
    digest: str = ""  # the found concept's digest, reported on ``hash_mismatch``

    @property
    def resolved_to(self) -> str:
        if self.found is None:
            return ""
        pkg, key = self.found
        return (pkg + ":" if pkg else "") + qualified(key)


@dataclass(frozen=True)
class Entry:
    """One reference of one concept, classified. ``field`` is a JSON Pointer into the concept."""

    source: str
    field: str
    via: str
    target: str
    resolution: Resolution
    flags: tuple[str, ...] = ()

    @property
    def cls(self) -> str:
        return self.resolution.cls

    def to_dict(self) -> dict[str, Any]:
        r = self.resolution
        d: dict[str, Any] = {"from": self.source, "field": self.field, "via": self.via,
                             "target": self.target, "class": r.cls, "flags": list(self.flags)}
        if r.reason:
            d["reason"] = r.reason
        if r.found is not None:
            d["resolved_to"] = r.resolved_to
        if r.cls == "hash_mismatch":
            d["digest"] = r.digest
        if r.candidates:
            d["candidates"] = list(r.candidates)
        return d

    def hint(self) -> str:
        """A human-readable diagnostic. Not part of the compared report."""
        r = self.resolution
        t = parse_target(self.target)
        if r.cls == "resolved":
            return f"`{self.target}` is `{r.resolved_to}`"
        if r.cls == "hash_mismatch":
            return f"the pin is not the digest of `{r.resolved_to}`, which is `{r.digest}`"
        if r.cls == "ambiguous":   # a root definition is always visible, so every path is non-empty
            return ("defined at " + ", ".join(f"`{c.rpartition('/')[0]}`" for c in r.candidates)
                    + "; write one of " + ", ".join(f"`[[{c}]]`" for c in r.candidates))
        if r.reason == "not_visible":
            where = r.candidates[0].rpartition("/")[0]
            return f"defined at `{where}`; write `[[{r.candidates[0]}]]`"
        if r.reason == "not_imported" and t is not None:
            return f"package `{t.package}` is not imported"
        if r.reason == "not_exported" and t is not None:
            return f"package `{t.package}` does not export `{t.qualified.partition(':')[2]}`"
        if r.reason == "malformed":
            return f"`{self.target}` is not a reference target"
        return f"`{self.target}` is not defined"


@dataclass
class Report:
    entries: list[Entry] = field(default_factory=list)
    lints: list[dict[str, str]] = field(default_factory=list)
    cycles: list[list[str]] = field(default_factory=list)

    def blocking(self) -> list[Entry]:
        """Entries that make a packet ``needs_clarification`` (spec §9)."""
        return [e for e in self.entries if e.cls in BLOCKING]

    def counts(self) -> dict[str, int]:
        out = {c: 0 for c in CLASSES}
        out.update({f: 0 for f in FLAGS})
        for e in self.entries:
            out[e.cls] += 1
            for f in e.flags:
                out[f] += 1
        out["lints"] = len(self.lints)
        out["cycles"] = len(self.cycles)
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"entries": [e.to_dict() for e in self.entries], "lints": list(self.lints),
                "cycles": [list(c) for c in self.cycles]}


# ---------------------------------------------------------------------------- one target
def resolve_target(unit: Unit, target: Target, scope: tuple[str, ...] = ()) -> Resolution:
    """Resolve ``target`` as written in a concept of ``unit`` whose scope path is ``scope``
    (spec §4.2, steps 1 to 5). The packet intent resolves from the root, ``scope=()``."""
    scope = tuple(scope)
    if target.package:                                         # step 1
        pkg = unit.imports.get(target.package)
        if pkg is None:
            return Resolution("unresolved", "not_imported")
        key = (target.section, target.id)
        if pkg.exports is None or key not in pkg.exports:
            return Resolution("unresolved", "not_exported")
        return _pin(Resolution("resolved", found=(target.package, key)), pkg, key, target)
    if target.section:                                         # step 2
        key = (target.section, target.id)
        if key not in unit.concepts:
            return Resolution("unresolved", "not_defined")
        return _pin(Resolution("resolved", found=("", key)), unit, key, target)
    defined = unit.paths.get(target.id, set())                 # step 3
    visible = [scope[:k] for k in range(len(scope), -1, -1) if scope[:k] in defined]
    if visible:
        key = (visible[0], target.id)
        return _pin(Resolution("resolved", found=("", key), shadowed=len(visible) > 1),
                    unit, key, target)
    others = tuple(sorted(qualified((p, target.id)) for p in defined))   # step 4
    if len(others) >= 2:
        return Resolution("ambiguous", candidates=others)
    if len(others) == 1:
        return Resolution("unresolved", "not_visible", candidates=others)
    return Resolution("unresolved", "not_defined")


def _pin(res: Resolution, owner: Unit, key: Key, target: Target) -> Resolution:
    """Step 5: a pinned target must carry the found concept's full 0.2 digest."""
    if not target.digest:
        return res
    actual = owner.digest_of(key)
    if actual == target.digest:
        return res
    return Resolution("hash_mismatch", found=res.found, shadowed=res.shadowed, digest=actual)


# ---------------------------------------------------------------------------- a whole unit
def ordered_references(unit: Unit, key: Key) -> tuple[list[tuple[str, str, str, Resolution]], list[Lint]]:
    """The references of the concept at ``key``, resolved, in the order of spec §3.3.

    Returns ``(entries, text_lints)``. Each entry is ``(field, via, target, resolution)``:
    relation targets first, in the order written (a target outside the grammar is ``unresolved``,
    reason ``malformed``: an entry, not a lint), then in-text references in field order and
    position. ``text_lints`` are the ``malformed`` lints of text fields."""
    d = unit.concepts[key]
    scan = concept_references(d)
    rel_refs = {r.field: r for r in scan.references if _is_target_field(r.field)}
    rel_bad = {x.field: x for x in scan.lints if _is_target_field(x.field)}
    out: list[tuple[str, str, str, Resolution]] = []
    for i in range(len(d["relations"])):
        ptr = f"/relations/{i}/target"
        if ptr in rel_refs:
            occ: Occurrence = rel_refs[ptr]
            out.append((ptr, occ.via, str(occ.target), resolve_target(unit, occ.target, key[0])))
        else:
            bad = rel_bad[ptr]
            out.append((ptr, bad.via, bad.raw, Resolution("unresolved", "malformed")))
    for occ in scan.references:
        if not _is_target_field(occ.field):
            out.append((occ.field, occ.via, str(occ.target), resolve_target(unit, occ.target, key[0])))
    return out, [x for x in scan.lints if not _is_target_field(x.field)]


def resolve(unit: Unit) -> Report:
    """Classify every reference of every concept in ``unit`` and find ``depends_on`` cycles."""
    report = Report()
    pending: list[tuple[str, str, str, str, Resolution]] = []
    for key in unit.keys():
        src = qualified(key)
        refs, text_lints = ordered_references(unit, key)
        pending += [(src, ptr, via, target, res) for ptr, via, target, res in refs]
        report.lints += [{"from": src, "field": x.field, "raw": x.raw} for x in text_lints]
    edges: dict[str, list[str]] = {}
    for src, _ptr, via, _target, res in pending:
        if via == "depends_on" and res.found is not None and not res.found[0]:
            edges.setdefault(src, []).append(qualified(res.found[1]))
    nodes = [qualified(k) for k in unit.keys()]
    report.cycles = [c for c in strongly_connected(nodes, edges) if len(c) > 1]
    report.cycles.sort(key=lambda c: c[0])
    component = {m: i for i, c in enumerate(report.cycles) for m in c}
    for src, ptr, via, target, res in pending:
        flags = []
        if res.shadowed:
            flags.append("shadowed")
        if (res.found is not None and not res.found[0] and src in component
                and component.get(qualified(res.found[1])) == component[src]):
            flags.append("cycle")
        report.entries.append(Entry(src, ptr, via, target, res, tuple(flags)))
    return report


def _is_target_field(ptr: str) -> bool:
    parts = ptr.split("/")
    return len(parts) == 4 and parts[1] == "relations" and parts[2].isdigit() and parts[3] == "target"


def strongly_connected(nodes: Iterable[str], edges: Mapping[str, Iterable[str]]) -> list[list[str]]:
    """Tarjan's algorithm, iterative (no recursion limit). Every node, including edge targets
    not in ``nodes``, ends up in exactly one component; each component's members are sorted."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    out: list[list[str]] = []
    order = list(dict.fromkeys(list(nodes) + [w for v in edges for w in edges[v]]))
    for root in order:
        if root in index:
            continue
        index[root] = low[root] = len(index)
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(edges.get(root, ())))]
        while work:
            v, successors = work[-1]
            for w in successors:
                if w not in index:
                    index[w] = low[w] = len(index)
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, iter(edges.get(w, ()))))
                    break
                if w in on_stack:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on_stack.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    out.append(sorted(comp))
    return out
