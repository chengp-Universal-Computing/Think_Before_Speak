import os, re, ast, glob
C = "/tmp/claude-501/fc_csv_clean"
W = "/Users/user/Think_Before_Speak"

def lines(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read().split("\n")

def grep(p, pats, width=230, maxhits=6):
    L = lines(p)
    for pat in pats:
        hits = [(i + 1, l) for i, l in enumerate(L) if re.search(pat, l)]
        print("  [%s] %d hits" % (pat, len(hits)))
        for n, l in hits[:maxhits]:
            print("    %d: %s" % (n, l.strip()[:width]))

tb = os.path.join(C, "docs/directives/v3.1-cycle05.md")
print("== taskbook headings")
for i, l in enumerate(lines(tb)):
    if l.startswith("#"):
        print("  %d: %s" % (i + 1, l[:120]))
print("== taskbook phrases")
grep(tb, [r"Raw User Intent", r"guarantee success", r"[Hh]ypothetical", r"Scope Restriction",
          r"Does better context selection", r"Does concept formatting", r"[Ii]solat",
          r"[Cc]onventional", r"end-to-end|End-to-end", r"[Hh]uman-reviewed|human review",
          r"[Oo]bjective 4|^4\. ", r"materially|would change", r"why .*omit|omitted critical",
          r"Superseded|superseded"])

print("== module docstrings")
for f in ["tbs/concept.py", "tbs/workspace.py", "tbs/closure.py", "tbs/packet02.py", "tbs/package.py",
          "tbs/elicitation.py", "tbs/model_elicitor.py", "tbs/linker.py", "tbs/candidates/linker_v2.py"]:
    src = open(os.path.join(C, f), encoding="utf-8").read()
    try:
        doc = ast.get_docstring(ast.parse(src)) or "(no module docstring)"
    except SyntaxError as e:
        doc = "(syntax error %s)" % e
    print("  --", f, ":", doc.replace("\n", " ")[:420])

print("== RIR H5")
grep(os.path.join(W, "reports/RESEARCH_INTEGRITY_RECONCILIATION.md"), [r"H5", r"22%|22 %|0\.7773"], maxhits=8)
print("== AUDIT-0001")
grep(os.path.join(C, "research/candidates/AUDIT-0001-linker-v2.md"), [r"[Rr]eject", r"0\.597|0\.287|1\.534|condition"], maxhits=6)
print("== REV-0008 files")
hits = [p for p in glob.glob(os.path.join(C, "research/**/*REV-0008*"), recursive=True)]
hits += [p for p in glob.glob(os.path.join(C, "research/review/**/*.md"), recursive=True) if "0008" in p]
for p in sorted(set(hits))[:8]:
    print("  ", p.replace(C + "/", ""))
print("== E34 mentions / workspace values")
e34 = os.path.join(C, "research/experiments/EXP-0034-cross-context-v2-preregistration.md")
grep(e34, [r"digest.*mention|mention.*digest", r"in the workspace|workspace holds|workspaces hold|present in", r"open question"], maxhits=6)
print("== EXP-0024 failure review 28 of 30")
for p in glob.glob(os.path.join(C, "research/experiments/EXP-0024*.md")):
    print("  file", p.replace(C + "/", ""))
    grep(p, [r"28 of|30 omitted|of the 30|2 of the 30|other two|remaining two"], maxhits=6)
