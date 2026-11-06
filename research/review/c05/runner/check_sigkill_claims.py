"""F1/F2: compare the SIGKILL exercise's claims (audit §3, EXP-0051 §B) with the committed result file.

    cd "$TMPDIR/c05rev-runner/clone" && python3 <this file> > <review folder>/check_sigkill_claims.out 2>&1

Reads the reviewer's clone of bf3ad7f only.
"""
import hashlib
import json
import subprocess

F = "research/experiments/EXP-0051/sigkill.json"
run = lambda *a: subprocess.run(list(a), capture_output=True, text=True).stdout
print("commits that changed", F, ":", run("git", "log", "--format=%h", "--", F).split())
j = json.loads(run("git", "show", f"bf3ad7f:{F}"))
print("file says: started", j["started_at"], "ended", j["ended_at"], "remote unwritable at", j["remote_made_unwritable_at"],
      "accounting", j["accounting"], "code_under_test", j["code_under_test"][:7])
print("audit/EXP-0051 say: run 2 2026-11-06T05:55:01Z to 05:59:01Z; remote unwritable 05:58:41Z; active 206.6 s")
for k, claim in (("p1_returncode", -9), ("sessions", 17), ("agent_invocations_started", 17), ("p2_returncode", 4),
                 ("p3_returncode", 0), ("calls_during_p3", 0), ("restarts", 1)):
    print(f"  {k}: file {j[k]} claim {claim} -> {'match' if j[k] == claim else 'MISMATCH'}")
print("  final attempts: file", j["after_p2"]["final_attempts"], "claim 3; delivery after p2", j["after_p2"]["delivery"],
      "after p3", j["delivery_after_p3"], "; usage", j["usage"])
print("  verdicts passing:", sum(map(bool, j["verdicts"].values())), "of", len(j["verdicts"]))
rec = j["code_sha256"]
for ref in ("1837fa6", "b0d4cd6", "bf3ad7f"):
    names = [n for n in run("git", "ls-tree", "--name-only", ref, "orchestrator/").split() if n.endswith(".py")]
    differ = [n.split("/")[-1] for n in names
              if rec.get(n.split("/")[-1]) != hashlib.sha256(subprocess.run(["git", "show", f"{ref}:{n}"], capture_output=True).stdout).hexdigest()]
    print(f"recorded code hashes vs {ref}: {len(names) - len(differ)} of {len(names)} equal; differ: {differ}")
