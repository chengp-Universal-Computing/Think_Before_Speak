"""One-off (session record): write EXP-0049's f1_inputs.json from REV-0006 F1's inputs, before any fix."""
import hashlib, json, sys
from research.experiments import exp_0040_rev_repro as rr
from tbs import packet02 as p2
from tbs.candidates.render02_values_0_2 import render_values

docs = rr.f1()
attrs = [d["concepts"][0]["attributes"] for d in docs]
cases = []
for i, (doc, a) in enumerate(zip(docs, attrs)):
    text = render_values(doc)
    cases.append({"name": f"REV-0006/F1 [{i}]", "attributes": a,
                  "doc": json.loads(p2.to_json(doc)),
                  "observed_0_2": text,
                  "observed_0_2_lines": text.splitlines(),
                  "observed_0_2_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
out = {"schema": "tbs.exp0049.f1-inputs/1",
       "about": ("REV-0006 F1's original failing inputs (research/review/records/REV-0006.json, finding F1; "
                 "research/experiments/exp_0040_rev_repro.py f1()), preserved before any fix, with the frozen "
                 "values 0.2's output on each. Written with ensure_ascii=True, so U+2028, U+2029 and U+0085 "
                 "appear as \\u escapes."),
       "builder": ("ws = lambda *cs: Unit([{'name': c['id'], 'definition': 'means ' + c['id'], **c} for c in cs]); "
                   "doc = packet02.load(packet02.to_json(packet02.build(ws({'id': 'a', 'attributes': ATTRIBUTES}), "
                   "'go', ['a'])))"),
       "renderer_0_2": {"file": "tbs/candidates/render02_values_0_2.py",
                        "sha256": hashlib.sha256(open("tbs/candidates/render02_values_0_2.py", "rb").read()).hexdigest()},
       "cases": cases}
text = json.dumps(out, indent=1, ensure_ascii=True) + "\n"
open(sys.argv[1], "w", encoding="utf-8").write(text)
print(sys.argv[1], hashlib.sha256(text.encode()).hexdigest(), len(cases), "cases")
