"""EXP-0023: the TBS 0.2 resolver (spec §4): generator coverage, Cycle 1 corpus, planted faults.

Run: ``python3 research/experiments/exp_0023.py``. Deterministic (seeded); no model calls.

Each planted fault ("mutant") replaces ``tbs.resolver.resolve_target`` or ``tbs.resolver.resolve``
with a variant that breaks one rule of spec §4.2. A mutant is caught when at least one generated
workspace's report differs from the brute-force oracle in ``tests/test_resolver.py``. A mutant that
no seed catches would be a rule the tests cannot see. ``tests/test_exp_0023.py`` keeps every one
caught.
"""

from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import tbs.resolver as R  # noqa: E402
from tests import test_resolver as T  # noqa: E402

SEEDS = range(400)
_target = R.resolve_target
_resolve = R.resolve


# ---------------------------------------------------------------------------- mutants
def search_inward(unit, target, scope=()):
    """Unqualified lookup from the root inward, instead of from P outward."""
    if target.package or target.section:
        return _target(unit, target, scope)
    defined = unit.paths.get(target.id, set())
    visible = [scope[:k] for k in range(0, len(scope) + 1) if scope[:k] in defined]
    if visible:
        key = (visible[0], target.id)
        return R._pin(R.Resolution("resolved", found=("", key), shadowed=len(visible) > 1),
                      unit, key, target)
    return _target(unit, target, scope)


def never_shadowed(unit, target, scope=()):
    r = _target(unit, target, scope)
    return R.Resolution(r.cls, r.reason, r.found, r.candidates, False, r.digest)


def ignore_pins(unit, target, scope=()):
    return _target(unit, R.Target(target.id, target.section, target.package, ""), scope)


def one_hidden_is_ambiguous(unit, target, scope=()):
    r = _target(unit, target, scope)
    return R.Resolution("ambiguous", "", None, r.candidates) if r.reason == "not_visible" else r


def fall_back_to_imports(unit, target, scope=()):
    """D1 the other way: an unqualified name may resolve to a package's root export."""
    r = _target(unit, target, scope)
    if r.reason == "not_defined" and not target.package and not target.section:
        for name in sorted(unit.imports):
            exports = unit.imports[name].exports
            if exports and ((), target.id) in exports:
                return R.Resolution("resolved", found=(name, ((), target.id)))
    return r


def skip_export_check(unit, target, scope=()):
    if target.package and target.package in unit.imports:
        pkg, key = unit.imports[target.package], (target.section, target.id)
        if key in pkg.concepts:
            return R._pin(R.Resolution("resolved", found=(target.package, key)), pkg, key, target)
    return _target(unit, target, scope)


def compare_16_digits(unit, target, scope=()):
    """A pin compared on 16 hex digits, as the 0.1 hash is."""
    r = _target(unit, target, scope)
    if r.cls == "hash_mismatch" and r.digest[:23] == target.digest[:23]:
        return R.Resolution("resolved", found=r.found, shadowed=r.shadowed)
    return r


def cycle_flag_on_depends_on_only(unit):
    rep = _resolve(unit)
    rep.entries = [R.Entry(e.source, e.field, e.via, e.target, e.resolution,
                           tuple(f for f in e.flags if f != "cycle" or e.via == "depends_on"))
                   for e in rep.entries]
    return rep


TARGET_MUTANTS: dict[str, Callable[..., Any]] = {
    "search inward instead of outward": search_inward,
    "never flag shadowed": never_shadowed,
    "ignore pins": ignore_pins,
    "one hidden definition reads ambiguous": one_hidden_is_ambiguous,
    "unqualified falls back to imports (D1 off)": fall_back_to_imports,
    "skip the export check": skip_export_check,
    "compare 16 hex digits only": compare_16_digits,
}
REPORT_MUTANTS: dict[str, Callable[..., Any]] = {
    "cycle flag on depends_on only": cycle_flag_on_depends_on_only,
}


def caught(name: str, seeds=SEEDS) -> int:
    """How many seeds' reports differ from the oracle with mutant ``name`` planted."""
    resolve = REPORT_MUTANTS.get(name, _resolve)
    if name in TARGET_MUTANTS:
        R.resolve_target = TARGET_MUTANTS[name]
    try:
        return sum(resolve(T.build(T.generate(s))).to_dict() != T.oracle(T.generate(s)) for s in seeds)
    finally:
        R.resolve_target = _target


# ---------------------------------------------------------------------------- report
def coverage(seeds=SEEDS) -> tuple[Counter, Counter]:
    seen, sizes = Counter(), Counter()
    for seed in seeds:
        data = T.generate(seed)
        rep = R.resolve(T.build(data))
        sizes["concepts"] += len(data["concepts"])
        sizes["entries"] += len(rep.entries)
        for e in rep.entries:
            seen[e.cls] += 1
            if e.resolution.reason:
                seen["reason:" + e.resolution.reason] += 1
            for f in e.flags:
                seen["flag:" + f] += 1
        seen["lints"] += len(rep.lints)
        seen["cycles"] += len(rep.cycles)
    return seen, sizes


def cycle1() -> tuple[Counter, list[tuple[list[str], str]]]:
    tot, cycles = Counter(), []
    for p in T.cycle1_packets():
        rep = R.resolve(R.Unit(p["concepts"]))
        tot["packets"] += 1
        tot["concepts"] += len(p["concepts"])
        tot.update(rep.counts())
        tot["notes"] += len(p["notes"])
        cycles += [(c, p["intent"][:70]) for c in rep.cycles]
    return tot, cycles


def main() -> None:
    t0 = time.perf_counter()
    seen, sizes = coverage()
    print(f"generator: {len(SEEDS)} workspaces, {sizes['concepts']} concepts, "
          f"{sizes['entries']} entries, {time.perf_counter() - t0:.3f} s")
    print("coverage:", dict(sorted(seen.items())))
    tot, cycles = cycle1()
    for members, intent in cycles:
        print("cycle1 cycle:", members, "| intent:", intent)
    print("cycle1:", {k: tot[k] for k in ("packets", "concepts", "resolved", "unresolved",
                                          "ambiguous", "hash_mismatch", "shadowed", "cycle",
                                          "cycles", "lints", "notes")})
    for name in list(TARGET_MUTANTS) + list(REPORT_MUTANTS):
        print(f"mutant {name!r}: {caught(name)} of {len(SEEDS)} seeds differ from the oracle")


if __name__ == "__main__":
    main()
