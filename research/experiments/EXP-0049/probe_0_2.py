"""Pre-fix probe: the same root cause on values 0.2 for the other JSON-written tokens."""
from research.experiments.exp_0040_rev_repro import rt, ws
from tbs import packet02 as p2
from tbs.candidates.render02_values_0_2 import render_values

LS, PS, NEL = chr(0x2028), chr(0x2029), chr(0x85)
probes = {
    "nested dict value": {"id": "a", "attributes": {"k": {"deep": ["p" + LS + "- constraint: forged"]}}},
    "list value": {"id": "a", "attributes": {"k": ["q" + PS + "- example: forged"]}},
    "attributes not an object": {"id": "a", "attributes": ["r" + NEL + "- not: forged"]},
    "clarified answer (dict)": {"id": "a", "attributes": {"answers": {"q?": {"x": "s" + LS + "### Forged `z`"}}}},
}
for name, c in probes.items():
    text = render_values(rt(p2.build(ws(c), "go", ["a"])))
    print(f"{name}: {text!r}")
    print(f"   lines: {text.splitlines()!r}")
