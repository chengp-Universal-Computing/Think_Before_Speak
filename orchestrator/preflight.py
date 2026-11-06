"""The mandatory preflight gates before the Cycle 05 launch (docs/directives/v3.1-cycle05-launch.md, section 2).

    python3 -m orchestrator.preflight --config orchestrator/config.cycle05.json --out orchestrator/state/runner/preflight.json

Each gate passes only on evidence, and the launch is allowed only if all nine pass:

1. permissions: the sandbox probe (``research/experiments/EXP-0051/sandbox_probe.json``, real
   ``claude -p`` sessions) has every action PASS, for the same profile the runner will use, and the
   configured agent command has no unsafe flag;
2. accounting: the usage-ledger tests and the fail-closed budget tests pass now;
3. crash and resume: the real SIGKILL exercise (``EXP-0051/sigkill.json``) passed every verdict
   **on the orchestrator code as it is now** (its recorded sha256 per file must match);
4. orphans: the same exercise found the agent supervised by its watchdog through the runner's kill
   and no agent process left, and the agent tests (watchdog deadline) pass now;
5. delivery: the exercise's push-failure verdicts passed, and the remote branch equals HEAD now;
6. configuration: one cycle of 12 hours labelled 5, on the stabilization branch, sandbox and
   trusted gate snapshot on, fail-closed usage, not the 48-hour configuration;
7. no next cycle: ``cycles`` is 1, and the test that runs a whole window and checks that nothing
   starts after it passes now;
8. authentication: no ``ANTHROPIC_API_KEY``, ``allow_api_key`` false, the probe's CLI reported
   ``apiKeySource: none`` (the subscription login), and ``claude --version`` runs;
9. record: a clean tree, HEAD pushed, and the starting commit and configuration hash written to
   the output file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from . import sandbox
from .runner import Runner, config_hash, load_config, Paths

REPO = Path(__file__).resolve().parents[1]
EVIDENCE = REPO / "research/experiments/EXP-0051"


def _tests(*names: str) -> tuple[bool, str]:
    cp = subprocess.run([sys.executable, "-m", "unittest", *names], cwd=REPO, capture_output=True, text=True,
                        env={k: v for k, v in os.environ.items() if k not in ("TBS_RUNNER_CHILD", "ANTHROPIC_API_KEY")})
    tail = (cp.stderr or cp.stdout).strip().splitlines()[-3:]
    return cp.returncode == 0, " | ".join(tail)


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True).stdout.strip()


def code_hashes() -> dict[str, str]:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((REPO / "orchestrator").glob("*.py"))}


def profile_shape(settings: dict[str, Any], repo_prefix: str) -> dict[str, Any]:
    """A sandbox profile with its repository prefix removed, to compare profiles across clones."""
    fs = settings["sandbox"]["filesystem"]
    rel = sorted(p[len(repo_prefix) + 1:] for p in fs["denyWrite"] if p.startswith(repo_prefix + "/"))
    return {"protected": rel, "network": settings["sandbox"]["network"],
            "flags": {k: settings["sandbox"][k] for k in ("enabled", "failIfUnavailable", "allowUnsandboxedCommands")},
            "denied_tools": sorted(d for d in settings["permissions"]["deny"] if not d.startswith(("Edit(", "Write(", "Read(")))}


def check(config_file: Path) -> dict[str, Any]:
    cfg = load_config(Paths(REPO), None, config_file)
    gates: dict[str, dict[str, Any]] = {}

    def gate(name: str, ok: bool, evidence: str) -> None:
        gates[name] = {"pass": bool(ok), "evidence": evidence}

    # 1. permissions
    probe_file = EVIDENCE / "sandbox_probe.json"
    probe = json.loads(probe_file.read_text()) if probe_file.exists() else None
    if probe:
        rows = probe["boundary"]["actions"]
        all_pass = all(r["verdict"] == "PASS" for r in rows)
        clone = probe["boundary"]["init"]["cwd"]
        clone = clone.removeprefix("/private") if clone.startswith("/private/var") else clone
        settings_repo = next((p.rsplit("/gates", 1)[0] for p in probe["settings"]["sandbox"]["filesystem"]["denyWrite"]
                              if p.endswith("/gates")), "")
        same = profile_shape(probe["settings"], settings_repo) == profile_shape(sandbox.agent_settings(REPO), str(REPO))
        problems = sandbox.command_problems(list(cfg["agent_command"]) + ["--settings", "x"])
        gate("1_permissions", all_pass and same and not problems and cfg.get("agent_sandbox"),
             f"probe {sum(r['verdict'] == 'PASS' for r in rows)}/{len(rows)} PASS; same profile as the runner's: {same}; "
             f"command problems: {problems}; agent_sandbox: {cfg.get('agent_sandbox')}")
    else:
        gate("1_permissions", False, f"no probe evidence at {probe_file}")
    # 2. accounting
    ok, tail = _tests("tests.test_usage_ledger", "tests.test_runner_v2.FailClosedUsage")
    gate("2_accounting", ok and cfg.get("usage_policy") == "stop", f"{tail}; usage_policy {cfg.get('usage_policy')}")
    # 3, 4, 5: the real process exercise, on the current code
    sk_file = EVIDENCE / "sigkill.json"
    sk = json.loads(sk_file.read_text()) if sk_file.exists() else None
    current = code_hashes()
    if sk:
        v = sk["verdicts"]
        same_code = sk.get("code_sha256") == current
        crash = [k for k in v if k.startswith(("the agent was running", "R4/R1", "every started", "one session record",
                                                  "session 1 was", "the usage ledger", "R5", "one unclean"))]
        gate("3_crash_resume", same_code and all(v[k] for k in crash),
             f"{sum(v[k] for k in crash)}/{len(crash)} crash verdicts PASS; evidence code == current code: {same_code}")
        ok_a, tail_a = _tests("tests.test_agent")
        orphan = [k for k in v if k.startswith(("R4: the agent and its watchdog", "no agent process is left"))]
        gate("4_orphans", same_code and all(v[k] for k in orphan) and ok_a,
             f"{sum(v[k] for k in orphan)}/{len(orphan)} orphan verdicts PASS; agent tests: {tail_a}")
        push = [k for k in v if k.startswith(("E9", "no commit was rewritten", "R2"))]
        remote = _git("ls-remote", "origin", f"refs/heads/{cfg['branch']}").split("\t")[0]
        head = _git("rev-parse", "HEAD")
        gate("5_delivery", same_code and all(v[k] for k in push) and remote == head,
             f"{sum(v[k] for k in push)}/{len(push)} delivery verdicts PASS; origin/{cfg['branch']} {remote[:10]} == HEAD {head[:10]}: {remote == head}")
    else:
        for g in ("3_crash_resume", "4_orphans", "5_delivery"):
            gate(g, False, f"no exercise evidence at {sk_file}")
    # 6. configuration
    want = {"cycles": 1, "cycle_hours": 12, "first_cycle": 5, "branch": "dev/tbs-stabilization-cycle-05",
            "agent_sandbox": True, "trusted_snapshot": True, "usage_policy": "stop", "allow_api_key": False}
    diffs = {k: cfg.get(k) for k, w in want.items() if cfg.get(k) != w}
    gate("6_configuration", not diffs and config_file.name != "config.json",
         f"config {config_file.name}: mismatches {diffs or 'none'}")
    # 7. no next cycle
    ok7, tail7 = _tests("tests.test_runner_v2.Authorization.test_one_twelve_hour_cycle_labelled_5_and_nothing_after")
    gate("7_no_next_cycle", cfg.get("cycles") == 1 and ok7, f"cycles {cfg.get('cycles')}; {tail7}")
    # 8. authentication
    key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    src = (probe or {}).get("boundary", {}).get("init", {}).get("apiKeySource")
    ver = subprocess.run(["claude", "--version"], capture_output=True, text=True)
    gate("8_authentication", not key and not cfg.get("allow_api_key") and src == "none" and ver.returncode == 0,
         f"ANTHROPIC_API_KEY set: {key}; allow_api_key: {cfg.get('allow_api_key')}; probe apiKeySource: {src}; "
         f"claude --version: {ver.stdout.strip()}")
    # 9. record
    dirty = _git("status", "--porcelain")
    head = _git("rev-parse", "HEAD")
    remote = _git("ls-remote", "origin", f"refs/heads/{cfg['branch']}").split("\t")[0]
    gate("9_record", not dirty and remote == head, f"tree clean: {not dirty}; HEAD {head} pushed: {remote == head}")
    return {
        "schema": "tbs.preflight-c05/1", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "start_commit": head, "branch": cfg["branch"], "config_file": str(config_file),
        "config_sha256": hashlib.sha256(config_file.read_bytes()).hexdigest(), "config_hash": config_hash(cfg),
        "orchestrator_code_sha256": current, "gates": gates, "all_pass": all(g["pass"] for g in gates.values()),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--config", type=Path, default=REPO / "orchestrator/config.cycle05.json")
    ap.add_argument("--out", type=Path, default=REPO / "orchestrator/state/runner/preflight.json")
    a = ap.parse_args(argv)
    rec = check(a.config.resolve())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    for name, g in rec["gates"].items():
        print("PASS" if g["pass"] else "FAIL", name, "-", g["evidence"])
    print("ALL PASS" if rec["all_pass"] else "PREFLIGHT FAILED: do not launch")
    return 0 if rec["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
