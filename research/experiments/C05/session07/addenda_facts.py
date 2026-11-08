"""Session 7: print every git fact the four report addenda rely on (fix checks B4 and B6).

    python3 -B research/experiments/C05/session07/addenda_facts.py > research/experiments/C05/session07/addenda_facts.txt

Read-only: git rev-parse, show, log, merge-base and diff, and three lines of the runner's log.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    return (r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")).strip()


def sha(commit: str, path: str) -> str:
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else f"(git show failed: {r.returncode})"


print("## blobs (git rev-parse)")
for spec in ("dde1634:orchestrator/agent.py", "HEAD:orchestrator/controls/runner_c04/agent.py",
             "dde1634:orchestrator/runner.py", "HEAD:orchestrator/controls/runner_c04/runner.py",
             "dde1634:orchestrator/ledger.py", "HEAD:orchestrator/controls/runner_c04/ledger.py",
             "dde1634:orchestrator/gitops.py", "HEAD:orchestrator/controls/runner_c04/gitops.py",
             "85dbf86:orchestrator/agent.py", "dde1634:tests/test_agent.py", "85dbf86:tests/test_agent.py",
             "2fa5041:tests/test_agent.py"):
    print(spec, git("rev-parse", spec))

print("\n## sha256 (git show COMMIT:PATH | sha256)")
AT_2FA = ["orchestrator/usage_ledger.py", "orchestrator/usage_sources.py", "tests/test_usage_ledger.py",
          "tests/test_runner_v2.py", "research/experiments/EXP-0050/reconciliation.json",
          "research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl",
          "orchestrator/token_ledger/ledger.jsonl", "orchestrator/token_ledger/cost_state_audit.json",
          "research/experiments/exp_0050_reconcile.py", "research/experiments/session_usage.py",
          "research/experiments/call_costs.py", "tests/test_exp_0051_runner_drill.py", "tests/test_agent.py",
          "research/experiments/EXP-0051/drill_stop.json", "research/experiments/EXP-0051/drill_session_charge.json",
          "research/experiments/EXP-0051/sigkill.json", "research/experiments/EXP-0051/sandbox_probe.json",
          "research/experiments/EXP-0051/e2e_smoke.json", "research/experiments/EXP-0051/e2e_smoke_2.json",
          "research/experiments/EXP-0051/launch_env.json", "research/experiments/EXP-0051/all_sessions.json",
          "research/candidates/pool.json"]
for path in AT_2FA:
    print("2fa5041", sha("2fa5041", path), path)
for commit, path in (("cba8a18", "research/experiments/call_costs.py"),
                     ("13062db", "research/candidates/pool.json"), ("dad4d48", "research/candidates/pool.json"),
                     ("442e3d0", "tbs/candidates/render02_values_0_2.py"),
                     ("a6f6d64", "research/experiments/EXP-0049/f1_inputs.json"),
                     ("a6f6d64", "research/experiments/EXP-0049/results.json"),
                     ("a6f6d64", "tbs/candidates/render02_values_0_3.py"),
                     ("a6f6d64", "tests/test_render02_values_0_3.py"),
                     ("a6f6d64", "tests/test_exp_0049_values03.py")):
    print(commit, sha(commit, path), path)

print("\n## commits")
for c in ("cba8a18", "1837fa6", "b0d4cd6", "442e3d0", "dad4d48", "6b8690e", "85dbf86"):
    print(git("log", "-1", "--format=%h %ad %s", "--date=iso-strict", c)[:160])
for c in ("cba8a18", "1837fa6", "b0d4cd6", "dad4d48"):
    r = subprocess.run(["git", "merge-base", "--is-ancestor", c, "origin/dev/tbs-stabilization-cycle-05"], cwd=ROOT)
    print(c, "ancestor of origin/dev/tbs-stabilization-cycle-05:", r.returncode == 0)
r = subprocess.run(["git", "merge-base", "--is-ancestor", "6b8690e", "dde1634"], cwd=ROOT)
print("6b8690e ancestor of dde1634:", r.returncode == 0)
print("origin/dev/tbs-stabilization-cycle-05 =", git("rev-parse", "origin/dev/tbs-stabilization-cycle-05"))
print("origin/candidate/values-0.3-f1 =", git("rev-parse", "origin/candidate/values-0.3-f1"))
print("candidate/values-0.3-f1 =", git("rev-parse", "candidate/values-0.3-f1"))
for path in ("orchestrator/token_ledger/ledger.jsonl", "research/experiments/call_costs.py", "tests/test_agent.py",
             "tbs/candidates/render02_values_0_2.py", "reports/TOKEN_LEDGER_AUDIT.md",
             "reports/RUNNER_RECOVERY_AUDIT.md", "reports/VALUES_02_SECURITY_REVIEW.md",
             "reports/RESEARCH_INTEGRITY_RECONCILIATION.md"):
    print("git log 2fa5041 --", path, ":", git("log", "--format=%h", "2fa5041", "--", path).replace("\n", " "))

print("\n## git diff --stat HEAD -- <the 2fa5041 paths above>")
out = git("diff", "--stat", "HEAD", "--", *AT_2FA)
print(out if out else "(no output: none of these paths differs from HEAD)")

print("\n## orchestrator/state/runner/runner.log, lines 19, 22 and 28")
lines = (ROOT / "orchestrator/state/runner/runner.log").read_text(encoding="utf-8").splitlines()
for n in (19, 22, 28):
    print(n, lines[n - 1])
sys.exit(0)
