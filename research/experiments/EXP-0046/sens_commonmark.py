"""Sensitivity of EXP-0046's P2 to R1: a reader that breaks lines only at \\n, \\r\\n and \\r (CommonMark).

Every other str.splitlines boundary is replaced by U+E000 (private use: not whitespace, not a line
boundary) before the module's own reader runs, so the structure seen is CommonMark's. The module is
not changed. Runner session 61 (2026-11-04); EXP-0046 section 4, item 2.

    python3 research/experiments/EXP-0046/sens_commonmark.py
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from research.experiments import exp_0046_fidelity as f

OTHER = [chr(c) for c in (0x0B, 0x0C, 0x1C, 0x1D, 0x1E, 0x85, 0x2028, 0x2029)]
strict_read = f.read


def cm_read(text, *args):
    for ch in OTHER:
        text = text.replace(ch, chr(0xE000))
    return strict_read(text, *args)


render = f.renderers()
kept = f.kept_fields()["renderings"]
cases = [c for c in (f.seeded_case(s) for s in f.SEEDS) if c is not None]
for label, reader in (("strict R1", strict_read), ("CommonMark lines", cm_read)):
    f.read = reader
    for name in ("markdown", "values_0_1", "values_0_2"):
        fails = Counter()
        for c in cases:
            ing = [t for t in c.tags if t in f.INGREDIENTS][0]
            if ing not in ("separator_line", "separator_key", "separator_json"):
                continue
            row = f.check_case(c, name, render[name], kept[name]["keeps"])
            if "fault" in row:
                fails[ing + " fault"] += 1
                continue
            fails[ing + " cases"] += 1
            fails[ing + " P2 fails"] += f.holds(row)[1] is False
        print(label, name, dict(sorted(fails.items())))
f.read = strict_read
