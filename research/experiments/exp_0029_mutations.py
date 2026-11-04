"""EXP-0029: does the draft-7 rule for a pin that does not match do what it is for, and is it tested?

1. Why the reference rejects each of session 32's four shared rejects (the first line of its
   error), and whether a digest-only receiver (EXP-0028) accepts them.
2. Planted faults, one at a time, each checked against the shared cases and the unit tests:
   - closure choice 9 removed (``close`` lists no ``hash_mismatch`` entry): draft 6's closure;
   - packet choice 11 removed (``blocks`` is the resolver's blocking classes only);
   - the receiver's pinned-reference condition for such an entry disabled;
   - a receiver that does not know the reason (``hash_mismatch`` missing from ``REASON_WORDS``).
3. How often the gap occurs on the seeded workspaces of the three property tests in
   ``tests/test_packet02.py`` (the same draws): packets with a ``hash_mismatch`` entry, and what
   each such reference reads as in the same packet without its entry (draft 6's packet before its
   guard): ``resolved`` is the misreading of drafts 4 and 5, which draft 6 refused to build.

    python3 -m research.experiments.exp_0029_mutations

Deterministic; no model calls; writes nothing.
"""

from __future__ import annotations

import inspect
import json
import random
from collections import Counter

from research.experiments import exp_0027_packet_conformance as x
from research.experiments.exp_0028_mutations import digest_only_load, disabled, hand_mismatches, unit_failures
from tbs import closure, packet02
from tbs.concept import RELATION_TYPES
from tbs.resolver import BLOCKING, qualified

NEW = ("pin-mismatch-entry-dropped-rehashed", "pin-mismatch-entry-given-a-settings-reason-rehashed",
       "pin-mismatch-entry-on-an-unpinned-reference-rehashed", "pin-mismatch-entry-on-a-carried-target-rehashed")
UNITS = ["tests.test_closure", "tests.test_packet02", "tests.test_packet_conformance"]


def why_rejected(data: dict) -> None:
    by_name = {c["name"]: c for c in data["cases"]}
    for edit in data["rejects"]:
        if edit["name"] not in NEW:
            continue
        case = by_name[edit["base"]]
        doc, pkgs = x.build_case(case)
        out = x.edited(doc, edit)
        text = json.dumps(out, indent=2, ensure_ascii=False) + "\n"
        given = x.edit_packages(edit, case, pkgs)
        try:
            packet02.load(text, given)
            why = "LOADED"
        except packet02.PacketError as e:
            why = str(e).splitlines()[0][:150]
        try:
            digest_only_load(text, given)
            digest_only = "accepts"
        except packet02.PacketError:
            digest_only = "rejects"
        print(f"{edit['name']}: digest-only receiver {digest_only}; reference: {why}")


def without_choice_9(*args, **kw):
    cl = REAL_CLOSE(*args, **kw)
    cl.left_out = [e for e in cl.left_out if e.reason != closure.HASH_MISMATCH]
    return cl


REAL_CLOSE = closure.close


def planted(data: dict) -> None:
    import tests.test_packet02 as tp
    print("no fault: shared cases", len(hand_mismatches(data)), "mismatches; unit", unit_failures(UNITS))
    packet02.close = without_choice_9
    try:
        bad = hand_mismatches(data)
        print(f"closure choice 9 removed: shared cases {len(bad)} mismatches; first: {bad[:2]}")
        print("  unit", unit_failures(UNITS))
    finally:
        packet02.close = REAL_CLOSE
    real_blocks = packet02.blocks
    packet02.blocks = lambda e: e["class"] in BLOCKING
    try:
        bad = hand_mismatches(data)
        print(f"packet choice 11 removed: shared cases {len(bad)} mismatches; first: {bad[:2]}")
        print("  unit", unit_failures(UNITS))
    finally:
        packet02.blocks = real_blocks
    real_verify = packet02.verify_closure
    packet02.verify_closure = disabled("                    if pin is None or not pin.digest or pin.package:")
    try:
        bad = hand_mismatches(data)
        print(f"the pinned-reference condition disabled: shared cases {len(bad)} mismatches; first: {bad[:2]}")
    finally:
        packet02.verify_closure = real_verify
    # Added after session 32's review: a receiver that accepts the entry only where the settings
    # would follow the reference (the case under follow [] is for this).
    src = inspect.getsource(real_verify)
    line = "                if entries[triple] == HASH_MISMATCH:      # choice 12: a pinned reference, any settings"
    if src.count(line) != 1:
        raise SystemExit("line not found once")
    ns = dict(packet02.__dict__)
    exec(compile(src.replace(line, "                if entries[triple] == HASH_MISMATCH and followed and not at_limit:"),
                 "verify_closure (planted)", "exec"), ns)
    packet02.verify_closure = ns["verify_closure"]
    try:
        bad = hand_mismatches(data)
        print(f"the entry accepted only on a followed reference: shared cases {len(bad)} mismatches; first: {bad[:2]}")
    finally:
        packet02.verify_closure = real_verify
    words = packet02.REASON_WORDS.pop(closure.HASH_MISMATCH)
    try:
        bad = hand_mismatches(data)
        print(f"a receiver that does not know the reason: shared cases {len(bad)} mismatches; first: {bad[:2]}")
    finally:
        packet02.REASON_WORDS[closure.HASH_MISMATCH] = words
    del tp


def draws(kind: str, rng: random.Random, unit, keys):
    """The option draws of the three property tests, in their order (tests/test_packet02.py)."""
    if kind == "generated":
        prim = rng.sample(keys, rng.randint(0, min(3, len(keys))))
        mode = rng.choice((packet02.SELF_CONTAINED, packet02.PINNED))
        opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(0, 4))),
                "text_refs": rng.random() < 0.5, "depth": rng.choice((None, 0, 1, 2))}
        return "intent", prim, mode, opts
    if kind == "budgets":
        prim = rng.sample(keys, rng.randint(1, min(3, len(keys))))
        mode = rng.choice((packet02.SELF_CONTAINED, packet02.PINNED))
        budget = rng.choice(("concepts", "chars", "both"))
        opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(1, 4))),
                "text_refs": rng.random() < 0.7, "depth": rng.choice((None, None, 1, 2)),
                "max_concepts": rng.randint(0, 5) if budget != "chars" else None,
                "max_chars": rng.randint(0, 600) if budget != "concepts" else None}
        return "intent", prim, mode, opts
    pool = [qualified(k) for k in keys] + [k[1] for k in keys] + ["ghost"]
    pool += [f"{n}:{qualified(k)}" for n, p in unit.imports.items() for k in p.keys()]
    named = rng.sample(pool, rng.randint(1, min(4, len(pool))))
    prim = rng.sample(keys, rng.randint(0, min(2, len(keys))))
    mode = rng.choice((packet02.SELF_CONTAINED, packet02.PINNED))
    opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(1, 4))),
            "text_refs": rng.random() < 0.7, "depth": rng.choice((None, 1, 2)),
            "max_concepts": rng.choice((None, None, rng.randint(0, 4))),
            "max_chars": rng.choice((None, None, rng.randint(0, 500)))}
    return ", ".join(f"[[{t}]]" for t in named), prim, mode, opts


def after_build(kind: str, rng: random.Random, doc: dict) -> None:
    """What the property tests draw after building: ``test_generated`` shuffles the concepts once.
    (The first version of this script left this out, so for that test its draws matched only for
    seed 0; session 32's review found it.)"""
    if kind == "generated":
        rng.sample(doc["concepts"], len(doc["concepts"]))


def rates() -> None:
    from tests.test_packet02 import GeneratedParity
    for kind, seed0 in (("generated", 4302), ("budgets", 4310), ("intent references", 4318)):
        rng, out, misread_seeds = random.Random(seed0), Counter(), []
        for seed in range(300):
            unit, pkgs = GeneratedParity.workspace(seed)
            named, prim, mode, opts = draws(kind, rng, unit, unit.keys())
            intent = f"intent {seed}" if named == "intent" else f"intent {seed}: {named}"
            doc = packet02.build(unit, intent, prim, packages=pkgs, mode=mode, **opts)
            after_build(kind, rng, doc)
            out["packets"] += 1
            mism = [e for e in doc["closure"]["left_out"] if e["reason"] == closure.HASH_MISMATCH]
            if not mism:
                continue
            out["packets with a hash_mismatch entry"] += 1
            out["hash_mismatch entries"] += len(mism)
            rest = [e for e in doc["closure"]["left_out"] if e["reason"] != closure.HASH_MISMATCH]
            old = packet02.packet_resolution(packet02.packet_unit(doc, pkgs), rest, doc["intent"])
            keyed = {(e["from"], e["via"], e["target"]): e for e in old if e["from"]}
            misread = 0
            for m in mism:
                cls = keyed[(m["from"], m["via"], m["target"])]["class"]
                out[f"without the entry: {cls}"] += 1
                misread += cls == "resolved"
            if misread:
                out["packets drafts 4-5 misread, draft 6 refused"] += 1
                misread_seeds.append(seed)
        print(f"{kind}: {json.dumps(dict(out))}; seeds misread: {misread_seeds}")


def main() -> None:
    data = json.loads(x.CASES.read_text(encoding="utf-8"))
    print("== 1. session 32's shared rejects")
    why_rejected(data)
    print("== 2. planted faults")
    planted(data)
    print("== 3. the gap on the property tests' workspaces")
    rates()


if __name__ == "__main__":
    main()
