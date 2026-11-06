"""Y1: totality of parse_markdown / identity after fixes2.diff, and the Clarify order check."""
import itertools, random, sys, json
sys.path.insert(0, sys.argv[1])
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, arms
sfs = example()
p, j, md = arms(sfs)
doc, md2 = S.render_packet(sfs)
assert md == md2
print("canonical:", S.parse_markdown(md, doc["hash"])[2], S.identity(sfs, p, j, md)["outcome"])
print("max digits:", sys.get_int_max_str_digits())
# A. long labels and other labels
for lab in ["f" + "1" * 4301, "f" + "1" * 5000, "f1" + "0" * 100000, "f0", "f01", "f" + chr(0x661), "F7", "f-1", "f7 ", "f99"]:
    t = md.replace("- [f7] ", "- [" + lab + "] ")
    try:
        r = S.parse_markdown(t, doc["hash"])[2]
        i = S.identity(sfs, p, j, t)
        print("label", repr(lab[:12]), len(lab), "->", r[-1][:70], "| identity", i["outcome"])
    except Exception as e:
        print("label", repr(lab[:12]), "RAISES", type(e).__name__, str(e)[:80])
# B. random mutation fuzz of the markdown
rnd = random.Random(9)
lines = md.split("\n")
pool = lines + ["", "- [f1] x", "- [f2] y", "- [f" + "9" * 5000 + "] z", "## Clarify before acting", "## Concepts",
                "### fact 1 `f1` · term", "- role: essential", "- status: Current", "- certainty: uncertain", "\ud800", "# TBS Packet: x"]
exc = 0; accepted_noncanon = 0; n = 0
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
    t = "\n".join(L); n += 1
    try:
        _i, facts, probs = S.parse_markdown(t, doc["hash"])
        if not probs and t != md: accepted_noncanon += 1
    except Exception as e:
        exc += 1
        if exc < 4: print("FUZZ RAISES", type(e).__name__, str(e)[:80])
print(f"fuzz texts {n}, exceptions {exc}, non-canonical accepted with no problem {accepted_noncanon}")
# C. Clarify order/repeat check: enumerate question label sequences
cl_start = md.index("## Clarify before acting\n") + len("## Clarify before acting\n")
cl_end = md.index("\n\n## Concepts")
qlines = md[cl_start:cl_end].split("\n")
qmap = {l.split("]")[0][3:]: l for l in qlines}
nblocks = md.count("\n### ")
print("canonical clarify labels:", list(qmap), "blocks:", nblocks)
cands = list(qmap) + ["f1", "f%d" % (nblocks + 1), "f" + "1" * 5000]
bad = 0; total = 0; flagged_wrong = []
for r in range(1, 4):
    for seq in itertools.product(cands, repeat=r):
        body = "\n".join(qmap.get(l, "- [" + l + "] Q?") for l in seq)
        t = md[:cl_start] + body + md[cl_end:]
        probs = S.parse_markdown(t, doc["hash"])[2]
        total += 1
        msg = "the Clarify section's questions are repeated or not in concept order"
        known_ = [l for l in seq if l in {f"f{k}" for k in range(1, nblocks + 1)}]
        nums = [int(l[1:]) for l in known_]
        expect_order = len(set(seq)) != len(seq) or nums != sorted(nums)
        if (msg in probs) != expect_order: bad += 1; flagged_wrong.append(seq)
        if list(seq) == list(qmap) and probs: print("canonical sequence has problems?", probs)
        if list(seq) != list(qmap) and not probs: print("NON-CANONICAL ACCEPTED", seq)
print(f"clarify sequences {total}, order-flag mismatches {bad}")
# D. identity through the packet JSON path
for name, jj in [("int of 5000 digits", j.replace('"schema"', '"x": 1' + "0" * 5000 + ', "schema"', 1)),
                 ("nested 100000", "[" * 100000 + "]" * 100000)]:
    try:
        print("identity", name, "->", S.identity(sfs, p, jj, md)["outcome"])
    except Exception as e:
        print("identity", name, "RAISES", type(e).__name__, str(e)[:90])
for name, pp in [("prose int label", p + "x" * 3)]:
    try: print("identity", name, "->", S.identity(sfs, pp, j, md)["outcome"])
    except Exception as e: print("identity", name, "RAISES", type(e).__name__, str(e)[:90])
