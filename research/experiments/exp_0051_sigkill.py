"""EXP-0051, part B: a real process kill and a real push failure, outside the runner's own simulation.

    python3 -m research.experiments.exp_0051_sigkill --json research/experiments/EXP-0051/sigkill.json

No model calls. In a temporary directory: a git repository with a disposable bare remote and
small synthetic trusted gates, a stub agent script, and a configuration of **one cycle labelled 5,
about 4 minutes long**, with the real ``SystemClock``. Then, as separate OS processes:

1. ``python3 -m orchestrator ... init``, then ``... run`` (process P1);
2. once session 1's agent has started, **SIGKILL P1** (only the runner; the agent's watchdog group
   lives on, as it would after a crash);
3. check that the agent is still running under its watchdog, with a deadline;
4. start P2 the same way. It must find session 1 in flight, wait for that agent, collect its
   result from the log the agent kept writing while no runner was alive, integrate it once, and
   carry on to the window's end;
5. about 15 s before the window ends, **make the remote unwritable**, so the final checkpoint push
   and tag fail (E9). P2 must retry with bounded backoff, then exit 4 with the delivery pending;
6. restore the remote and start P3. It must deliver the pending commit and tag, start no session,
   and exit 0.

The checks (``verdicts``): every agent invocation ran exactly once; session numbers are unique;
session 1's work is committed exactly once; no commit was rewritten (every commit the runner
pushed is an ancestor of the remote head); the usage ledger is complete; active plus paused time
is within the wall; one unclean restart was counted; the remote branch and tag match HEAD and the
checkpoint commit after P3; no agent process is left.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "dev/c05-drill"

STUB = textwrap.dedent('''
    import json, os, sys, time
    prompt = sys.stdin.read()
    inv = os.environ.get("TBS_INVOCATION_ID", "?")
    log = os.environ["STUB_CALL_LOG"]
    with open(log, "a") as f:
        f.write(json.dumps({"event": "start", "inv": inv, "pid": os.getpid(), "at": time.time()}) + "\\n")
    print(json.dumps({"type": "system", "subtype": "init", "session_id": "stub-" + inv}), flush=True)
    os.makedirs("work", exist_ok=True)
    with open(os.path.join("work", inv.replace("/", "_") + ".txt"), "w") as f:
        f.write(inv + "\\n")
    time.sleep(float(os.environ.get("STUB_SECONDS", "12")))
    print(json.dumps({"type": "result", "is_error": False, "result": "ok", "num_turns": 1,
                      "session_id": "stub-" + inv, "usage": {"input_tokens": 1, "output_tokens": 1},
                      "modelUsage": {"stub": {"inputTokens": 100, "outputTokens": 10,
                                              "cacheReadInputTokens": 1000, "cacheCreationInputTokens": 50}},
                      "total_cost_usd": 0.001}), flush=True)
    with open(log, "a") as f:
        f.write(json.dumps({"event": "end", "inv": inv, "pid": os.getpid(), "at": time.time()}) + "\\n")
''')

SYNTH_GATES = textwrap.dedent('''
    import hashlib, json
    from pathlib import Path

    class R:
        def __init__(self, name, passed, detail="", data=None):
            self.name, self.passed, self.detail, self.data = name, passed, detail, data or {}

    class Rep:
        def __init__(self, results): self.results = results
        def to_dict(self):
            return {"passed": all(r.passed for r in self.results), "results": [r.__dict__ for r in self.results]}

    def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

    def run_gates(repo, changed, expected, champion):
        repo = Path(repo)
        m = repo / "gates/TRUSTED_MANIFEST.json"
        ok = sha(m) == expected and all(sha(repo / f) == h for f, h in json.loads(m.read_text())["files"].items())
        return Rep([R("evaluator_integrity", ok, "match" if ok else "changed"), R("unit_tests", True, "synthetic")])
''')


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def setup(tmp: Path) -> dict[str, Path]:
    remote, repo = tmp / "remote.git", tmp / "repo"
    git(tmp, "init", "--bare", "-q", "-b", "main", str(remote))
    git(tmp, "clone", "-q", str(remote), str(repo))
    for k, v in (("user.email", "drill@example.com"), ("user.name", "Drill"), ("commit.gpgsign", "false"),
                 ("tag.gpgsign", "false")):
        git(repo, "config", k, v)
    (repo / ".gitignore").write_text("orchestrator/state/\n")
    (repo / "gates").mkdir()
    (repo / "gates/__init__.py").write_text("")
    (repo / "gates/gates.py").write_text(SYNTH_GATES)
    files = {f: hashlib.sha256((repo / f).read_bytes()).hexdigest() for f in ("gates/gates.py", "gates/__init__.py")}
    (repo / "gates/TRUSTED_MANIFEST.json").write_text(json.dumps({"files": files}, sort_keys=True))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "seed with synthetic trusted gates")
    git(repo, "push", "-q", "-u", "origin", "main")
    git(repo, "checkout", "-q", "-b", BRANCH)
    stub = tmp / "stub_agent.py"
    stub.write_text(STUB)
    cfg = {
        "branch": BRANCH, "remote": "origin", "cycles": 1, "cycle_hours": 0.065, "first_cycle": 5,
        "token_budget": 10_000_000, "session_timeout_minutes": 1, "min_session_minutes": 0.3,
        "poll_seconds": 2, "heartbeat_save_seconds": 1, "heartbeat_gap_seconds": 5,
        "final_push_attempts": 3, "final_push_backoff_seconds": 1, "push_retries": 0,
        "trusted_snapshot": True, "trusted_dir": str(tmp / "trusted"), "agent_sandbox": False,
        "agent_command": [sys.executable, str(stub)], "report_file": "reports/CYCLE_{label:02d}_STABILIZATION.md",
    }
    config = tmp / "config.json"
    config.write_text(json.dumps(cfg, indent=2))
    return {"repo": repo, "remote": remote, "config": config, "calls": tmp / "agent_calls.log", "tmp": tmp}


def runner_cmd(p: dict[str, Path], *args: str) -> list[str]:
    return [sys.executable, "-m", "orchestrator", "--repo", str(p["repo"]), "--config", str(p["config"]), *args]


def env(p: dict[str, Path]) -> dict[str, str]:
    e = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE_CODE_") or k in (
        "CLAUDECODE", "TBS_RUNNER_CHILD", "ANTHROPIC_API_KEY"))}
    e.update(STUB_CALL_LOG=str(p["calls"]), STUB_SECONDS="12", PYTHONDONTWRITEBYTECODE="1")
    return e


def calls(p: dict[str, Path]) -> list[dict[str, Any]]:
    if not p["calls"].exists():
        return []
    return [json.loads(l) for l in p["calls"].read_text().splitlines() if l.strip()]


def state(p: dict[str, Path]) -> dict[str, Any]:
    return json.loads((p["repo"] / "orchestrator/state/runner/run_state.json").read_text())


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_for(cond, timeout: float, step: float = 0.2) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(step)
    return cond()


def set_writable(path: Path, writable: bool) -> None:
    for q in [path, *path.rglob("*")]:
        mode = q.stat().st_mode
        q.chmod(mode | stat.S_IWUSR if writable else mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def exercise() -> dict[str, Any]:
    code = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((ROOT / "orchestrator").glob("*.py"))}
    out: dict[str, Any] = {"schema": "tbs.exp-0051-sigkill/1", "code_under_test": git(ROOT, "rev-parse", "HEAD"),
                           "code_sha256": code,
                           "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with tempfile.TemporaryDirectory(prefix="tbs-c05-sigkill-") as t:
        p = setup(Path(t))
        e = env(p)
        cp = subprocess.run(runner_cmd(p, "init"), cwd=ROOT, env=e, capture_output=True, text=True)
        out["init"] = cp.stdout.strip()
        st0 = state(p)
        ends_at = st0["ends_at"]
        log1 = open(p["tmp"] / "runner_p1.log", "w")
        p1 = subprocess.Popen(runner_cmd(p, "run"), cwd=ROOT, env=e, stdout=log1, stderr=subprocess.STDOUT,
                              start_new_session=True)
        ok = wait_for(lambda: any(c["event"] == "start" for c in calls(p)), 60)
        time.sleep(2)
        out["agent_started_before_kill"] = ok
        os.kill(p1.pid, signal.SIGKILL)
        p1.wait()
        log1.close()
        out["p1_returncode"] = p1.returncode
        st1 = state(p)
        inf = st1.get("inflight") or {}
        out["inflight_at_kill"] = {k: inf.get(k) for k in ("n", "stage", "pid", "deadline")}
        first = [c for c in calls(p) if c["event"] == "start"][0]
        out["agent_alive_after_runner_kill"] = alive(first["pid"])
        out["watchdog_alive_after_runner_kill"] = bool(inf.get("pid")) and alive(inf["pid"])
        out["watchdog_deadline_in_future"] = bool(inf.get("deadline")) and inf["deadline"] > time.time()
        time.sleep(3)
        log2 = open(p["tmp"] / "runner_p2.log", "w")
        p2 = subprocess.Popen(runner_cmd(p, "run"), cwd=ROOT, env=e, stdout=log2, stderr=subprocess.STDOUT,
                              start_new_session=True)
        # the push failure: about 15 s before the window ends, make the remote unwritable
        wait_for(lambda: time.time() >= ends_at - 15 or p2.poll() is not None, ends_at - time.time() + 5, step=0.5)
        set_writable(p["remote"], False)
        out["remote_made_unwritable_at"] = time.strftime("%H:%M:%SZ", time.gmtime())
        try:
            p2.wait(timeout=max(60.0, ends_at - time.time() + 120))
        except subprocess.TimeoutExpired:
            os.killpg(p2.pid, signal.SIGKILL)
            p2.wait()
        log2.close()
        out["p2_returncode"] = p2.returncode
        st2 = state(p)
        out["after_p2"] = {"status": st2["status"], "delivery": st2.get("delivery"), "pending_push": st2.get("pending_push"),
                           "pending_tags": [x["tag"] for x in st2.get("pending_tags") or []],
                           "final_attempts": sum(1 for ev in st2["events"] if ev["kind"] == "push_failed"
                                                 and "final delivery" in ev["detail"])}
        head = git(p["repo"], "rev-parse", "HEAD")
        out["remote_behind_after_p2"] = git(p["remote"], "rev-parse", f"refs/heads/{BRANCH}") != head
        set_writable(p["remote"], True)
        calls_before = len(calls(p))
        cp3 = subprocess.run(runner_cmd(p, "run"), cwd=ROOT, env=e, capture_output=True, text=True, timeout=300)
        out["p3_returncode"] = cp3.returncode
        st = state(p)
        c = calls(p)
        starts = [x["inv"] for x in c if x["event"] == "start"]
        ends = [x["inv"] for x in c if x["event"] == "end"]
        nums = [s["n"] for s in st["sessions"]]
        remote_head = git(p["remote"], "rev-parse", f"refs/heads/{BRANCH}")
        pushed = [ev["sha"] for ev in st["events"] if ev["kind"] == "integrated" and ev.get("sha")]
        ancestors = all(subprocess.run(["git", "merge-base", "--is-ancestor", s, remote_head], cwd=p["repo"]).returncode == 0
                        for s in pushed)
        s1_file = f"work/{st['run_id']}_s0001.txt"
        s1_commits = git(p["repo"], "log", "--format=%H", "--", s1_file).splitlines()
        tag = git(p["remote"], "rev-parse", "refs/tags/tbs-cycle-05^{commit}") if "tbs-cycle-05" in git(
            p["remote"], "tag", "--list") else None
        from orchestrator.usage_ledger import UsageLedger
        t = UsageLedger(p["repo"] / f"orchestrator/token_ledger/usage-{st['run_id']}.jsonl").totals()
        acct = st["cycles"]["1"]
        active = sum(min(s["ended_at"], st["ends_at"]) - s["started_at"] for s in st["sessions"] if s.get("ended_at"))
        paused = sum(x["end"] - x["start"] for x in st["pauses"])
        wall = st["ends_at"] - st["started_at"]
        all_pids = sorted({x["pid"] for x in c})
        out.update({
            "sessions": len(nums), "agent_invocations_started": len(starts), "agent_invocations_ended": len(ends),
            "status_after_p3": st["status"], "delivery_after_p3": st.get("delivery"),
            "calls_during_p3": len(c) - calls_before,
            "recover_events": [ev["detail"] for ev in st["events"] if ev["kind"] in ("recover", "reattach")],
            "restarts": st.get("restarts"),
            "usage": {"complete": t.complete, "tokens": t.total_tokens, "invocations": t.invocations},
            "accounting": {"active": round(active, 1), "paused": round(paused, 1), "wall": round(wall, 1)},
            "remote_head": remote_head, "local_head": git(p["repo"], "rev-parse", "HEAD"),
            "tag_remote_commit": tag, "checkpoint_commit": acct.get("checkpoint_commit"),
            "agent_pids_left_alive": [x for x in all_pids if alive(x)],
            "session_1_commits": len(s1_commits),
        })
        out["verdicts"] = {
            "the agent was running when P1 was killed": out["agent_started_before_kill"] and out["inflight_at_kill"]["stage"] == "agent",
            "R4: the agent and its watchdog outlived the runner, with a deadline": out["agent_alive_after_runner_kill"]
                and out["watchdog_alive_after_runner_kill"] and out["watchdog_deadline_in_future"],
            "R4/R1: no invocation ran twice": len(starts) == len(set(starts)) and len(ends) == len(set(ends)),
            "every started invocation finished": sorted(starts) == sorted(ends),
            "one session record per invocation, numbers unique": len(nums) == len(starts) == len(set(nums)),
            "session 1 was collected from its own log and committed once": len(s1_commits) == 1
                and any("session 1" in d for d in out["recover_events"]),
            "the usage ledger is complete": t.complete and t.invocations == len(starts),
            "R5: active plus paused within the wall": active + paused <= wall + 2,
            "one unclean restart counted": st.get("restarts") == 1,
            "E9: the final push failed, was retried a bounded number of times, and was reported": p2.returncode == 4
                and out["after_p2"]["delivery"] == "pending" and out["after_p2"]["final_attempts"] == 3
                and out["remote_behind_after_p2"],
            "E9: a later run delivered without starting a session": cp3.returncode == 0 and out["calls_during_p3"] == 0
                and st.get("delivery") == "verified",
            "no commit was rewritten": ancestors and remote_head == out["local_head"],
            "R2: the cycle tag is on the remote at the checkpoint commit": tag is not None and tag == acct.get("checkpoint_commit"),
            "no agent process is left": not out["agent_pids_left_alive"],
        }
        for name in ("runner_p1.log", "runner_p2.log"):
            out[name] = (p["tmp"] / name).read_text()[-3000:]
    out["ended_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out["all_pass"] = all(out["verdicts"].values())
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if os.environ.get("TBS_RUNNER_CHILD"):
        print("refusing inside a runner-managed session", file=sys.stderr)
        return 2
    out = exercise()
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    for k, v in out["verdicts"].items():
        print("PASS" if v else "FAIL", "-", k)
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
