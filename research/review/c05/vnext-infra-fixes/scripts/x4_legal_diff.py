"""Random legal SFSs (seeded): print one identity outcome per set. Run from a tree root; diff two trees."""
import random, sys
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from research.benchmarks import vnext_harness as H
from tests.test_selected_fact_set import fact, CONTEXT, example
rng = random.Random(9)
POOL = list("abcXYZ019 #-*`·>|_~!?.()'\"") + [chr(c) for c in (0xA0, 0x3000, 0x301, 0x903, 0x488, 0x1F600, 0x5D0, 0x627, 0x4E00, 0xE9)]
def text(n=12):
    while True:
        t = "".join(rng.choice(POOL) for _ in range(rng.randrange(1, n))).strip()
        if t and not S.text_problem(t):
            return t
ROLES = ["essential", "background", "dependency", "constraint", "inference", "missing"]
STAT = ["current", "historical", "rejected", "superseded", "hypothetical"]
n_valid = 0; lines = []
for i in range(3000):
    facts = [fact("base", "Base " + text(), source=[{"document": "d.md", "span": "x"}])]
    for j in range(rng.randrange(1, 14)):
        role = rng.choice(ROLES)
        key = "" if rng.random() < 0.4 else text(8).replace(",", "").replace(":", "") or "k"
        if key and S.text_problem(key): key = ""
        st = "unknown" if role == "missing" else rng.choice(STAT)
        if st == "current" and key: key = key + f" {i}-{j}"
        stmt = text(30) if rng.random() < 0.7 else rng.choice(["### x `f9` · term", "- status: Current", "- role: essential", "## Concepts", "# TBS Packet: y", "- [f1] q?", "- certainty: uncertain"])
        f = fact(f"f-{j}", stmt, key, status=st, role=role,
                 source=[] if role in ("missing", "inference") else [{"document": "d.md", "span": "x"}],
                 derived_from=["base"] if role == "inference" else None,
                 uncertain=(role == "inference" and rng.random() < 0.5),
                 question=text(20) if role == "missing" else "")
        facts.append(f)
    sfs = {"schema": "tbs.sfs/0.1", "task_id": "t01", "intent": text(20), "facts": facts}
    if S.problems(sfs):
        lines.append(f"{i} invalid"); continue
    n_valid += 1
    prose = S.render_prose(sfs); doc, md = S.render_packet(sfs)
    from tbs import packet02
    out = S.identity(sfs, prose, packet02.to_json(doc), md)
    lines.append(f"{i} {out['outcome']} {'|'.join(p[:60] for p in out['problems'][:2])}")
print("\n".join(lines))
print(f"# valid sets: {n_valid}; PASS {sum(' PASS' in l for l in lines)}; FAIL {sum(' FAIL' in l for l in lines)}")
ctx = {**CONTEXT, "sub/a b.md": "y", "日本語.md": "z", "x[1].md": "w", "caf" + chr(0x65) + chr(0x301) + ".md": "v"}
try:
    r = H.assemble("t01", ctx, example(), intent="Ship the fix."); print("# legal ids assembled, documents", r["documents"])
except Exception as e:
    print("# legal ids refused:", type(e).__name__, e)
