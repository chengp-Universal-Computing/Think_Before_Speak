import subprocess, hashlib
REPO = "/Users/user/Think_Before_Speak"
FILES = [
    "research/candidates/AUDIT-0002-values-0.2.md",
    "reports/INDEPENDENT_REVIEW_C05.md",
    "reports/CYCLE_05_STABILIZATION.md",
    "research/experiments/C05/session08/README.md",
    "research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md",
    "research/proposals/CONTEXT_SELECTION_VNEXT.md",
]
def show(rev, path):
    return subprocess.run(["git", "-C", REPO, "show", f"{rev}:{path}"], capture_output=True, check=True).stdout
for f in FILES:
    old = show("ec49e32", f)
    new = show("ba8c39c", f)
    prefix = new.startswith(old)
    old_lines = old.count(b"\n")
    new_lines = new.count(b"\n")
    ends_nl = old.endswith(b"\n")
    print(f"{f}: old_lines={old_lines} new_lines={new_lines} added={new_lines-old_lines} old_is_prefix={prefix} old_ends_newline={ends_nl} first_added_line={old_lines+1}")
    if not prefix:
        # find first differing byte
        i = 0
        while i < min(len(old), len(new)) and old[i] == new[i]:
            i += 1
        print("  first diff at byte", i, "line", old[:i].count(b"\n")+1)
