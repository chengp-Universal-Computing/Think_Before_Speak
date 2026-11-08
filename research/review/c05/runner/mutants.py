"""U1 negative controls for the runner review (topic `runner`, Cycle 05).

Each mutant re-introduces one v1 defect (or removes one v2 repair) in its own disposable clone of
the reviewer's clone of bf3ad7f under $TMPDIR/c05rev-runner/mut/<id>, then runs the tests that
should guard it. A mutant is KILLED when those tests fail, SURVIVED when they still pass.
The real repository is never touched.

    python3 research/review/c05/runner/mutants.py > research/review/c05/runner/mutants.out 2>&1
"""
from __future__ import annotations

import concurrent.futures as cf
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(os.environ["TMPDIR"]) / "c05rev-runner"
CLONE = BASE / "clone"
MUT = BASE / "mut"
RUNNER = "orchestrator/runner.py"
GITOPS = "orchestrator/gitops.py"
DRILL = ["tests.test_exp_0051_runner_drill"]
DELIV = ["tests.test_runner_v2.Delivery"]
NAMED = ["tests.test_runner_v2", "tests.test_runner", "tests.test_agent", "tests.test_gitops",
         "tests.test_supervisor", "tests.test_exp_0051_runner_drill"]

E7_OLD_A = ('                rec["integrated"] = "committed"\n'
            '                self.state["pending_push"] = True\n'
            '                self._save()  # E7: recorded before the push\n')
E7_NEW_A = ('                self.state["pending_push"] = True\n'
            '                self._save()  # E7: recorded before the push\n')
E7_OLD_B = ('sha=sha)\n'
            '            self._push(f"session {n}")\n'
            '            return "committed"\n')
E7_NEW_B = ('sha=sha)\n'
            '                self._push(f"session {n}")\n'
            '                rec["integrated"] = "committed"  # MUTANT E7: set only after the push returns\n'
            '                return "committed"\n'
            '            self._push(f"session {n}")\n'
            '            return "committed"\n')

# id: (defect, description, [(file, old, new), ...], tests)
MUTANTS = {
    "R1": ("R1", "the session number and inflight record are not saved before the agent starts",
           [(RUNNER, "        self._save()  # R1: the number is taken before anything can fail\n",
             "        pass  # MUTANT R1\n")], DRILL),
    "R2a": ("R2", "a local-only tag is treated as a conflict and never pushed (v1 behaviour)",
            [(GITOPS, '        elif local != commit:\n            raise GitError(f"tag {tag} exists locally at {local[:10]}, not {commit[:10]}; not moved")\n',
              '        else:  # MUTANT R2a\n            raise GitError(f"tag {tag} exists locally; not moved")\n')],
            DRILL + DELIV + ["tests.test_gitops"]),
    "R2b": ("R2", "a failed tag push is not queued for retry (no pending_tags entry)",
            [(RUNNER, "                        pend.append({\"tag\": tag, \"commit\": c[\"checkpoint_commit\"], \"message\": msg, \"cycle\": k})\n",
              "                        pass  # MUTANT R2b\n")], DRILL + DELIV),
    "R3a": ("R3", "an unpushed candidate branch is not queued for retry",
            [(RUNNER, '                self.state.setdefault("pending_candidates", []).append(cand)\n',
              '                pass  # MUTANT R3a\n')], DRILL + DELIV),
    "R3b": ("R3", "the failed verdict and candidate name are not saved before the candidate commit",
            [(RUNNER, "            self._save()  # R3: the verdict is on disk before any commit\n",
              "            pass  # MUTANT R3b (1)\n"),
             (RUNNER, "            self._save()  # R3: the branch name is on disk before the checkout\n",
              "            pass  # MUTANT R3b (2)\n")], DRILL + DELIV),
    "R4": ("R4", "a resumed runner does not wait for a live agent group (it collects at once and goes on)",
           [(RUNNER, "        if pid and self._is_our_watchdog(pid, inf):\n", "        if False:  # MUTANT R4\n")], NAMED),
    "R5": ("R5", "the resume pause starts at the last heartbeat on disk, ignoring later session ends",
           [(RUNNER, '        last = max([float(self.state.get("last_heartbeat") or now)]\n'
                     '                   + [float(s.get("ended_at") or 0) for s in self.state["sessions"]])\n',
             '        last = float(self.state.get("last_heartbeat") or now)  # MUTANT R5\n')], DRILL),
    "E6": ("E6", "a re-run re-takes the work commit from HEAD (after the checkpoint commit)",
           [(RUNNER, '        if "work_commit" not in c:\n', '        if True:  # MUTANT E6\n')], DRILL),
    "E7": ("E7", "`integrated` is set only after the push returns (v1 order)",
           [(RUNNER, E7_OLD_A, E7_NEW_A), (RUNNER, E7_OLD_B, E7_NEW_B)], DRILL),
    "E9a": ("E9", "a run whose status is terminal returns at once without retrying pending pushes",
            [(RUNNER, "                if self._pending():\n                    self._deliver()\n",
              "                if False:  # MUTANT E9a\n                    self._deliver()\n")], DELIV),
    "E9b": ("E9", "final delivery makes one attempt (no bounded retry)",
            [(RUNNER, '        attempts = int(self.cfg["final_push_attempts"]) if final else 1\n',
              '        attempts = 1  # MUTANT E9b\n')], DELIV),
    "E9c": ("E9", "a later delivery does not overwrite delivery: pending (EXP-0051 run-1 defect)",
            [(RUNNER, '        self.state["delivery"] = "verified" if delivered else "pending"\n',
              '        self.state.setdefault("delivery", "verified" if delivered else "pending")  # MUTANT E9c\n')], DELIV),
}


def sh(cmd: list[str], cwd: Path, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def one(mid: str) -> tuple[str, str, str, float, str]:
    t0 = time.time()
    d = MUT / mid
    if d.exists():
        shutil.rmtree(d)
    cp = sh(["git", "clone", "-q", str(CLONE), str(d)], BASE)
    if cp.returncode != 0:
        return mid, "ERROR", "clone failed: " + cp.stderr[-300:], time.time() - t0, ""
    if mid == "baseline":
        tests = sorted(set(NAMED + DRILL + DELIV))
    else:
        _, _, edits, tests = MUTANTS[mid]
        for f, old, new in edits:
            p = d / f
            text = p.read_text()
            if text.count(old) != 1:
                return mid, "ERROR", f"pattern found {text.count(old)} times in {f}", time.time() - t0, ""
            p.write_text(text.replace(old, new))
        diff = sh(["git", "diff", "--stat"], d).stdout.strip().splitlines()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cp = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=d, capture_output=True, text=True,
                        timeout=1500, env=env)
    log = BASE / f"mut_{mid}.log"
    log.write_text(cp.stdout + cp.stderr)
    tail = [l for l in (cp.stdout + cp.stderr).splitlines() if l.startswith(("Ran ", "OK", "FAILED", "FAIL:", "ERROR:"))]
    verdict = ("PASS(baseline)" if cp.returncode == 0 else "FAIL(baseline)") if mid == "baseline" else (
        "KILLED" if cp.returncode != 0 else "SURVIVED")
    return mid, verdict, " | ".join(tail)[:900], time.time() - t0, " ".join(tests)


def main() -> int:
    MUT.mkdir(parents=True, exist_ok=True)
    head = sh(["git", "rev-parse", "HEAD"], CLONE).stdout.strip()
    print(f"clone HEAD {head}; started {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", flush=True)
    ids = ["baseline", *MUTANTS]
    with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("MUT_WORKERS", "6"))) as ex:
        for mid, verdict, tail, secs, tests in ex.map(one, ids):
            what = "" if mid == "baseline" else f"[{MUTANTS[mid][0]}] {MUTANTS[mid][1]}"
            print(f"{mid}: {verdict} ({secs:.0f}s) {what}\n    tests: {tests}\n    {tail}", flush=True)
    print(f"ended {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
