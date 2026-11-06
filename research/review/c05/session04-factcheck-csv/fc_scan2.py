import os, re, json, glob
C = "/tmp/claude-501/fc_csv_clean"
W = "/Users/user/Think_Before_Speak"

def lines(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read().split("\n")

def show(p, a, b, width=400):
    L = lines(p)
    for n in range(a, b + 1):
        if n - 1 < len(L):
            print("  %d: %s" % (n, L[n - 1][:width]))

print("== RIR line 27 (H5) full, and header rows")
L = lines(os.path.join(W, "reports/RESEARCH_INTEGRITY_RECONCILIATION.md"))
print("  27:", L[26][:1200])
for i, l in enumerate(L[:30]):
    if l.startswith("|") and ("---" in l or "Id" in l or "id" in l[:6]):
        print("  %d: %s" % (i + 1, l[:300]))

print("== REV-0008 record: F1, F2")
rec = os.path.join(C, "research/review/records/REV-0008.json")
txt = open(rec, encoding="utf-8").read()
try:
    d = json.loads(txt)
    def walk(o, path=""):
        if isinstance(o, dict):
            if any(str(o.get(k, "")) in ("F1", "F2") for k in ("id", "finding", "fid")):
                print("  ", json.dumps(o)[:900])
                return
            for k, v in o.items():
                walk(v, path + "/" + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + "/" + str(i))
    walk(d)
except Exception as e:
    print("  json error", e)
    for m in re.finditer(r"F[12]\b.{0,300}", txt):
        print("   ", m.group(0)[:300])

print("== EXP-0024 1525-1540")
show(os.path.join(C, "research/experiments/EXP-0024-cross-context-preregistration.md"), 1527, 1538, 330)

print("== taskbook 23-52 numbered items, and D-01 57-87")
tb = os.path.join(C, "docs/directives/v3.1-cycle05.md")
TL = lines(tb)
for n in range(23, 88):
    l = TL[n - 1]
    if l.strip():
        print("  %d: %s" % (n, l[:200]))

print("== objective mentions in taskbook")
for i, l in enumerate(TL):
    if re.search(r"[Oo]bjective", l):
        print("  %d: %s" % (i + 1, l[:200]))

print("== packet02 renderings")
P = lines(os.path.join(C, "tbs/packet02.py"))
for i, l in enumerate(P):
    if re.match(r"def ", l) or re.search(r"compact|values.only|values02|values_02", l):
        print("  %d: %s" % (i + 1, l[:160]))
print("== tbs/*.py list")
print("  ", sorted(os.path.basename(p) for p in glob.glob(os.path.join(C, "tbs/*.py"))))
print("  candidates:", sorted(os.path.basename(p) for p in glob.glob(os.path.join(C, "tbs/candidates/*.py"))))

print("== AUDIT-0001 40-50")
show(os.path.join(C, "research/candidates/AUDIT-0001-linker-v2.md"), 38, 50, 260)

print("== proposal mentions of AUDIT-0002 / REV-0008 / objective")
PL = lines(os.path.join(W, "research/proposals/CONTEXT_SELECTION_VNEXT.md"))
for i, l in enumerate(PL):
    if re.search(r"AUDIT-0002|objective|REV-0008", l):
        print("  %d: %s" % (i + 1, l[:200]))
