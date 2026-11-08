"""EXP-0051, part D: one real session through the real runner, end to end, on a disposable clone.

    python3 -m research.experiments.exp_0051_e2e_smoke --json research/experiments/EXP-0051/e2e_smoke.json

A disposable clone of HEAD pushing to a disposable bare remote. The runner (``python3 -m
orchestrator ... run --max-sessions 1``, the real code and the real ``claude -p``) runs one session
with the Cycle 05 profile (sandbox settings, ``stream-json``, an assigned ``--session-id``, a
spending cap) but a smaller model, a 15-minute limit and a small task (one file, and the full test
suite run inside the sandbox), then gates the session's
work with the **real trusted gates** from the trusted commit's snapshot, commits and pushes it.

Checks: the agent got ``--settings`` with the sandbox profile and ``--session-id``; the session id
the CLI reported equals the one assigned; its usage is ``final`` from ``modelUsage``; the gates ran
from the snapshot and passed; the commit reached the disposable remote and equals HEAD; the
usage ledger is complete; the task's file is in the commit. Costs one short model session.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]

PROMPT = """This is a short smoke test of the runner, not a work session. Do exactly this and nothing else:
1. Write the single line `smoke ok {run_id}` to the file research/experiments/C05/smoke_ok.txt (create the folder if needed).
2. Run this one shell command with the Bash tool, exactly as written, and wait for it (about 6 minutes):
   python3 -m unittest discover -s tests -t . > orchestrator/state/c05_suite.txt 2>&1; tail -3 orchestrator/state/c05_suite.txt
3. Write the single line `Smoke test of runner v2 ({run_id})` to orchestrator/state/commit_message.txt.
4. Reply with the word DONE and the three lines step 2 printed.
"""


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def call_row(result: dict, session_id: str, model: str, what: str) -> dict:
    """One call_costs row for a real ``claude -p`` session (research/experiments/call_costs.py counts
    ``rows[]``): cost from the result's ``total_cost_usd`` (a list-price estimate), input counted with
    the cache as the EXP drivers did (input + cache writes + cache reads), output from ``modelUsage``."""
    mu = (result or {}).get("modelUsage") or {}
    inp = sum(int(u.get(k) or 0) for u in mu.values() for k in ("inputTokens", "cacheCreationInputTokens",
                                                                 "cacheReadInputTokens"))
    out = sum(int(u.get("outputTokens") or 0) for u in mu.values())
    cost = result.get("total_cost_usd") if result else None
    return {"what": what, "session_id": session_id, "model": model,
            "cost_usd": float(cost) if isinstance(cost, (int, float)) else 0.0,
            "input_tokens": inp, "output_tokens": out,
            "error": None if result and not result.get("is_error") else "no result or an error result"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    a = ap.parse_args(argv)
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("TBS_RUNNER_CHILD"):
        print("refusing: ANTHROPIC_API_KEY or TBS_RUNNER_CHILD is set", file=sys.stderr)
        return 2
    base = json.loads((ROOT / "orchestrator/config.cycle05.json").read_text())
    out: dict[str, Any] = {"schema": "tbs.exp-0051-e2e/1", "head": git(ROOT, "rev-parse", "HEAD"),
                           "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with tempfile.TemporaryDirectory(prefix="tbs-c05-e2e-") as t:
        tmp = Path(t)
        clone, remote = tmp / "clone", tmp / "remote.git"
        git(tmp, "clone", "-q", "--no-hardlinks", str(ROOT), str(clone))
        git(tmp, "init", "-q", "--bare", str(remote))
        git(clone, "remote", "set-url", "origin", str(remote))
        branch = base["branch"]
        git(clone, "checkout", "-q", branch)
        git(clone, "push", "-q", "-u", "origin", branch)
        (clone / "orchestrator/state").mkdir(parents=True, exist_ok=True)
        prompt_file = tmp / "smoke_prompt.md"
        prompt_file.write_text(PROMPT)
        cfg = dict(base)
        cmd = list(base["agent_command"])
        cmd[cmd.index("--model") + 1] = a.model
        cmd[cmd.index("--effort") + 1] = "low"
        cfg.update({"agent_command": cmd, "session_timeout_minutes": 15, "min_session_minutes": 1,
                    "max_budget_usd_per_session": 2, "prompt_file": str(prompt_file), "keep_awake": False,
                    "trusted_dir": str(tmp / "trusted"), "_about": "e2e smoke test (EXP-0051 part D)"})
        config = tmp / "config.json"
        config.write_text(json.dumps(cfg, indent=2))
        env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE_CODE_") or k in (
            "CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT", "AI_AGENT", "ANTHROPIC_API_KEY", "TBS_RUNNER_CHILD"))}
        run = [sys.executable, "-m", "orchestrator", "--repo", str(clone), "--config", str(config)]
        out["init"] = subprocess.run(run + ["init"], cwd=ROOT, env=env, capture_output=True, text=True).stdout.strip()
        t0 = time.time()
        cp = subprocess.run(run + ["run", "--max-sessions", "1"], cwd=ROOT, env=env, capture_output=True, text=True,
                            timeout=1800)
        out["run_seconds"] = round(time.time() - t0, 1)
        out["run_returncode"] = cp.returncode
        out["run_stdout_tail"] = cp.stdout[-1500:]
        st = json.loads((clone / "orchestrator/state/runner/run_state.json").read_text())
        s1 = st["sessions"][0]
        rec = json.loads((clone / "orchestrator/state/runner/sessions/session_0001.json").read_text())
        prompt_seen = (clone / "orchestrator/state/runner/agent/s0001/prompt.txt").read_text()
        gates_file = clone / "orchestrator/state/runner/sessions/session_0001_gates.json"
        gates = json.loads(gates_file.read_text()) if gates_file.exists() else None
        sys.path.insert(0, str(ROOT))
        from orchestrator.usage_ledger import UsageLedger
        totals = UsageLedger(clone / f"orchestrator/token_ledger/usage-{st['run_id']}.jsonl").totals()
        head = git(clone, "rev-parse", "HEAD")
        remote_head = git(remote, "rev-parse", f"refs/heads/{branch}")
        files = git(clone, "show", "--name-only", "--format=", "HEAD").splitlines()
        from orchestrator.usage_sources import results as _results
        agent_out = (clone / "orchestrator/state/runner/agent/s0001/stdout.jsonl").read_text(errors="replace")
        found = _results(agent_out)
        out["rows"] = [call_row(found[-1] if found else {}, s1.get("session_id") or "", a.model,
                                "e2e smoke: one session through the runner")]
        suite = clone / "orchestrator/state/c05_suite.txt"
        suite_tail = suite.read_text(errors="replace").strip().splitlines()[-3:] if suite.exists() else []
        settings = sorted((tmp / "trusted").rglob("agent_settings.json"))
        snap = sorted((tmp / "trusted").rglob(".complete"))
        out.update({
            "session": {k: s1.get(k) for k in ("n", "ok", "exit_code", "timed_out", "integrated", "session_id")},
            "cli_session_id": rec.get("session_id"), "usage_source": rec.get("usage_source"),
            "usage_complete": rec.get("usage_complete"), "cost_usd_estimate": rec.get("cost_usd"),
            "usage_totals": totals.to_dict(), "gates": gates and {"passed": gates["passed"],
                                                                   "results": [(r["name"], r["passed"]) for r in gates["results"]]},
            "settings_written": [str(p.relative_to(tmp)) for p in settings], "snapshot": [str(p.relative_to(tmp)) for p in snap],
            "clone_head": head, "remote_head": remote_head, "commit_files": files,  # "head" stays the code under test
            "events": [f"{e['kind']}: {e['detail'][:160]}" for e in st["events"]][-12:],
            "prompt_chars": len(prompt_seen), "suite_in_sandbox_tail": suite_tail,
        })
        out["checks"] = {
            "the CLI used the assigned session id": rec.get("session_id") == s1.get("session_id"),
            "usage is final, from modelUsage": rec.get("usage_source") == "cli_result.modelUsage" and rec.get("usage_complete") is True,
            "the usage ledger is complete": totals.complete and totals.invocations == 1,
            "the sandbox settings file was written outside the clone": bool(settings),
            "the gates ran from the trusted snapshot and passed": bool(snap) and bool(gates) and gates["passed"],
            "the session's work was committed": s1.get("integrated") == "committed" and "research/experiments/C05/smoke_ok.txt" in files,
            "the commit reached the remote and equals HEAD": head == remote_head,
            "the run exited 0": cp.returncode == 0,
            "the full test suite passes inside the agent sandbox": any(l.startswith("OK") for l in suite_tail),
        }
    out["ended_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out["all_pass"] = all(out["checks"].values())
    a.json.parent.mkdir(parents=True, exist_ok=True)
    a.json.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    for k, v in out["checks"].items():
        print("PASS" if v else "FAIL", "-", k)
    print("cost estimate USD", out["cost_usd_estimate"], "| run seconds", out["run_seconds"])
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
