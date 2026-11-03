"""EXP-0028: how often did the budget defect show? The budgeted property test's 300 packets, old and new.

Rebuilds the 300 packets of ``tests/test_packet02.py``'s ``test_generated_with_budgets`` (same
seeds, same random draws) with ``tbs/closure.py`` as of commit dc39ecb (before closure choice 8)
and as it is now. For each packet it counts the references a carried concept makes whose target
is a workspace concept the packet does not carry: such a reference must be ``left_out``. The
count of those that are not (read as undefined, or as another concept) is the defect.

    python3 -m research.experiments.exp_0028_defect_rate

Deterministic; no model calls. Reads one git object with ``git show``; writes nothing.
"""

from __future__ import annotations

import random
from collections import Counter

from research.experiments.exp_0028_mutations import old_closure
from tbs import packet02
from tbs.concept import RELATION_TYPES
from tbs.packet02 import LEFT_OUT, PINNED, SELF_CONTAINED, build
from tbs.resolver import qualified, resolve
from tests.test_packet02 import GeneratedParity


def run(close, guard: bool = True) -> Counter:
    """``guard=False`` turns off packet choice 10 (``build``'s parity guard, session 31), as at dc39ecb."""
    saved, saved_guard = packet02.close, packet02._parity_problem
    packet02.close = close
    if not guard:
        packet02._parity_problem = lambda *a: ""
    out = Counter()
    try:
        rng = random.Random(4310)                       # as in test_generated_with_budgets
        for seed in range(300):
            unit, pkgs = GeneratedParity.workspace(seed)
            keys = unit.keys()
            prim = rng.sample(keys, rng.randint(1, min(3, len(keys))))
            mode = rng.choice((SELF_CONTAINED, PINNED))
            budget = rng.choice(("concepts", "chars", "both"))
            opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(1, 4))),
                    "text_refs": rng.random() < 0.7, "depth": rng.choice((None, None, 1, 2)),
                    "max_concepts": rng.randint(0, 5) if budget != "chars" else None,
                    "max_chars": rng.randint(0, 600) if budget != "concepts" else None}
            try:
                doc = build(unit, f"intent {seed}", prim, packages=pkgs, mode=mode, **opts)
            except packet02.PacketError:
                out["packets refused by the parity guard"] += 1
                continue
            carried = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
            report = [e for e in doc["resolution"] if e["from"]]
            sender = [w for w in resolve(unit).entries if w.source in carried]
            bad = 0
            for e, w in zip(report, sender):
                if w.cls == "resolved" and not w.resolution.found[0] and w.resolution.resolved_to not in carried:
                    out["references to a workspace concept not carried"] += 1
                    if e["class"] != LEFT_OUT:
                        bad += 1
                        out[f"misreported as {e['class']}"] += 1
            out["packets"] += 1
            out["packets with a misreported reference"] += bool(bad)
            out["packets ready but misreported"] += bool(bad) and doc["status"] == packet02.READY
    finally:
        packet02.close, packet02._parity_problem = saved, saved_guard
    return out


def main() -> None:
    old = old_closure()
    print("closure at dc39ecb, no guard:  ", dict(run(old.close, guard=False)))
    print("closure at dc39ecb, with guard:", dict(run(old.close)))
    print("closure now, with guard:       ", dict(run(packet02.close)))


if __name__ == "__main__":
    main()
