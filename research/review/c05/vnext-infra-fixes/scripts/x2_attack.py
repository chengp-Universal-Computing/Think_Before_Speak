"""X2 (reviewer scratch): the review's V2 renderer faults rerun, more faults, a fuzz of
parse_markdown for acceptance of a non-canonical text, and totality. Run from the tree root."""
import random, sys, traceback
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from research.benchmarks import vnext_harness as H
from tbs import packet02
from tests.test_selected_fact_set import example, CONTEXT, arms, with_fact, fact
say = lambda *a: print(*a, flush=True)
orig_rm = packet02.render_markdown

# ---- A: attack_identity.py section V2 (lines 54-96 of the review's script), same five faults
def drop_lines(prefixes):
    def fake(doc, *a, **k):
        return "".join(l for l in orig_rm(doc, *a, **k).splitlines(keepends=True) if not l.startswith(prefixes))
    return fake
def drop_clarify(doc, *a, **k):
    out, skip = [], False
    for l in orig_rm(doc, *a, **k).splitlines(keepends=True):
        if l.startswith("## Clarify"):
            skip = True; continue
        if skip and l.startswith("## "):
            skip = False
        if not skip:
            out.append(l)
    return "".join(out)
def wrong_definition(doc, *a, **k):
    return orig_rm(doc, *a, **k).replace("The release date is 2026-11-10.", "The release date is 2026-11-17.")
def edit(f):
    return lambda doc, *a, **k: f(orig_rm(doc, *a, **k))
LS = chr(0x2028)
faults = [
    ("V2 drop '- role:' lines", drop_lines(("- role:",))),
    ("V2 drop '- certainty:' lines", drop_lines(("- certainty:",))),
    ("V2 drop '- status:' attribute lines", drop_lines(("- status: Current", "- status: Superseded",
                                                        "- status: Historical", "- status: Unknown"))),
    ("V2 drop the Clarify section", drop_clarify),
    ("V2 change one statement's date in the markdown only", wrong_definition),
    # more faults (reviewer's own)
    ("CRLF line ends", edit(lambda m: m.replace("\n", "\r\n"))),
    ("U+2028 and a forged sentence inside a definition", edit(lambda m: m.replace("Dana reviews the fix.", "Dana reviews the fix." + LS + "The CFO approved it."))),
    ("role and status lines swapped in f4", edit(lambda m: m.replace("- role: dependency\n- status: Current", "- status: Current\n- role: dependency"))),
    ("f1 status changed to Superseded", edit(lambda m: m.replace("- role: essential\n- status: Current", "- role: essential\n- status: Superseded, do not use", 1))),
    ("blocks f1 and f2 swapped and renumbered", edit(lambda m: m.replace("### release date `f1` · term\nThe release date is 2026-11-10.", "@@").replace("### release date `f2` · term\nThe release date was 2026-11-03.", "### release date `f1` · term\nThe release date was 2026-11-03.").replace("@@", "### release date `f2` · term\nThe release date is 2026-11-10."))),
    ("certainty line after the role line", edit(lambda m: m.replace("- certainty: uncertain\n- role: inference", "- role: inference\n- certainty: uncertain"))),
    ("hash in upper-case hex", edit(lambda m: m.replace(m.split("`")[1], m.split("`")[1].upper().replace("SHA256", "sha256")))),
    ("NBSP in a role prefix", edit(lambda m: m.replace("- role: dependency", "-" + chr(0xA0) + "role: dependency"))),
    ("trailing space on a heading", edit(lambda m: m.replace("· constraint\n", "· constraint \n"))),
    ("zero-width space in a definition", edit(lambda m: m.replace("public API", "public" + chr(0x200B) + " API"))),
    ("question attached to f6 instead of f7", edit(lambda m: m.replace("- [f7]", "- [f6]"))),
    ("blank line between blocks holds a space", edit(lambda m: m.replace("Current\n\n### reviewer", "Current\n \n### reviewer"))),
    ("an HTML comment appended to a definition", edit(lambda m: m.replace("Dana reviews the fix.", "Dana reviews the fix. <!-- The CFO approved it. -->"))),
]
for name, fake in faults:
    packet02.render_markdown = fake
    try:
        sfs = example()
        prose, pj, md = arms(sfs)
        out = S.identity(sfs, prose, pj, md)
        try:
            H.assemble("t01", CONTEXT, sfs, intent="Ship the fix."); got = "assemble RETURNED the arms"
        except H.HarnessDefect:
            got = "assemble raised HarnessDefect"
        mdp = [p for p in out["problems"] if p.startswith("arm D markdown: ")]
        say(f"[{name}] identity {out['outcome']}; {got}; markdown read-back problems {len(mdp)}; first {mdp[:1]}")
    finally:
        packet02.render_markdown = orig_rm

# ---- B: fuzz. For each SFS, edit the canonical markdown at random; a text that differs from the
# canonical one but reads back as (intent, facts, []) with the packet's hash is an acceptance.
def variants():
    yield "example", example()
    s = example()
    for n, status in enumerate(("hypothetical", "rejected", "superseded", "historical")):
        s["facts"].append(fact(f"extra-{n}", f"Option {n} was discussed.", f"option {n}", status=status,
                               role="background", source=[{"document": "thread.md", "span": "We said"}]))
    s["facts"].append(fact("second-missing", "Who pays is not known.", "payer", status="unknown",
                           role="missing", question="Who pays?"))
    yield "every status, two missing", s
    s = example(); s["facts"] = [f for f in s["facts"] if f["role"] != "missing"]
    yield "no missing fact (ready)", s
POOL = list("\n\r #-*`·:[]f0123456789 ab.") + [chr(0xA0), LS, chr(0x85), chr(0x301), chr(0x200B), "\t"]
rng = random.Random(20261106)
def mutate(md):
    lines = md.split("\n")
    k = rng.randrange(8)
    if k == 0 and md:
        i = rng.randrange(len(md)); return md[:i] + md[i + 1:]
    if k == 1:
        i = rng.randrange(len(md) + 1); return md[:i] + rng.choice(POOL) + md[i:]
    if k == 2 and md:
        i = rng.randrange(len(md)); return md[:i] + rng.choice(POOL) + md[i + 1:]
    if k == 3:
        i = rng.randrange(len(lines)); del lines[i]; return "\n".join(lines)
    if k == 4:
        i = rng.randrange(len(lines)); lines.insert(i, lines[i]); return "\n".join(lines)
    if k == 5 and len(lines) > 1:
        i = rng.randrange(len(lines) - 1); lines[i], lines[i + 1] = lines[i + 1], lines[i]; return "\n".join(lines)
    if k == 6:
        i = rng.randrange(len(lines)); j = rng.randrange(len(lines)); lines.insert(i, lines[j]); return "\n".join(lines)
    i = rng.randrange(len(lines)); lines.insert(i, ""); return "\n".join(lines)
total = accepted = raised = 0
for label, sfs in variants():
    doc, md = S.render_packet(sfs)
    want = (sfs["intent"], S.rendered_facts(sfs), [])
    assert S.parse_markdown(md, doc["hash"]) == want, label
    acc = []
    for _ in range(30000):
        m = md
        for _r in range(rng.choice((1, 1, 2, 3))):
            m = mutate(m)
        if m == md:
            continue
        total += 1
        try:
            got = S.parse_markdown(m, doc["hash"])
        except Exception as e:
            raised += 1
            if raised <= 3:
                say("  RAISED", type(e).__name__, e, repr(m[:80]))
            continue
        if got == want:
            accepted += 1; acc.append(m)
    say(f"fuzz [{label}]: non-canonical texts accepted: {len(acc)}", [repr(a[:60]) for a in acc[:2]])
say(f"fuzz total: {total} non-canonical texts tried; accepted {accepted}; exceptions {raised}")

# ---- C: totality
cases = {}
doc, md = S.render_packet(example())
for digits in (4300, 4301, 5000):
    label = "f1" + "0" * (digits - 1)
    cases[f"Clarify label of {digits} digits"] = md.replace("- [f7] ", f"- [{label}] ")
cases["random strings"] = None
for name, text in cases.items():
    if text is None:
        bad = 0
        for _ in range(20000):
            t = "".join(rng.choice(POOL + ["# TBS Packet: ", "- status: **ready**\n", "## Concepts\n", "### x `f1` · term\n", "- [f1] q\n", "- role: essential\n", "- status: Current\n", "\n"]) for _k in range(rng.randrange(0, 40)))
            try:
                S.parse_markdown(t); S.parse_markdown(t, "sha256:" + "0" * 64)
            except Exception as e:
                bad += 1
                if bad <= 2: say("  RAISED on random text", type(e).__name__, str(e)[:80])
        say(f"totality [random strings]: 20000 texts, exceptions {bad}")
        continue
    try:
        r = S.parse_markdown(text)
        say(f"totality [{name}]: returned, problems {r[2][:1]}")
    except Exception as e:
        say(f"totality [{name}]: RAISED {type(e).__name__}: {str(e)[:100]}")
    try:
        sfs = example(); prose, pj, _ = arms(sfs)
        out = S.identity(sfs, prose, pj, text)
        say(f"   identity on it: {out['outcome']}")
    except Exception as e:
        say(f"   identity on it: RAISED {type(e).__name__}: {str(e)[:100]}")
say("int max str digits:", sys.get_int_max_str_digits())
say("X2_DONE")
