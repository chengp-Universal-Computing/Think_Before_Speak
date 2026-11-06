"""Session 8: check that every path the review-phase briefs name exists.

Run from the repository root:  python3 -B research/experiments/C05/session08/brief_paths_check.py
Read-only: it runs `git cat-file -e REV:PATH` and `os.path.exists`; it writes nothing.
"""
import os
import subprocess
import sys

COMMITTED = {
    "HEAD": [
        "docs/directives/v3.1-cycle05.md",
        "governance/FOUNDER_DECISIONS_C05.md",
        "research/review/c05/BRIEF_COMMON.md",
        "research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md",
        # integrity
        "research/candidates/AUDIT-0002-values-0.2.md",
        "research/candidates/pool.json",
        "reports/RESEARCH_INTEGRITY_RECONCILIATION.md",
        "research/experiments/C05/session04/token_figures.py",
        "research/experiments/C05/session04/token_figures.out",
        # proposals
        "research/proposals/CONTEXT_SELECTION_VNEXT.md",
        "research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md",
        "research/experiments/C05/session06/sample_size.py",
        "research/experiments/C05/session06/sample_size.out",
        "research/experiments/C05/session06/README.md",
        "research/benchmarks/selected_fact_set.py",
        "research/benchmarks/vnext_harness.py",
        # vnext-infra
        "tests/test_selected_fact_set.py",
        "tests/test_vnext_harness.py",
        # p01
        "research/proposals/runner_patches/README.md",
        "research/proposals/runner_patches/P01-failed-session-title/README.md",
        "research/proposals/runner_patches/P01-failed-session-title/runner.patch",
        "research/proposals/runner_patches/P01-failed-session-title/make_patch.py",
        "research/proposals/runner_patches/P01-failed-session-title/test_runner_titles.py",
        "research/proposals/runner_patches/P01-failed-session-title/before_patch.out",
        "research/proposals/runner_patches/P01-failed-session-title/after_patch.out",
        "research/proposals/runner_patches/P01-failed-session-title/after_patch_clone.out",
        "orchestrator/runner.py",
        "tests/test_runner_v2.py",
        "tests/test_runner.py",
        "tests/test_agent.py",
        "research/review/c05/runner/REVIEW.md",
    ],
    "dde1634": ["reports/FINAL_RESEARCH_REPORT.md"],
    "13062db": ["research/candidates/pool.json"],
}
MODULES = ["research.pool"]
ON_DISK = ["orchestrator/state/runner/runner.log", "orchestrator/state/runner/sessions"]


def main():
    bad = 0
    for rev, paths in COMMITTED.items():
        for p in paths:
            r = subprocess.run(["git", "cat-file", "-e", rev + ":" + p], capture_output=True)
            ok = r.returncode == 0
            bad += not ok
            print(("OK  " if ok else "MISSING ") + rev + ":" + p)
    for m in MODULES:
        base = m.replace(".", "/")
        found = [c for c in (base + ".py", base + "/__main__.py")
                 if subprocess.run(["git", "cat-file", "-e", "HEAD:" + c], capture_output=True).returncode == 0]
        bad += not found
        print(("OK  " if found else "MISSING ") + "module " + m + " " + ",".join(found))
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD", "research/experiments/"],
                       capture_output=True, text=True)
    exp44 = [p for p in r.stdout.splitlines() if p.startswith("research/experiments/EXP-0044")]
    print(("OK  " if exp44 else "MISSING ") + "research/experiments/EXP-0044* files: " + str(len(exp44)))
    bad += not exp44
    for p in ON_DISK:
        ok = os.path.exists(p)
        bad += not ok
        print(("OK  " if ok else "MISSING ") + "on disk " + p)
    print("missing:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
