"""Reviewer script (values-0.3-followup): the character cost of 0.3's escapes on the packets where
0.3 differs from 0.2 (EXP-0046's 810 seeded packets). EXP-0049 section 5 remeasured compression
only on EXP-0039's 62 packets, where 0.3 is byte-identical to 0.2.

Usage: cd <archive of a6f6d64> && python3 <this file> <archive path>
Prints counts only. Deterministic; no model calls.
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
from research.experiments import exp_0046_fidelity as f  # noqa: E402
from research.experiments import exp_0049_values03 as drv  # noqa: E402

cases = [c for c in (f.seeded_case(s) for s in f.SEEDS) if c is not None]
n = same = 0
c02 = c03 = 0
d02 = d03 = 0
nd = 0
for c in cases:
    a, b = drv.render_pair(c.doc, c.packages)
    n += 1
    c02 += len(a)
    c03 += len(b)
    if a == b:
        same += 1
    else:
        nd += 1
        d02 += len(a)
        d03 += len(b)
print("seeded packets", n, "identical", same, "differ", nd)
print("all seeded: chars 0.2", c02, "0.3", c03, "ratio 0.3/0.2", round(c03 / c02, 4))
print("differing only: chars 0.2", d02, "0.3", d03, "added", d03 - d02, "ratio 0.3/0.2", round(d03 / d02, 4))
