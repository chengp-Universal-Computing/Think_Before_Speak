"""Reviewer script 3: byte identity 0.3 vs 0.2 on measured packets, and every difference explained by
an escape. Usage: python3 -I r3_identity.py <tree>"""
import hashlib
import re
import sys
import unicodedata
from collections import Counter

sys.path.insert(0, sys.argv[1])

from tbs.candidates import render02_values_0_2 as v02           # noqa: E402
from tbs.candidates import render02_values_0_3 as v03           # noqa: E402
from research.experiments import exp_0046_fidelity as fid       # noqa: E402

ESC = {"Cc", "Cf", "Zl", "Zp", "Cs"}
PAT = re.compile(r"\\\\|\\u(d[89ab][0-9a-f]{2})\\u(d[c-f][0-9a-f]{2})|\\u([0-9a-f]{4})")


def unescape(line):
    """Undo 0.3's escapes of escaped-category characters only (keep \\\\ and every other escape)."""
    def sub(m):
        if m.group(0) == "\\\\":
            return m.group(0)
        if m.group(1):
            hi, lo = int(m.group(1), 16), int(m.group(2), 16)
            ch = chr(0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00))
        else:
            ch = chr(int(m.group(3), 16))
        return ch if unicodedata.category(ch) in ESC and ord(ch) >= 0x20 else m.group(0)   # json.dumps escapes U+0000-U+001F itself
    return PAT.sub(sub, line)


def explain(t2, t3):
    """0.2's text from 0.3's: unescape each line that changed under unescape, then apply 0.2's item 8."""
    out = []
    for ln in t3.split("\n")[:-1]:
        u = unescape(ln)
        out += [ln] if u == ln else v02.text_lines([u])
    return "\n".join(out) + "\n" == t2


def compare(named):
    c = Counter()
    for name, doc, pk in named:
        t2 = v02.render_values(doc, pk) if pk else v02.render_values(doc)
        t3 = v03.render_values(doc, pk) if pk else v03.render_values(doc)
        c["packets"] += 1
        if t2 == t3:
            c["identical"] += 1
            continue
        c["differ"] += 1
        c["differ_explained_by_escapes"] += explain(t2, t3)
        if not explain(t2, t3):
            print("  UNEXPLAINED", name, ascii(t2)[:200], ascii(t3)[:200])
    return dict(c)


def e39():
    from research.experiments import exp_0039_renderings as e
    return [(f"{s}:{t['id']}:{arm}", doc, None) for s in e.SETS for t, arm, doc in e.packets(s)]


def e42():
    from research.experiments import exp_0034 as e34
    from research.experiments import exp_0042 as e
    tasks = e.load_tasks()
    senders, _ = e34.load_material(e.E34_OUT, tasks)
    return [(f"{t['id']}:{arm}", doc, None) for t in tasks for arm, doc in e.packets(t, senders.get(t["id"])).items()]


p39, p42 = e39(), e42()
h = hashlib.sha256()
for _n, d, _p in p39:
    h.update(v03.render_values(d).encode("utf-8"))
print("EXP-0039/0040 62:", compare(p39), "sha256(0.3 texts)", h.hexdigest()[:16])
h = hashlib.sha256()
for _n, d, _p in p39:
    h.update(v02.render_values(d).encode("utf-8"))
print("                  sha256(0.2 texts)", h.hexdigest()[:16])
print("EXP-0042:", compare(p42), "arms", Counter(n.split(":")[1] for n, _d, _p in p42))
cases = [c for c in (fid.seeded_case(s) for s in fid.SEEDS) if c is not None]
print("EXP-0046 seeded:", len(cases), compare((c.name, c.doc, c.packages) for c in cases))
diff_tags = Counter()
for c in cases:
    t2 = v02.render_values(c.doc, c.packages) if c.packages else v02.render_values(c.doc)
    t3 = v03.render_values(c.doc, c.packages) if c.packages else v03.render_values(c.doc)
    if t2 != t3:
        diff_tags[fid.ingredient_of(int(c.name.split()[-1])) if c.name.split()[-1].isdigit() else c.name] += 1
print("  differing seeded cases by ingredient:", dict(diff_tags))
rev = fid.rev0006_cases()
print("REV-0006 cases:", len(rev), compare((c.name, c.doc, c.packages) for c in rev))

# P1 and P2 independently tallied with EXP-0046's frozen check_case, for 0.2 and 0.3
keeps = fid.kept_fields()["renderings"]["values_0_2"]["keeps"]
for label, fn in (("0.2", v02.render_values), ("0.3", v03.render_values)):
    t = Counter()
    by = Counter()
    for c in cases:
        row = fid.check_case(c, "values_0_2", fn, keeps)
        if "fault" in row:
            t["fault"] += 1
            continue
        h1, h2 = fid.holds(row)
        t["p1_hold"] += h1
        t["p2_hold"] += bool(h2)
        if not h1:
            by[fid.ingredient_of(int(c.name.split()[-1])) if c.name.split()[-1].isdigit() else c.name] += 1
    print(f"P1/P2 on {label}:", dict(t), "P1 fails by ingredient:", dict(by))
