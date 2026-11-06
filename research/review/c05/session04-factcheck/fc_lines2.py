"""Like fc_lines.py, but numbers lines by newline only (as git and editors do), and prints a census
of other str.splitlines() boundaries per file."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CLEAN = "/tmp/claude-501/fc_clean_55wx8yni"
WT = "/Users/user/Think_Before_Speak"
SEPS = ["\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", " ", " "]

CENSUS = [
    (CLEAN, "reports/FINAL_RESEARCH_REPORT.md"), (CLEAN, "reports/TOKEN_LEDGER_AUDIT.md"),
    (CLEAN, "docs/directives/v3.1-cycle05.md"), (CLEAN, "governance/FOUNDER_DECISIONS_C05.md"),
    (CLEAN, "research/candidates/AUDIT-0001-linker-v2.md"), (WT, "research/candidates/AUDIT-0002-values-0.2.md"),
    (WT, "reports/VALUES_02_SECURITY_REVIEW.md"), (CLEAN, "reports/VALUES_02_SECURITY_REVIEW.md"),
    (CLEAN, "reports/RUNNER_RECOVERY_AUDIT.md"), (CLEAN, "research/proposals/runner_patches/README.md"),
    (CLEAN, "reports/INDEPENDENT_REVIEW_C05.md"), (CLEAN, "governance/GATES_AND_DATA_INVENTORY.md"),
    (CLEAN, "reports/JS_BROWSER_VALIDATION.md"), (CLEAN, "governance/PIN_PROPOSAL_C05.md"),
    (CLEAN, "governance/PROTOCOL_D1_D8_REVIEW.md"), (CLEAN, "reports/CYCLE_05_STABILIZATION.md"),
    (CLEAN, "research/review/c05/session03-factcheck/FINDINGS.md"),
    (CLEAN, "research/experiments/EXP-0051-runner-recovery.md"), (CLEAN, "research/candidates/pool.json"),
    (WT, "research/candidates/pool.json"), (WT, "reports/RESEARCH_INTEGRITY_RECONCILIATION.md"),
]

GROUPS = {
    "e": [(CLEAN, "reports/RUNNER_RECOVERY_AUDIT.md", None), (CLEAN, "research/proposals/runner_patches/README.md", None)],
    "f": [(CLEAN, "reports/INDEPENDENT_REVIEW_C05.md", None)],
    "g": [(CLEAN, "governance/GATES_AND_DATA_INVENTORY.md", [(36, 58), (286, 350)]),
          (CLEAN, "reports/JS_BROWSER_VALIDATION.md", [(1, 20), (128, 142), (300, 400)])],
    "h": [(CLEAN, "governance/PIN_PROPOSAL_C05.md", [(390, 600)]),
          (CLEAN, "governance/PROTOCOL_D1_D8_REVIEW.md", [(1, 15), (596, 700)]),
          (CLEAN, "reports/CYCLE_05_STABILIZATION.md", [(180, 262)]),
          (CLEAN, "research/review/c05/session03-factcheck/FINDINGS.md", None),
          (CLEAN, "research/experiments/EXP-0051-runner-recovery.md", [(35, 96)])],
    "i": [(CLEAN, "docs/directives/v3.1-cycle05.md", [(171, 240), (444, 502), (544, 613), (678, 706), (969, 1015)])],
}

def read(root, rel):
    return open(os.path.join(root, rel), encoding="utf-8", newline="").read()

def show(root, rel, ranges):
    try:
        t = read(root, rel)
    except Exception as e:
        print("=== " + rel + " ERROR " + str(e))
        return
    lines = t.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    tag = "clean" if root == CLEAN else "worktree"
    print("=== " + rel + " (" + tag + ", " + str(len(lines)) + " newline lines)")
    if ranges is None:
        ranges = [(1, len(lines))]
    for a, b in ranges:
        print("--- " + str(a) + "-" + str(b))
        for i in range(a, min(b, len(lines)) + 1):
            print(str(i) + ": " + "".join(("<U+%04X>" % ord(c)) if c in SEPS else c for c in lines[i - 1]))
    print()

arg = sys.argv[1]
if arg == "census":
    for root, rel in CENSUS:
        t = read(root, rel)
        nl = t.count("\n")
        sl = len(t.splitlines())
        hits = []
        for i, l in enumerate(t.split("\n"), 1):
            for s in SEPS:
                if s in l:
                    hits.append(str(i) + ":U+%04X" % ord(s))
        tag = "clean" if root == CLEAN else "wt"
        print(tag + " " + rel + " newlines=" + str(nl) + " splitlines=" + str(sl) + " other_seps=" + (",".join(hits) if hits else "none"))
else:
    for root, rel, ranges in GROUPS[arg]:
        show(root, rel, ranges)
