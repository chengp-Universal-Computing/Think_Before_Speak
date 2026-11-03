"""TBS 0.2 recursive inlining (``docs/protocol/tbs-0.2.md`` section 6): a rendering option, off by default.

At each in-text reference's point of use, the target's definition is appended after the
reference, as ``name [= definition]``. The inlined definition's own references are inlined in
turn, up to depth ``k``. A reference is rendered as written (the plain ``[[...]]`` text) when:
- its target is already on the current inlining path, so cycles terminate;
- the depth is used up;
- it does not resolve (``unresolved``, ``ambiguous`` or ``hash_mismatch``).

References inside masked text (code, URLs; spec section 3.2) are not references, so they are
never inlined. The renderer reports the characters inlining added. Before a receiver sees inlined
packets, that cost is measured on saved packets (ADR-0004).

    text, added = inline_concept_field(unit, key, text, depth=2)
"""

from __future__ import annotations

from typing import Callable

from tbs.references import scan_text
from tbs.resolver import Key, Unit, resolve_target

Path = tuple[tuple[str, Key], ...]   # (package, key) pairs on the current inlining path


Skip = Callable[[tuple[str, Key], str], bool]


def inline_text(unit: Unit, text: str, scope: tuple[str, ...] = (), depth: int = 1,
                path: Path = (), skip: Skip | None = None) -> str:
    """``text`` with its references inlined up to ``depth`` (resolved from ``scope`` in ``unit``).

    ``skip(owner, target)``, when given, keeps a reference as written: ``owner`` is the
    ``(package, key)`` whose text holds it (the last on ``path``) and ``target`` the target as
    written. A packet uses it for references its closure left out (spec section 9, choice 1)."""
    if depth <= 0:
        return text
    out, pos = [], 0
    for occ in scan_text(text).references:
        out.append(text[pos:occ.start])
        pos = occ.end
        if skip is not None and path and skip(path[-1], str(occ.target)):
            out.append(occ.raw)
            continue
        res = resolve_target(unit, occ.target, scope)
        if res.cls != "resolved" or res.found is None or res.found in path:
            out.append(occ.raw)
            continue
        pkg, key = res.found
        owner = unit.imports[pkg] if pkg else unit
        concept = owner.concepts[key]
        inner = inline_text(owner, concept["definition"], key[0], depth - 1, path + (res.found,), skip)
        out.append(f"{concept['name']} [= {inner}]")
    out.append(text[pos:])
    return "".join(out)


def inline_concept_field(unit: Unit, key: Key, text: str, depth: int = 1,
                         skip: Skip | None = None) -> tuple[str, int]:
    """One text field of the concept at ``key``, inlined; and the characters inlining added.
    The concept itself starts the path, so a reference to itself is never inlined."""
    result = inline_text(unit, text, key[0], depth, (("", key),), skip)
    return result, len(result) - len(text)
