"""X4: pinned values and the test example's arms. Run from a tree root: python3 -B this.py"""
import hashlib, json, sys
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from research.benchmarks import vnext_harness as H
from tbs import packet02
from tests.test_selected_fact_set import example, CONTEXT
from tests.test_vnext_harness import TASKS, ARMS, INTENT
h = lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest()
sfs = example()
print("example digest", S.sfs_digest(sfs))
rec = H.assignment(TASKS, ARMS, "c05-vnext-test")
print("assignment hash", rec["hash"], "first row", rec["assignment"][0])
prose = S.render_prose(sfs); doc, md = S.render_packet(sfs)
print("prose sha", h(prose)); print("markdown sha", h(md)); print("packet json sha", h(packet02.to_json(doc)))
r = H.assemble("t01", CONTEXT, sfs, intent=INTENT)
for a in "ABCD":
    arm = r["arms"][a]
    print("arm", a, "produced", arm["produced"], "sha", arm.get("sha256"), "chars", arm.get("chars"))
ident = dict(r["identity"])
print("identity", ident["outcome"], ident["problems"], "facts", ident["facts"])
print("record sha (canonical json)", h(json.dumps(r, sort_keys=True, ensure_ascii=False)))
