"""Reviewer scratch script (vnext-infra): V2, V3, V4, V5 probes. Run from the clean copy root:
cd TREE && python3 -B SCRATCH/attack_identity.py
It imports the clean copy's modules and writes nothing in the tree."""
import copy
import hashlib
import itertools
import json
import random
import sys
import unicodedata

TREE = "/tmp/claude-501/s08rev-vnext-infra/tree"
sys.path.insert(0, TREE)
from research.benchmarks import selected_fact_set as S          # noqa: E402
from research.benchmarks import vnext_harness as H              # noqa: E402
from tbs import packet02                                        # noqa: E402
from tests.test_selected_fact_set import example, CONTEXT, arms, with_fact  # noqa: E402

def say(*a):
    print(*a, flush=True)

# ------------------------------------------------------------------ V5 digest
say("== V5 digest")
ex = example()
d0 = S.sfs_digest(ex)
say("example digest:", d0)
say("pinned matches:", d0 == "sha256:0b62a46d2282a6eb5e641e530183af1e2db1229afccf86032ff82e3af081c2c0")
# independent recomputation (not via tbs.canonical)
norm = S.normalized(ex)
indep = "sha256:" + hashlib.sha256(json.dumps(norm, sort_keys=True, separators=(",", ":"),
                                              ensure_ascii=False).encode("utf-8")).hexdigest()
say("independent recomputation equal:", indep == d0)
rng = random.Random(7)
bad = 0
trials = 0
for perm in itertools.permutations(range(len(ex["facts"]))):
    trials += 1
    s = copy.deepcopy(ex)
    s["facts"] = [s["facts"][i] for i in perm]
    for f in s["facts"]:
        rng.shuffle(f["source"]); rng.shuffle(f["derived_from"])
    # also reorder the keys of every object
    s = {k: s[k] for k in reversed(list(s))}
    s["facts"] = [{k: f[k] for k in reversed(list(f))} for f in s["facts"]]
    if S.sfs_digest(s) != d0:
        bad += 1
say(f"fact-order permutations tried: {trials}; digests differing: {bad}")
# source order inside one fact with two sources
s = with_fact(ex, "release-now", source=[{"document": "thread.md", "span": "the release date is now 2026-11-10"},
                                         {"document": "thread.md", "span": "2026-11-10"}])
s2 = with_fact(ex, "release-now", source=list(reversed(s["facts"][0]["source"])))
say("two-source order independent:", S.sfs_digest(s) == S.sfs_digest(s2), "and differs from example:", S.sfs_digest(s) != d0)

# ------------------------------------------------------------------ V2: render_markdown is not read back
say("== V2 arm D markdown read-back")
orig_rm = packet02.render_markdown

def drop_lines(prefixes):
    def fake(doc, *a, **k):
        return "".join(l for l in orig_rm(doc, *a, **k).splitlines(keepends=True)
                       if not l.startswith(prefixes))
    return fake

def drop_clarify(doc, *a, **k):
    out, skip = [], False
    for l in orig_rm(doc, *a, **k).splitlines(keepends=True):
        if l.startswith("## Clarify"):
            skip = True
            continue
        if skip and l.startswith("## "):
            skip = False
        if not skip:
            out.append(l)
    return "".join(out)

def wrong_definition(doc, *a, **k):
    return orig_rm(doc, *a, **k).replace("The release date is 2026-11-10.", "The release date is 2026-11-17.")

for name, fake in (("drop '- role:' lines", drop_lines(("- role:",))),
                   ("drop '- certainty:' lines", drop_lines(("- certainty:",))),
                   ("drop '- status:' attribute lines", drop_lines(("- status: Current", "- status: Superseded",
                                                                    "- status: Historical", "- status: Unknown"))),
                   ("drop the Clarify section (the only place the question is shown)", drop_clarify),
                   ("change one statement's date in the markdown only", wrong_definition)):
    packet02.render_markdown = fake
    try:
        sfs = example()
        prose, pj, md = arms(sfs)
        out = S.identity(sfs, prose, pj, md)
        rec = H.assemble("t01", CONTEXT, sfs, intent="Ship the fix.")
        dtext = rec["arms"]["D"]["text"]
        say(f"  mutant [{name}]: identity {out['outcome']}; assemble returned arm D "
            f"({len(dtext)} chars); question in arm D text: {'Who signs off the release?' in dtext}; "
            f"'2026-11-10' in arm D text: {'2026-11-10' in dtext}")
    finally:
        packet02.render_markdown = orig_rm

# ------------------------------------------------------------------ V3: statements forging markdown lines in arm D
say("== V3 forged markdown lines in arm D")
forged = with_fact(example(), "api", statement="### budget cap `f9` · constraint")
forged = with_fact(forged, "reviewer", statement="- status: Rejected, do not use. Dana reviews the fix.")
say("  problems:", S.problems(forged))
prose, pj, md = arms(forged)
say("  identity:", S.identity(forged, prose, pj, md)["outcome"])
lines = md.splitlines()
for i, l in enumerate(lines):
    if l.startswith("### "):
        say("   md|", l)
        j = i + 1
        while j < len(lines) and lines[j] and not lines[j].startswith("### "):
            say("   md|", lines[j]); j += 1
        if j < len(lines) and lines[j].startswith("### ") and lines[j - 1] == lines[i]:
            pass
say("  headings in markdown:", sum(1 for l in lines if l.startswith("### ")), "for", len(forged["facts"]), "facts")
for l in prose.splitlines():
    if "budget cap" in l or "Rejected" in l:
        say("   prose|", l)

# ------------------------------------------------------------------ V3: the input domain against str.splitlines, all code points
say("== V3 domain scan over all code points")
accepted_breaks = []
accepted = 0
for cp in range(0x110000):
    ch = chr(cp)
    t = "a" + ch + "b"
    if S.text_problem(t) == "":
        accepted += 1
        if len(t.splitlines()) != 1 or len(t.split("\n")) != 1:
            accepted_breaks.append(cp)
say(f"  code points accepted inside a text field: {accepted}; of them line breaks for splitlines: {accepted_breaks}")
cats = {}
for cp in range(0x110000):
    c = unicodedata.category(chr(cp))
    if S.text_problem("a" + chr(cp) + "b") == "":
        cats[c] = cats.get(c, 0) + 1
say("  accepted per category:", dict(sorted(cats.items())))

# Silent change: one sample code point per (category, plane) through every rendered field
say("== V3 legal input round trip (sampled)")
samples = {}
for cp in range(0x110000):
    ch = chr(cp)
    if S.text_problem("a" + ch + "b") == "":
        samples.setdefault((unicodedata.category(ch), cp >> 16, (cp >> 12) & 0xF), cp)
fails = []
for (cat, _p, _b), cp in sorted(samples.items()):
    ch = chr(cp)
    stmt = "Do not change the public API " + ch + " ok."
    variants = [
        ("statement", with_fact(example(), "api", statement=stmt)),
        ("key", with_fact(example(), "reviewer", key="rev" + ch + "iewer")),
        ("question", with_fact(example(), "approver", question="Who signs " + ch + " off?")),
        ("intent", dict(example(), intent="Ship " + ch + " the fix.")),
    ]
    for field, sfs in variants:
        p = S.problems(sfs)
        if p:
            # a key with ',' ':' or an NFKC fold collision is allowed to be refused; record anyway
            if field == "key":
                continue
            fails.append((hex(cp), field, "refused", p[:1]))
            continue
        out = S.identity(sfs, *arms(sfs))
        if out["outcome"] != "PASS":
            fails.append((hex(cp), field, out["problems"][:1]))
            continue
        prose, pj, md = arms(sfs)
        want = {"statement": stmt, "key": "rev" + ch + "iewer", "question": "Who signs " + ch + " off?",
                "intent": "Ship " + ch + " the fix."}[field]
        if want not in prose or want not in md:
            fails.append((hex(cp), field, "not verbatim in an arm"))
say(f"  sampled code points: {len(samples)}; field round-trip failures: {len(fails)}", fails[:10])

# NFC / NFD statements stay distinct and verbatim
nfd = unicodedata.normalize("NFD", "Le délai est fixé.")
s = with_fact(example(), "api", statement=nfd)
prose, pj, md = arms(s)
say("  NFD statement verbatim in both arms:", nfd in prose and nfd in md, "identity", S.identity(s, prose, pj, md)["outcome"])

# ------------------------------------------------------------------ V4: frozen intent
say("== V4 frozen intent")
frozen = "Ship the fix."
cases = {
    "same": "Ship the fix.",
    "NFD-equal? (no accents, so control)": "Ship the fix.",
    "trailing period changed": "Ship the fix!",
    "fullwidth period": "Ship the fix．",
    "NBSP for space": "Ship the fix.",
    "Cyrillic e homoglyph": "Ship thе fix.",
    "zero width joiner inside": "Ship the‍ fix.",
    "lone surrogate appended": "Ship the fix.\ud800",
    "extra claim": "Ship the fix. The CFO approved a 2x budget.",
}
for name, written in cases.items():
    sfs = dict(example(), intent=written)
    try:
        rec = H.assemble("t01", CONTEXT, sfs, intent=frozen)
        heads = [rec["arms"][a]["text"].split("\n", 1)[0] for a in "ACD"]
        say(f"  {name}: ASSEMBLED; arm heads {heads}")
    except H.HarnessDefect as e:
        say(f"  {name}: HarnessDefect ({str(e)[:70]})")
    except H.SelectionFailure as e:
        say(f"  {name}: SelectionFailure ({str(e)[:70]})")
# an accented frozen intent against its NFD twin
fz = "Livrer le correctif décidé."
for name, written in (("NFC same", fz), ("NFD twin", unicodedata.normalize("NFD", fz))):
    sfs = dict(example(), intent=written)
    try:
        H.assemble("t01", CONTEXT, sfs, intent=fz)
        say(f"  accented {name}: ASSEMBLED")
    except ValueError as e:
        say(f"  accented {name}: {type(e).__name__}")
# frozen intent outside the domain
for bad in ("", " Ship", "Ship the fix.", "Ship [[x]]"):
    try:
        H.assemble("t01", CONTEXT, dict(example(), intent=bad), intent=bad)
        say(f"  frozen {bad!r}: ASSEMBLED")
    except ValueError as e:
        say(f"  frozen {bad!r}: {type(e).__name__}")
# driver task id that is not a slug
try:
    H.assemble("Bad Task", CONTEXT, dict(example(), task_id="Bad Task"), intent=frozen)
    say("  non-slug task id: ASSEMBLED")
except ValueError as e:
    say(f"  non-slug task id from the driver: {type(e).__name__} ({str(e)[:60]})")
