import os, subprocess, sys
repo = "/Users/user/Think_Before_Speak"
tmp = os.environ.get("TMPDIR", "/tmp/claude")
dest = os.path.join(tmp, "fc_csv_clean")
os.makedirs(dest, exist_ok=True)
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
print("HEAD", head)
if not os.listdir(dest):
    p1 = subprocess.Popen(["git", "archive", "HEAD"], cwd=repo, stdout=subprocess.PIPE)
    p2 = subprocess.run(["tar", "-x", "-C", dest], stdin=p1.stdout, capture_output=True)
    p1.wait()
    print("archive rc", p1.returncode, "tar rc", p2.returncode, p2.stderr[:200])
print("DEST", dest)
d = subprocess.run(["git", "diff", "--stat", "dde1634", "HEAD", "--", "reports/FINAL_RESEARCH_REPORT.md"], cwd=repo, capture_output=True, text=True)
print("DIFFSTAT dde1634..HEAD FINAL:", repr(d.stdout), d.stderr[:200])
d2 = subprocess.run(["git", "cat-file", "-t", "dde1634"], cwd=repo, capture_output=True, text=True)
print("dde1634 type", d2.stdout.strip(), d2.stderr.strip())
for f in ["reports/FINAL_RESEARCH_REPORT.md",
          "research/experiments/EXP-0034-cross-context-v2-preregistration.md",
          "research/experiments/EXP-0034/analysis_plan.md",
          "research/experiments/EXP-0044-cross-context-v3-preregistration.md",
          "research/candidates/AUDIT-0001-linker-v2.md",
          "docs/directives/v3.1-cycle05.md",
          "governance/FOUNDER_DECISIONS_C05.md",
          "research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md",
          "tbs/concept.py", "tbs/workspace.py", "tbs/closure.py", "tbs/packet02.py", "tbs/package.py",
          "tbs/elicitation.py", "tbs/model_elicitor.py", "tbs/linker.py", "tbs/candidates/linker_v2.py"]:
    p = os.path.join(dest, f)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            n = sum(1 for _ in fh)
        print("EXISTS", f, n, "lines")
    else:
        print("MISSING", f)
wt = ["reports/RESEARCH_INTEGRITY_RECONCILIATION.md", "research/candidates/AUDIT-0002-values-0.2.md",
      "research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md"]
for f in wt:
    p = os.path.join(repo, f)
    print("WT", f, "exists" if os.path.exists(p) else "MISSING")
