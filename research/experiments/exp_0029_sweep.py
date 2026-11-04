"""EXP-0029: the three packet property tests' checks on more seeds than the tests use.

For each of the three draw kinds of ``tests/test_packet02.py`` (``generated``, ``budgets`` and
``intent references``, as replayed by ``exp_0029_mutations.draws``) and each workspace seed in
``--seeds`` (default 300 to 3299, which the tests do not use), build a packet and check:
- ``build`` does not refuse it (the parity guard, packet choice 10);
- ``load`` of its bytes gives the same document (the closure replay included);
- the agreement with the sender's workspace that the tests check (``GeneratedParity.agrees``).

    python3 -m research.experiments.exp_0029_sweep [--first 300] [--count 3000]

Deterministic; no model calls; writes nothing.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter

from research.experiments.exp_0029_mutations import after_build, draws
from tbs import packet02


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--first", type=int, default=300)
    p.add_argument("--count", type=int, default=3000)
    a = p.parse_args(argv)
    from tests.test_packet02 import GeneratedParity
    checker = GeneratedParity("test_generated")
    problems: list[str] = []
    for kind, seed0 in (("generated", 4302), ("budgets", 4310), ("intent references", 4318)):
        rng, seen = random.Random(seed0 + a.first), Counter()
        for seed in range(a.first, a.first + a.count):
            unit, pkgs = GeneratedParity.workspace(seed)
            named, prim, mode, opts = draws(kind, rng, unit, unit.keys())
            intent = f"intent {seed}" if named == "intent" else f"intent {seed}: {named}"
            try:
                doc = packet02.build(unit, intent, prim, packages=pkgs, mode=mode, **opts)
            except packet02.PacketError as e:
                problems.append(f"{kind} {seed}: build refused: {e}")
                continue
            after_build(kind, rng, doc)
            given = pkgs if mode == packet02.PINNED else None
            try:
                if packet02.load(packet02.to_json(doc), given) != doc:
                    problems.append(f"{kind} {seed}: load changed the document")
                checker.agrees(unit, doc, seed, seen)
            except (packet02.PacketError, AssertionError) as e:
                problems.append(f"{kind} {seed}: {type(e).__name__}: {str(e)[:200]}")
                continue
            seen["packets"] += 1
        keys = ("packets", "left_out hash_mismatch", "hash_mismatch recomputed", "blocking hash_mismatch",
                "left_out budget", "left_out depth", "left_out not_followed")
        print(f"{kind}: " + json.dumps({k: seen[k] for k in keys}))
    print(f"problems: {len(problems)}")
    for line in problems[:20]:
        print(" ", line)
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
