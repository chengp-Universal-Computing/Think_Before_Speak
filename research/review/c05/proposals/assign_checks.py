"""Reviewer checks of the preregistration's §7 claims against vnext_harness (run in a scratch copy).

Usage: cd <scratch copy root> && python3 -B /path/assign_checks.py
"""
import collections
import sys

sys.path.insert(0, ".")
from research.benchmarks import vnext_harness as vh  # noqa: E402

tasks = [f"t{i:02d}" for i in range(1, 61)]
for arms in (["A", "B", "C", "D"], ["A", "B", "C", "D", "E"]):
    rec = vh.assignment(tasks, arms, "reviewer-seed-1")
    rows = rec["assignment"]
    k = len(arms)
    slot = {a: [0] * k for a in arms}
    adj = collections.Counter()
    for r in rows:
        order = r["order"]
        for j, a in enumerate(order):
            slot[a][j] += 1
        for x, y in zip(order, order[1:]):
            adj[(x, y)] += 1
    print("arms", arms, "algorithm", rec["algorithm"])
    print("  slot counts", slot)
    print("  ordered-pair adjacency counts: distinct values", sorted(set(adj.values())),
          "pairs", len(adj), "of", k * (k - 1))
    print("  verify_assignment problems:", vh.verify_assignment(rec, expected_hash=rec["hash"]))
    if k == 5:
        # Drop E (C*) from each 5-arm row and count the slots of the remaining 4 arms.
        slot4 = {a: [0] * 4 for a in arms[:4]}
        for r in rows:
            order = [a for a in r["order"] if a != "E"]
            for j, a in enumerate(order):
                slot4[a][j] += 1
        print("  5-arm rows with E removed, slot counts:", slot4)

# The proposal's claimed refusal of T1 and the error message.
try:
    vh.assignment(["T1", "T2"], ["A", "B"], "s")
    print("T1 accepted (unexpected)")
except ValueError as e:
    print("T1 refused:", e)
# Seed pattern bounds.
for seed in ("a" * 64, "a" * 65, "", "ok.seed_-1", "bad seed"):
    try:
        vh.assignment(["t01", "t02"], ["A", "B"], seed)
        print(f"seed len {len(seed)} {seed[:12]!r}: accepted")
    except ValueError as e:
        print(f"seed len {len(seed)} {seed[:12]!r}: refused ({e})")
# Arm id E for C* accepted; a non-capital/non-slug refused.
for arms in (["A", "B", "C", "D", "E"], ["A", "B", "C", "D", "C*"]):
    try:
        vh.assignment(["t01", "t02"], arms, "s")
        print("arms", arms, "accepted")
    except ValueError as e:
        print("arms", arms, "refused:", e)
import inspect  # noqa: E402
print("assemble signature:", inspect.signature(vh.assemble))
print("verify_assignment signature:", inspect.signature(vh.verify_assignment))
print("verify_manifest signature:", inspect.signature(vh.verify_manifest))
print("assignment signature:", inspect.signature(vh.assignment))
from research.benchmarks import selected_fact_set as sfs  # noqa: E402
for name in ("problems", "span_problems", "verify", "sfs_digest", "identity", "render_prose",
             "render_packet"):
    print(name, "exists:", callable(getattr(sfs, name, None)))
print("SFS schema constants:", [ (n, getattr(sfs, n)) for n in dir(sfs) if n.endswith("SCHEMA")])
print("render_full_context exists:", callable(getattr(vh, "render_full_context", None)))
print("measure('a b  c'):", vh.measure("a b  c"))
