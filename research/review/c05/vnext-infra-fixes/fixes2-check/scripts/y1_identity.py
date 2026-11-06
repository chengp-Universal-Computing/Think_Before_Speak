"""Y1b: every non-canonical markdown that parse_markdown reads without a layout problem must still FAIL identity."""
import random, sys
sys.path.insert(0, sys.argv[1])
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, arms
sfs = example(); p, j, md = arms(sfs); doc, _ = S.render_packet(sfs)
rnd = random.Random(9)
lines = md.split("\n")
pool = lines + ["", "- [f1] x", "- [f2] y", "- [f" + "9" * 5000 + "] z", "## Clarify before acting", "## Concepts",
                "### fact 1 `f1` · term", "- role: essential", "- status: Current", "- certainty: uncertain", "\ud800", "# TBS Packet: x"]
noprob = passed = 0
for _ in range(20000):
    L = list(lines)
    for _k in range(rnd.randint(1, 4)):
        op = rnd.randrange(4); k = rnd.randrange(len(L) + 1)
        if op == 0 and L: del L[min(k, len(L) - 1)]
        elif op == 1: L.insert(k, rnd.choice(pool))
        elif op == 2 and L:
            k = min(k, len(L) - 1); s = L[k]
            if s: c = rnd.randrange(len(s)); L[k] = s[:c] + rnd.choice("f1 `·[]-*#\n9") + s[c + 1:]
        elif op == 3 and len(L) > 1:
            a, b = rnd.randrange(len(L)), rnd.randrange(len(L)); L[a], L[b] = L[b], L[a]
    t = "\n".join(L)
    if t == md: continue
    if not S.parse_markdown(t, doc["hash"])[2]:
        noprob += 1
        if S.identity(sfs, p, j, t)["outcome"] == "PASS": passed += 1
print(f"non-canonical texts read without a layout problem {noprob}; of them identity PASS {passed}")
cl0 = md.index("## Clarify before acting\n") + len("## Clarify before acting\n"); cl1 = md.index("\n\n## Concepts")
for body in ["- [f1] Q?", "- [f1] Q?\n" + md[cl0:cl1]]:
    t = md[:cl0] + body + md[cl1:]
    r = S.identity(sfs, p, j, t)
    print("clarify", repr(body[:20]), "identity", r["outcome"], r["problems"][:2])
