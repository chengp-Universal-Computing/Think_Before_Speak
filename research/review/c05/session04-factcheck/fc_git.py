import subprocess, hashlib, os
repo = "/Users/user/Think_Before_Speak"
CLEAN = "/tmp/claude-501/fc_clean_55wx8yni"

def run(args):
    r = subprocess.run(args, cwd=repo, capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    print("$ " + " ".join(args) + "  [rc " + str(r.returncode) + "]")
    if out:
        print(out.rstrip())
    if err:
        print("STDERR: " + err.rstrip())
    print()
    return r.stdout

five = ["reports/FINAL_RESEARCH_REPORT.md", "reports/CYCLE_01.md", "reports/CYCLE_02.md",
        "reports/CYCLE_03.md", "reports/CYCLE_04.md"]
run(["git", "diff", "--stat", "dde1634", "HEAD", "--"] + five)
run(["git", "diff", "--stat", "dde1634", "--"] + five)  # working tree vs dde1634
for f in five:
    a = subprocess.run(["git", "show", "dde1634:" + f], cwd=repo, capture_output=True).stdout
    b = open(os.path.join(CLEAN, f), "rb").read()
    w = open(os.path.join(repo, f), "rb").read()
    print(f, "dde1634==clean HEAD:", a == b, " dde1634==worktree:", a == w, " lines:", a.count(b"\n"))
print()
for c in ["dde1634", "13062db", "da8aa56", "bf3ad7f", "a962713", "a6f6d64", "1581a0f", "85dbf86",
          "d550233", "6103048", "27c7eba"]:
    run(["git", "log", "-1", "--format=%H %ad %s", "--date=iso-strict", c])
run(["git", "tag", "--list"])
run(["git", "branch", "-a", "--list", "*values*"])
run(["git", "branch", "-a", "--list", "*candidate*"])
run(["git", "branch", "-a", "--contains", "a6f6d64"])
run(["git", "log", "--format=%h %s", "-5", "a6f6d64"])
run(["git", "rev-parse", "candidate/values-0.3-f1"])
run(["git", "log", "--format=%h %ad %s", "--date=iso-strict", "--", "gates/TRUSTED_MANIFEST.json"])
run(["git", "blame", "-L", "270,285", "HEAD", "--", "research/candidates/pool.json"])
run(["git", "log", "--format=%h %s", "--", "research/candidates/pool.json"])
run(["git", "show", "--stat", "--format=%h %ad %s", "--date=iso-strict", "1581a0f"])
# hashes
h_head = hashlib.sha256(subprocess.run(["git", "show", "HEAD:research/candidates/pool.json"], cwd=repo, capture_output=True).stdout).hexdigest()
h_wt = hashlib.sha256(open(os.path.join(repo, "research/candidates/pool.json"), "rb").read()).hexdigest()
print("pool.json sha256 at HEAD:", h_head)
print("pool.json sha256 worktree:", h_wt)
print()
run(["git", "diff", "--stat", "HEAD"])
run(["git", "diff", "HEAD", "--", "research/candidates/pool.json"])
run(["git", "diff", "HEAD", "--", "reports/VALUES_02_SECURITY_REVIEW.md"])
run(["git", "status", "--short"])
