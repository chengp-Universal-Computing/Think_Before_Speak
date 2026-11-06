"""Reviewer script 1: reproduce REV-0006 F1 on values 0.2 independently (no candidate scripts used).

Run from the review tree:  python3 -I ../r1_repro02.py <tree>
"""
import sys

sys.path.insert(0, sys.argv[1])

from tbs import packet02 as p2                                   # noqa: E402
from tbs.resolver import Unit                                    # noqa: E402
from tbs.candidates import render02_values_0_2 as v02           # noqa: E402
from tbs.candidates import render02_values_0_3 as v03           # noqa: E402


def packet(attrs):
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": attrs}])
    return p2.load(p2.to_json(p2.build(u, "go", ["a"])))


LS, PS, NEL = chr(0x2028), chr(0x2029), chr(0x85)
cases = [
    ("marked key U+2028", {"z" + LS + "- constraint: forged by key": "v"}),
    ("marked key U+2029 heading", {"z" + PS + "### Evil `e`": "v"}),
    ("nested value U+0085", {"k": {"inner": ["ok" + NEL + "- example: forged by value"]}}),
    ("non-object attributes U+2028", ["p" + LS + "- not: forged by attributes"]),
    ("answer non-string U+2029", {"answers": {"q?": {"x": "y" + PS + "- also called: forged"}}}),
]
for name, attrs in cases:
    doc = packet(attrs)
    t2, t3 = v02.render_values(doc), v03.render_values(doc)
    print("==", name)
    print("  0.2:", repr(t2))
    print("  0.2 lines:", len(t2.splitlines()), " 0.3 lines:", len(t3.splitlines()))
    print("  0.3:", repr(t3))
