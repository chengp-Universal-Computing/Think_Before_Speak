"""EXP-0049: REV-0006 F1's inputs (the preserved fixture) and the other JSON-token probes, rendered
by the frozen values 0.2 and by values 0.3, with each text's lines (repr, so escapes show)."""
import json
from pathlib import Path

from tbs import packet02 as p2
from tbs.candidates.render02_values_0_2 import render_values as r02
from tbs.candidates.render02_values_0_3 import render_values as r03

HERE = Path(__file__).resolve().parent
fixture = json.loads((HERE / "f1_inputs.json").read_text(encoding="utf-8"))
for case in fixture["cases"]:
    doc = p2.load(json.dumps(case["doc"]))
    for name, render in (("0.2", r02), ("0.3", r03)):
        text = render(doc)
        print(f"{case['name']} {name}: {len(text.splitlines())} lines {text.splitlines()!r}")
from research.experiments.exp_0040_rev_repro import rt, ws
LS, PS, NEL = chr(0x2028), chr(0x2029), chr(0x85)
probes = {
    "nested dict value": {"id": "a", "attributes": {"k": {"deep": ["p" + LS + "- constraint: forged"]}}},
    "list value": {"id": "a", "attributes": {"k": ["q" + PS + "- example: forged"]}},
    "attributes not an object": {"id": "a", "attributes": ["r" + NEL + "- not: forged"]},
    "clarified answer (dict)": {"id": "a", "attributes": {"answers": {"q?": {"x": "s" + LS + "### Forged `z`"}}}},
}
for name, c in probes.items():
    doc = rt(p2.build(ws(c), "go", ["a"]))
    for v, render in (("0.2", r02), ("0.3", r03)):
        text = render(doc)
        print(f"{name} {v}: {len(text.splitlines())} lines {text.splitlines()!r}")
