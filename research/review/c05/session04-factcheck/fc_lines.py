import sys, os, re
CLEAN = "/tmp/claude-501/fc_clean_55wx8yni"
WT = "/Users/user/Think_Before_Speak"

GROUPS = {
    "a": [
        (CLEAN, "reports/FINAL_RESEARCH_REPORT.md", [(48, 56), (80, 110), (126, 134), (218, 370), (576, 598)]),
    ],
    "b": [
        (CLEAN, "docs/directives/v3.1-cycle05.md", [(1, 50), (240, 260), (478, 490), (648, 662), (742, 756)]),
        (CLEAN, "governance/FOUNDER_DECISIONS_C05.md", None),
    ],
    "c": [
        (CLEAN, "reports/TOKEN_LEDGER_AUDIT.md", None),
        (CLEAN, "research/candidates/AUDIT-0001-linker-v2.md", None),
        (WT, "research/candidates/AUDIT-0002-values-0.2.md", None),
    ],
    "d": [
        (WT, "reports/VALUES_02_SECURITY_REVIEW.md", None),
    ],
    "e": [
        (CLEAN, "reports/RUNNER_RECOVERY_AUDIT.md", None),
        (CLEAN, "research/proposals/runner_patches/README.md", None),
    ],
    "f": [
        (CLEAN, "reports/INDEPENDENT_REVIEW_C05.md", None),
    ],
    "g": [
        (CLEAN, "governance/GATES_AND_DATA_INVENTORY.md", [(36, 58), (286, 350)]),
        (CLEAN, "reports/JS_BROWSER_VALIDATION.md", [(1, 20), (128, 142), (300, 400)]),
    ],
    "h": [
        (CLEAN, "governance/PIN_PROPOSAL_C05.md", [(390, 600)]),
        (CLEAN, "governance/PROTOCOL_D1_D8_REVIEW.md", [(1, 15), (596, 700)]),
        (CLEAN, "reports/CYCLE_05_STABILIZATION.md", [(180, 262)]),
        (CLEAN, "research/review/c05/session03-factcheck/FINDINGS.md", None),
        (CLEAN, "research/experiments/EXP-0051-runner-recovery.md", [(35, 96)]),
    ],
}

def show(root, rel, ranges):
    p = os.path.join(root, rel)
    try:
        lines = open(p, encoding="utf-8").read().splitlines()
    except Exception as e:
        print("=== " + rel + " ERROR " + str(e))
        return
    tag = "clean" if root == CLEAN else "worktree"
    print("=== " + rel + " (" + tag + ", " + str(len(lines)) + " lines)")
    if ranges is None:
        ranges = [(1, len(lines))]
    for a, b in ranges:
        print("--- " + str(a) + "-" + str(b))
        for i in range(a, min(b, len(lines)) + 1):
            print(str(i) + ": " + lines[i - 1])
    print()

for root, rel, ranges in GROUPS[sys.argv[1]]:
    show(root, rel, ranges)
if sys.argv[1] == "b":
    lines = open(os.path.join(CLEAN, "docs/directives/v3.1-cycle05.md"), encoding="utf-8").read().splitlines()
    print("=== taskbook headings")
    for i, l in enumerate(lines, 1):
        if l.startswith("#"):
            print(str(i) + ": " + l)
