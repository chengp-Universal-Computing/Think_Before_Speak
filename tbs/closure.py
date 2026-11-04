"""TBS 0.2 context closure (``docs/protocol/tbs-0.2.md`` section 5).

Given a workspace (a ``tbs.resolver.Unit``) and the sender's primary concepts, the closure is
the set of concepts a packet carries so that the receiver can resolve what it reads. It is a
deterministic breadth-first search over each concept's references (spec section 3.3 order),
resolved by the resolver (spec section 4):

- a followed reference that resolves inside the workspace is queued one level deeper;
- one that resolves to an import is recorded under ``imports``, followed or not, so that a
  self-contained packet can embed it (spec section 4.3);
- one that does not resolve (``unresolved``, ``ambiguous``, ``hash_mismatch``) goes to
  ``unresolved``, which makes a packet ``needs_clarification``;
- what is left out is listed with a reason: ``not_followed`` (a relation type outside ``follow``,
  or an in-text reference with ``text_refs`` off), ``depth``, ``budget`` or ``hash_mismatch``.

**A pin that does not match** (spec section 5, choice 9, draft 7, a draft default for the
owner). A reference whose pin is not the digest of the workspace concept it finds
(``hash_mismatch``, that concept not an import) is never followed. It is listed as
``hash_mismatch`` whatever ``follow``, the depth limit and the budgets say, unless the closure
carries that concept anyway (then a receiver finds it and recomputes the mismatch). A packet
reads such an entry as blocking (spec section 9, packet choice 11). Without it, a receiver whose
packet lacks the mismatched concept searched outward, and could find a carried concept with the
same id whose digest is the pin, and read ``resolved`` (spec section 4.3, the known gap of draft 6).

A ``left_out`` entry is kept only if its target is not in the final closure, so that "left out"
means left out. Entries are in discovery order. Every followed reference to a concept the budget
cut is listed, not only the one that discovered it (spec section 5, choice 8, draft 6): the
discoverer's entry, then the others found before the cut, at the cut; one found after the cut
when it is found. Without this, a packet read a second reference to a cut concept as undefined
or, when it carried a concept of that id at an outer scope, as that concept (spec section 4.3).
A concept at the depth limit lists its followed
references as ``depth`` and, like any other concept, its resolved references that are not followed
as ``not_followed`` (spec section 5, choice 7, draft 4), so that a packet can report every
reference whose target it does not carry (spec section 4.3).

**0.1 mode** (``MODE_01``: all seven relation types, depth 1, no in-text references, no budgets)
reproduces the Cycle 1 composer (``tbs.composer.Composer.compose``) exactly, notes included:
``compose_01`` returns the same ``ConceptPacket``. ``tests/test_closure.py`` checks this on
seeded random workspaces and on every saved Cycle 1 sender packet. ``compose_01`` does not apply
choice 9 (``list_mismatches=False``). Cycle 1 had no pins. Its composer reads any pinned target
as an undefined id, so 0.1 mode matches it for a pin that does not match, but not for one that
does: the 0.2 resolver resolves that one, and the closure follows it. This module does not change
``tbs.composer``; the runner's 0.1 path is untouched.

Budget cut order is breadth-first (D4's draft default). ``max_chars`` needs a ``measure``
callback, because characters depend on the rendering.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Sequence

from tbs.concept import RELATION_TYPES
from tbs.references import parse_target
from tbs.resolver import Key, Resolution, Unit, ordered_references, qualified, resolve_target

DEFAULT_FOLLOW = ("depends_on", "part_of", "refines")
TEXT = "text"
NOT_FOLLOWED, DEPTH, BUDGET = "not_followed", "depth", "budget"
HASH_MISMATCH = "hash_mismatch"     # choice 9 (draft 7): a pin that is not the found concept's digest
#: Cycle 1's behaviour (spec section 5, "0.1 mode").
MODE_01 = {"follow": RELATION_TYPES, "text_refs": False, "depth": 1, "max_concepts": None,
           "max_chars": None}
NOTE_UNDEFINED = "`{src}` {type} `{target}`, which is not defined in the workspace"
NOTE_DEPTH = "context `{src}` {type} `{target}`, not included (closure depth 1)"


@dataclass(frozen=True)
class LeftOut:
    source: str        # qualified key of the concept holding the reference ("" for a primary)
    via: str           # relation type, "text", or "primary" for a primary cut by a budget
    target: str        # the reference target as written
    reason: str        # not_followed | depth | budget | hash_mismatch
    found: Key | None = None   # the workspace concept it resolves to, if any

    def to_dict(self) -> dict[str, str]:
        return {"from": self.source, "via": self.via, "target": self.target, "reason": self.reason}


@dataclass(frozen=True)
class Unresolved:
    source: str
    field: str
    via: str
    target: str
    resolution: Resolution
    depth: int         # depth of the concept holding the reference


@dataclass
class Closure:
    concepts: list[Key] = field(default_factory=list)          # admitted, in breadth-first order
    depth_of: dict[Key, int] = field(default_factory=dict)
    left_out: list[LeftOut] = field(default_factory=list)
    imports: list[tuple[str, Key]] = field(default_factory=list)   # (package, key), each once
    unresolved: list[Unresolved] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)

    def report(self) -> dict[str, Any]:
        """The packet's ``closure`` field (spec section 9)."""
        s = self.settings
        return {"follow": list(s["follow"]), "text_refs": s["text_refs"], "depth": s["depth"],
                "max_concepts": s["max_concepts"], "max_chars": s["max_chars"],
                "left_out": [x.to_dict() for x in self.left_out]}


def _primary_key(unit: Unit, p: Key | str) -> Key:
    if isinstance(p, tuple):
        if p not in unit.concepts:
            raise KeyError(f"primary {qualified(p)!r} is not in the workspace")
        return p
    t = parse_target(p)
    if t is None or t.package or t.digest:
        raise KeyError(f"primary {p!r} must be an id or a section path in the workspace")
    res = resolve_target(unit, t, ())
    if res.cls != "resolved" or res.found is None:
        raise KeyError(f"primary {p!r} does not resolve from the root ({res.cls} {res.reason})".strip())
    return res.found[1]


def close(unit: Unit, primaries: Sequence[Key | str], follow: Iterable[str] = DEFAULT_FOLLOW,
          text_refs: bool = True, depth: int | None = None, max_concepts: int | None = None,
          max_chars: int | None = None,
          measure: Callable[[Sequence[Key]], int] | None = None, *,
          list_mismatches: bool = True) -> Closure:
    """The closure of ``primaries`` in ``unit`` (spec section 5). ``list_mismatches=False`` leaves
    out choice 9, as ``compose_01`` does: Cycle 1 had no pins, and its composer reads a pinned
    target as an undefined id, which draft 6's closure matched for a pin that does not match."""
    follow = tuple(follow)
    if max_chars is not None and measure is None:
        raise ValueError("max_chars needs a measure callback (characters depend on the rendering)")
    out = Closure(settings={"follow": follow, "text_refs": text_refs, "depth": depth,
                            "max_concepts": max_concepts, "max_chars": max_chars})
    keys = list(dict.fromkeys(_primary_key(unit, p) for p in primaries))
    if not keys:
        raise ValueError("a closure needs at least one primary")
    queue: list[tuple[Key, int, LeftOut | None]] = [(k, 0, None) for k in keys]
    seen = set(keys)
    pending: list[LeftOut] = []
    later: dict[Key, list[LeftOut]] = {}    # choice 8: further followed references to a queued concept
    cut: set[Key] = set()
    head = 0
    while head < len(queue):
        key, level, via = queue[head]
        head += 1
        fits = max_concepts is None or len(out.concepts) < max_concepts
        if fits and max_chars is not None:
            fits = measure([*out.concepts, key]) <= max_chars
        if not fits:
            first = via or LeftOut("", "primary", qualified(key), BUDGET, key)
            pending.append(LeftOut(first.source, first.via, first.target, BUDGET, key))
            pending.extend(later.pop(key, ()))
            cut.add(key)
            continue
        later.pop(key, None)
        out.concepts.append(key)
        out.depth_of[key] = level
        src = qualified(key)
        refs, _lints = ordered_references(unit, key)
        for ptr, rvia, target, res in refs:
            followed = (rvia == TEXT and text_refs) or (rvia != TEXT and rvia in follow)
            local = res.found[1] if res.cls == "resolved" and res.found and not res.found[0] else None
            if res.cls == "resolved" and res.found and res.found[0]:
                if res.found not in out.imports:
                    out.imports.append(res.found)
                continue
            if list_mismatches and res.cls == HASH_MISMATCH and res.found and not res.found[0]:   # choice 9
                pending.append(LeftOut(src, rvia, target, HASH_MISMATCH, res.found[1]))
                out.unresolved.append(Unresolved(src, ptr, rvia, target, res, level))
                continue
            if depth is not None and level >= depth:
                if followed:
                    pending.append(LeftOut(src, rvia, target, DEPTH, local))
                elif local is not None:          # choice 7: a packet must list it (spec 4.3)
                    pending.append(LeftOut(src, rvia, target, NOT_FOLLOWED, local))
                if res.cls != "resolved":
                    out.unresolved.append(Unresolved(src, ptr, rvia, target, res, level))
                continue
            if res.cls != "resolved":
                out.unresolved.append(Unresolved(src, ptr, rvia, target, res, level))
                continue
            if not followed:
                pending.append(LeftOut(src, rvia, target, NOT_FOLLOWED, local))
            elif local not in seen:
                seen.add(local)
                queue.append((local, level + 1, LeftOut(src, rvia, target, BUDGET, local)))
            elif local in cut:                    # choice 8: every reference to a cut concept
                pending.append(LeftOut(src, rvia, target, BUDGET, local))
            elif local not in out.depth_of:       # queued, not yet admitted or cut
                later.setdefault(local, []).append(LeftOut(src, rvia, target, BUDGET, local))
    admitted = set(out.concepts)
    out.left_out = [x for x in pending if x.found is None or x.found not in admitted]
    return out


def notes_01(closure: Closure) -> list[str]:
    """Cycle 1's notes for a 0.1-mode closure: undefined targets of primaries, then the targets
    of context concepts left out at depth 1, in discovery order."""
    notes: list[str] = []
    events: list[tuple[int, str]] = []
    order = {k: i for i, k in enumerate(closure.concepts)}
    for u in closure.unresolved:
        if u.depth == 0 and u.via != TEXT:       # 0.1 reads no in-text references
            events.append((order[_key_of(closure, u.source)], NOTE_UNDEFINED.format(
                src=_id(u.source), type=u.via, target=u.target)))
    for x in closure.left_out:
        if x.reason == DEPTH:
            events.append((order[_key_of(closure, x.source)], NOTE_DEPTH.format(
                src=_id(x.source), type=x.via, target=x.target)))
    # Discovery order is concept order, then reference order; sort is stable on concept order.
    for _i, text in sorted(events, key=lambda e: e[0]):
        notes.append(text)
    return notes


def _key_of(closure: Closure, qualified_src: str) -> Key:
    for k in closure.concepts:
        if qualified(k) == qualified_src:
            return k
    raise KeyError(qualified_src)


def _id(qualified_src: str) -> str:
    return qualified_src.rpartition("/")[2]


def compose_01(workspace: Any, intent: str, concept_ids: Iterable[str], sender: str = "",
               receiver: str = "", notes: Iterable[str] = ()) -> Any:
    """The Cycle 1 packet for ``concept_ids``, built by the 0.2 closure in 0.1 mode.

    ``workspace`` is a ``tbs.workspace.Workspace``. The result equals
    ``Composer(workspace).compose(intent, concept_ids, sender, receiver, notes=notes)``.
    """
    from tbs.composer import ConceptPacket
    primary = list(dict.fromkeys(concept_ids))
    if not intent.strip():
        raise ValueError("a packet needs an intent")
    if not primary:
        raise ValueError("a packet needs at least one concept")
    concepts = {c.id: c for c in workspace.concepts.values()} if hasattr(workspace, "concepts") \
        else {c.id: c for c in workspace}
    unit = Unit(concepts.values())
    cl = close(unit, [((), cid) for cid in primary], list_mismatches=False, **MODE_01)
    return ConceptPacket(intent=intent, concepts=[concepts[k[1]] for k in cl.concepts],
                         primary=primary, sender=sender, receiver=receiver,
                         notes=[*notes, *notes_01(cl)])
