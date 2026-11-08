import os, shutil, subprocess, sys, datetime, re
repo = "/Users/user/Think_Before_Speak"
CLEAN = "/tmp/claude-501/fc_clean_55wx8yni"

def run(args, cwd=repo):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    print("$ " + " ".join(args) + "  [rc " + str(r.returncode) + "]")
    out = r.stdout.decode("utf-8", "replace")
    if out:
        print(out.rstrip())
    err = r.stderr.decode("utf-8", "replace")
    if err:
        print("STDERR: " + err.rstrip())
    print()
    return out

# 1. token_figures.py re-run in the clean copy
dst_dir = os.path.join(CLEAN, "research/experiments/C05/session04")
os.makedirs(dst_dir, exist_ok=True)
src = os.path.join(repo, "research/experiments/C05/session04/token_figures.py")
dst = os.path.join(dst_dir, "token_figures.py")
shutil.copyfile(src, dst)
out = run([sys.executable, "-I", dst], cwd=CLEAN)
committed = open(os.path.join(repo, "research/experiments/C05/session04/token_figures.out"), encoding="utf-8").read()
print("clean re-run output == worktree token_figures.out:", out == committed)
print()

# 2. precise percentages
def pct(a, b):
    return 100 * (1 - a / b)
print("cycle 2 missed (audit ledger / audit recon): %.5f%%" % pct(269916810, 648075917))
print("cycle 2 missed (ledger / final count): %.5f%%" % pct(269916810, 647732580))
print("1-54 missed vs recon: %.5f%%" % pct(1068534294, 2105063052))
print("1-67 missed: %.5f%%  missed tokens: %d" % (pct(1631887489, 2743426123), 2743426123 - 1631887489))
print("55-64 missed: %.5f%%" % pct(454933016, 511527025))
print("cycle 1 recon: %.5f%%  cycle 3 recon: %.5f%%" % (pct(277018043, 319487693), pct(521599441, 1137499442)))
print("2634397343-2634054006 =", 2634397343 - 2634054006)
print("2743426123+17807266 =", 2743426123 + 17807266)
print("2616590077+17807266 =", 2616590077 + 17807266)
print("recon 1-64 sum of cycles:", 319487693 + 648075917 + 1137499442 + 511527025)
print("660 = 60 packets x ? ; 300/ (300/0.0116) base chars =", 300 / 0.0116)
print()

# 3. mtimes (UTC)
for rel in ["reports/RESEARCH_INTEGRITY_RECONCILIATION.md", "research/candidates/AUDIT-0002-values-0.2.md",
            "research/candidates/pool.json", "reports/VALUES_02_SECURITY_REVIEW.md",
            "research/review/c05/session04-factcheck/BRIEF.md"] + sorted(
            "research/experiments/C05/session04/" + f for f in os.listdir(os.path.join(repo, "research/experiments/C05/session04"))):
    st = os.stat(os.path.join(repo, rel))
    print(datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime("%H:%M:%SZ"), rel)
print()

# 4. blame of the cycle report lines cited by C9 and C10
run(["git", "blame", "-s", "-L", "185,189", "HEAD", "--", "reports/CYCLE_05_STABILIZATION.md"])
run(["git", "blame", "-s", "-L", "237,241", "HEAD", "--", "reports/CYCLE_05_STABILIZATION.md"])
run(["git", "blame", "-s", "-L", "202,206", "HEAD", "--", "reports/CYCLE_05_STABILIZATION.md"])

# 5. handoff parity in runner v2
for rel in ["orchestrator/runner.py"]:
    lines = open(os.path.join(CLEAN, rel), encoding="utf-8").read().split("\n")
    for i, l in enumerate(lines, 1):
        if re.search(r"parity|% 2|handoff_mode|alternat", l):
            print(rel + ":" + str(i) + ": " + l.strip())
print()

# 6. v0.2.0rc1 in preflight records
for root, dirs, files in os.walk(os.path.join(CLEAN, "research/experiments/C05")):
    for f in files:
        p = os.path.join(root, f)
        try:
            t = open(p, encoding="utf-8").read()
        except Exception:
            continue
        for i, l in enumerate(t.split("\n"), 1):
            if "v0.2.0rc1" in l or "rc1" in l:
                print(os.path.relpath(p, CLEAN) + ":" + str(i) + ": " + l.strip()[:220])
print()
run(["git", "ls-remote", "--tags", "--refs", ".", "v0.2.0rc1"])

# 7. pool.json at 1581a0f line 215 and HEAD line 278
t = subprocess.run(["git", "show", "1581a0f:research/candidates/pool.json"], cwd=repo, capture_output=True).stdout.decode()
print("1581a0f pool.json:215:", t.split("\n")[214][:120])
t = open(os.path.join(CLEAN, "research/candidates/pool.json"), encoding="utf-8").read()
print("HEAD pool.json:278:", t.split("\n")[277][:120])
print()

# 8. session04 small outputs
for f in ["pool_check_before.txt", "pool_check_after.txt", "frozen_check_before.txt", "pool_tests_before.txt",
          "pool_tests_after.txt", "pool_append_only.out", "pool_append_only_control.out", "brief_hashes.txt"]:
    p = os.path.join(repo, "research/experiments/C05/session04", f)
    print("=== " + f)
    print(open(p, encoding="utf-8").read()[-1500:])
