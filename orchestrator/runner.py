"""Persistent cycle runner for TBS autonomous development (runner v2, Cycle 05).

Launch it from a supervisor that outlives any terminal (``orchestrator/supervisor.py`` installs a
user launchd job), so it outlives every Claude Code session:

    python -m orchestrator --config orchestrator/config.cycle05.json init       # pins start, trusted commit
    python -m orchestrator --config orchestrator/config.cycle05.json run        # runs / resumes to the window end
    python -m orchestrator --config orchestrator/config.cycle05.json status
    python -m orchestrator --config orchestrator/config.cycle05.json stop       # graceful, after this session
    python -m orchestrator --config orchestrator/config.cycle05.json reconcile  # close open usage from transcripts

Time model: cycle k covers [start + h*(k-1), start + h*k) of wall-clock time from the recorded
start. The run ends at ``start + cycles * h``, or at ``authorized_until`` if that is earlier, no
matter what. Time the runner was not running still passes; it is recorded as paused time, not
claimed as work, and never extends the window. After the last cycle nothing starts.

Repairs over the 48-hour run's runner (frozen as ``orchestrator/controls/runner_c04``; EXP-0038
found the defects, EXP-0051 tests the repairs):

- **R1** a session's number and invocation id are saved before the agent starts, so a resumed
  runner never reuses them;
- **R2** a cycle tag that exists only locally is pushed (never moved), and an unpushed tag is
  retried;
- **R3** a failed-gates verdict and the candidate branch name are saved before the candidate
  commit, and unpushed candidate branches are retried;
- **R4** the agent runs under ``orchestrator/watchdog.py``, in its own process group with its own
  deadline. A resumed runner waits for (or collects) a session still in flight instead of starting
  a second agent in the same tree;
- **R5** the heartbeat is saved at every loop pass and during every wait, and a resume's pause
  starts after the last recorded activity, so active plus paused time never exceeds the wall;
- **E6** a cycle's work commit is saved before its checkpoint commit and reused by a re-run;
- **E7** a session's integration result is saved right after its commit, before the push;
- **E9** pending pushes (branch, tags, candidates) are retried with bounded backoff before the run
  reports completion. If they still fail, ``status`` says so, ``main`` exits 4, and a later
  ``run`` retries only them.

Also new: the durable usage ledger with fail-closed budget control (``orchestrator/usage_ledger.py``);
gates run from a snapshot of the trusted commit outside the working tree, with the manifest hash
re-derived from git; the agent's sandbox profile (``orchestrator/sandbox.py``); a configuration
hash fixed at ``init``; a cap on restarts; and a finish request a session can file when no useful
work is left, so the window is not filled with work for its own sake.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import os
import re
import signal
import subprocess
import sys
import tarfile
import io
import traceback
import uuid
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, Callable

from . import sandbox
from .agent import SessionResult, collect, group_alive, kill_group, run_session
from .clock import SystemClock, iso, parse_iso
from .gitops import Git, GitError
from .ledger import TokenLedger, total_tokens
from .state import RunLock, atomic_write_json, read_json
from .usage_ledger import UsageLedger, budget_decision, make_event, total
from .usage_sources import projects_dir, transcript_usage

HERE = Path(__file__).resolve().parent
PHASES = (
    ("research_planning", 0.00),
    ("implementation", 0.10),
    ("testing_verification", 0.55),
    ("self_improvement", 0.72),
    ("git_checkpoint", 0.86),
    ("report_next_cycle", 0.90),
)
CYCLE_GOALS_FILE = HERE / "cycles.json"
PROMPT_FILE = HERE / "session_prompt.md"
TERMINAL = ("completed", "budget_exhausted")
GATE_SNIPPET = """\
import json, sys
snap, repo, changed, expected, champion = sys.argv[1:6]
sys.path.insert(0, snap)
import gates.gates as g
if not g.__file__.startswith(snap):
    raise SystemExit("gate code did not load from the trusted snapshot: " + g.__file__)
rep = g.run_gates(repo, json.loads(changed), expected or None, json.loads(champion))
print("TBS_GATES_JSON " + json.dumps(rep.to_dict()))
"""
DEFAULT_CONFIG: dict[str, Any] = {
    "branch": "dev/tbs-autonomous-research",
    "remote": "origin",
    "cycles": 4,
    "cycle_hours": 12,
    "first_cycle": 1,              # label of cycle 1 (files, tags, reports, goals); Cycle 05 uses 5
    "authorized_until": None,      # ISO UTC; the run never goes past it
    "token_budget": 6_000_000_000,
    "usage_policy": "stop",        # "stop": no dispatch while usage is unknown; "charge": see usage_ledger
    "usage_charge_per_open_item": 0,
    "session_timeout_minutes": 90,
    "min_session_minutes": 10,
    "max_consecutive_failures": 5,
    "failure_backoff_seconds": 120,
    "usage_limit_backoff_seconds": 1800,
    "usage_limit_backoff_max_seconds": 18000,
    "poll_seconds": 60,
    "heartbeat_gap_seconds": 600,
    "heartbeat_save_seconds": 60,
    "max_restarts": 6,
    "max_runner_errors": 3,        # consecutive unexpected errors before the runner stops cleanly
    "push_retries": 4,
    "final_push_attempts": 6,
    "final_push_backoff_seconds": 30,
    "handoff_mode": "alternate",
    "allow_api_key": False,
    "goals_file": None,            # default orchestrator/cycles.json
    "prompt_file": None,           # default orchestrator/session_prompt.md
    "phases": None,                # default PHASES
    "report_file": "reports/CYCLE_{label:02d}.md",
    "legacy_ledger": "orchestrator/token_ledger/ledger.jsonl",
    "usage_ledger": "orchestrator/token_ledger/usage-{run_id}.jsonl",
    "trusted_snapshot": False,     # run gates from the trusted commit's snapshot (real runs: true)
    "trusted_dir": "~/Library/Caches/tbs-runner",
    "agent_sandbox": False,        # add --settings with the sandbox profile (real runs: true)
    "assign_session_id": True,     # add --session-id <uuid> for claude commands
    "max_budget_usd_per_session": None,
    "keep_awake": False,           # macOS: hold `caffeinate -i -s -w <runner pid>` while running
    "agent_env": {},
    "agent_command": [
        "claude", "-p", "--output-format", "stream-json", "--verbose",
        "--permission-mode", "acceptEdits", "--permission-prompts", "none",
        "--model", "claude-opus-5-5", "--effort", "max",
        "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep", "Bash", "Agent", "TodoWrite",
        "--disallowedTools", *sandbox.DENIED_TOOLS,
    ],
    "commit_exclude": [
        "orchestrator/state/*", "orchestrator/state/**", ".tbs/*", "*.log", ".env", ".env.*",
    ],
}


class RunnerError(RuntimeError):
    pass


@dataclass
class _GateResult:
    name: str
    passed: bool
    detail: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class _GateReport:
    """The gate report as the trusted gate process printed it (the working tree's gates are never imported)."""
    results: list[_GateResult]

    @property
    def passed(self) -> bool:
        return bool(self.results) and all(r.passed for r in self.results)

    def failed(self) -> list[str]:
        return [r.name for r in self.results if not r.passed]

    def to_dict(self) -> dict[str, Any]:
        return {"passed": self.passed, "results": [r.__dict__ for r in self.results]}

    def summary(self) -> str:
        return ", ".join(f"{r.name}={'pass' if r.passed else 'FAIL'}" for r in self.results)


@dataclass
class Paths:
    repo: Path

    @property
    def state_dir(self) -> Path: return self.repo / "orchestrator/state"            # agent-writable: handoffs
    @property
    def runner_dir(self) -> Path: return self.state_dir / "runner"                  # the runner's own (sandbox-denied)
    @property
    def state(self) -> Path: return self.runner_dir / "run_state.json"
    @property
    def lock(self) -> Path: return self.runner_dir / "runner.lock"
    @property
    def stop_flag(self) -> Path: return self.runner_dir / "STOP"
    @property
    def finish_flag(self) -> Path: return self.state_dir / "REQUEST_FINISH"         # a session's request
    @property
    def sessions_dir(self) -> Path: return self.runner_dir / "sessions"
    @property
    def agent_logs(self) -> Path: return self.runner_dir / "agent"
    @property
    def handoff_in(self) -> Path: return self.state_dir / "handoff.json"
    @property
    def handoff_md(self) -> Path: return self.state_dir / "handoff.md"
    @property
    def checkpoints(self) -> Path: return self.repo / "orchestrator/checkpoints"
    @property
    def champion(self) -> Path: return self.checkpoints / "champion.json"
    @property
    def reports(self) -> Path: return self.repo / "reports"
    @property
    def config(self) -> Path: return self.repo / "orchestrator/config.json"


def load_config(paths: Paths, overrides: dict[str, Any] | None = None, config_file: Path | None = None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(read_json(config_file or paths.config, {}) or {})
    cfg.update(overrides or {})
    return cfg


def config_hash(cfg: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Runner:
    def __init__(self, repo: Path, config: dict[str, Any] | None = None, clock=None,
                 session_fn: Callable[..., SessionResult] | None = None,
                 gates_fn: Callable[..., Any] | None = None, log=None, config_file: Path | None = None):
        self.paths = Paths(Path(repo).resolve())
        self.cfg = load_config(self.paths, config, config_file)
        self.clock = clock or SystemClock()
        self.session_fn = session_fn or run_session
        self.real_agent = session_fn is None
        self.gates_fn = gates_fn
        self.git = Git(self.paths.repo, self.cfg["remote"], sleep=self.clock.sleep)
        self._signal_stop = False
        self._last_beat_save = 0.0
        self._log = log or (lambda msg: print(f"[{iso(self.clock.now())}] {msg}", flush=True))
        self.state: dict[str, Any] = {}

    # ------------------------------------------------------------- derived paths
    def _run_path(self, template: str) -> Path:
        return self.paths.repo / template.format(run_id=self.state.get("run_id", "none"))

    @property
    def ledger(self) -> TokenLedger:
        """The legacy one-row-per-session ledger (kept for older tools; not used for the budget)."""
        return TokenLedger(self._run_path(self.cfg["legacy_ledger"]))

    @property
    def usage(self) -> UsageLedger:
        return UsageLedger(self._run_path(self.cfg["usage_ledger"]))

    def label(self, k: int) -> int:
        return int(self.cfg["first_cycle"]) + k - 1

    def phases(self) -> tuple[tuple[str, float], ...]:
        return tuple(tuple(p) for p in self.cfg["phases"]) if self.cfg.get("phases") else PHASES

    # ------------------------------------------------------------------ setup
    def init(self, start_at: float | None = None, force: bool = False) -> dict[str, Any]:
        existing = read_json(self.paths.state)
        if existing and not force:
            raise RunnerError(f"run already initialised ({existing['run_id']}); use `run` to resume")
        if existing and force:  # keep the old run's state as evidence, never discard it
            atomic_write_json(self.paths.runner_dir / f"run_state.{existing['run_id']}.json", existing)
        dirty = self.git.run("status", "--porcelain", "--", "gates", check=False).stdout.strip()
        if dirty:
            raise RunnerError("gates/ has uncommitted changes; the trusted commit must hold the gates as pinned")
        start = float(start_at if start_at is not None else self.clock.now())
        ends = start + self.cfg["cycles"] * self.cfg["cycle_hours"] * 3600
        if self.cfg.get("authorized_until"):
            auth = parse_iso(self.cfg["authorized_until"])
            if start >= auth:
                raise RunnerError(f"the authorization ended at {self.cfg['authorized_until']}")
            ends = min(ends, auth)
        trusted_ref = self.git.head()
        self.state = {
            "schema": "tbs.run-state/0.2",
            "run_id": "run-" + uuid.uuid4().hex[:8],
            "started_at": start,
            "ends_at": ends,
            "status": "initialised",
            "current_cycle": 0,
            "cycles": {},
            "sessions": [],
            "pauses": [],
            "events": [],
            "last_heartbeat": start,
            "consecutive_failures": 0,
            "pending_push": False,
            "pending_tags": [],
            "pending_candidates": [],
            "inflight": None,
            "restarts": 0,
            "trusted_ref": trusted_ref,
            "trusted_manifest_hash": self._trusted_manifest_hash(trusted_ref),
            "start_commit": trusted_ref,
            "branch": self.cfg["branch"],
            "config_hash": config_hash(self.cfg),
            "session_counter": 0,
        }
        self._save()
        self._event("init", f"run window {iso(start)} .. {iso(ends)}; start commit {trusted_ref[:10]}; "
                            f"config {self.state['config_hash'][:12]}")
        return self.state

    # --------------------------------------------------------------- helpers
    def _save(self) -> None:
        atomic_write_json(self.paths.state, self.state)

    def _event(self, kind: str, detail: str, **data: Any) -> None:
        self.state.setdefault("events", []).append({"at": self.clock.now(), "kind": kind, "detail": detail, **data})
        self._log(f"{kind}: {detail}")
        self._save()

    def _beat(self, force: bool = False) -> None:
        now = self.clock.now()
        self.state["last_heartbeat"] = now
        if force or now - self._last_beat_save >= self.cfg["heartbeat_save_seconds"]:
            self._last_beat_save = now
            self._save()

    def _sleep(self, seconds: float) -> None:
        """Sleep in steps, saving the heartbeat (R5) and noticing a stop request."""
        end = self.clock.now() + max(0.0, seconds)
        while not self._signal_stop and not self.paths.stop_flag.exists():
            left = end - self.clock.now()
            if left <= 0:
                break
            self.clock.sleep(min(left, max(1.0, float(self.cfg["heartbeat_save_seconds"]))))
            self._beat(force=True)

    def cycle_index(self, t: float) -> int:
        """1-based cycle number for time t, or 0 before start, cycles+1 after end."""
        if t < self.state["started_at"]:
            return 0
        if t >= self.state["ends_at"]:
            return self.cfg["cycles"] + 1
        k = int((t - self.state["started_at"]) // (self.cfg["cycle_hours"] * 3600)) + 1
        return min(k, self.cfg["cycles"] + 1)

    def cycle_window(self, k: int) -> tuple[float, float]:
        span = self.cfg["cycle_hours"] * 3600
        s = self.state["started_at"] + (k - 1) * span
        return s, min(s + span, self.state["ends_at"]) if k <= self.cfg["cycles"] else s + span

    def phase(self, t: float) -> str:
        k = self.cycle_index(t)
        s, e = self.cycle_window(k)
        frac = (t - s) / (e - s) if e > s else 1.0
        phases = self.phases()
        name = phases[0][0]
        for n, start in phases:
            if frac >= start:
                name = n
        return name

    def _pause(self, start: float, end: float, reason: str) -> None:
        self.state["pauses"].append({"start": start, "end": end, "reason": reason})
        self._save()

    @staticmethod
    def _overlap(a0: float, a1: float, b0: float, b1: float) -> float:
        return max(0.0, min(a1, b1) - max(a0, b0))

    def cycle_accounting(self, k: int, until: float | None = None) -> dict[str, float]:
        s, e = self.cycle_window(k)
        e = min(e, until) if until else e
        active = sum(self._overlap(x["started_at"], x.get("ended_at") or x["started_at"], s, e)
                     for x in self.state["sessions"])
        paused = sum(self._overlap(p["start"], p["end"], s, e) for p in self.state["pauses"])
        return {"wall_seconds": max(0.0, e - s), "active_seconds": active, "paused_seconds": paused,
                "idle_seconds": max(0.0, (e - s) - active - paused)}

    def tokens_used(self) -> int:
        return self.usage.totals().total_tokens

    def champion(self) -> dict[str, Any] | None:
        return read_json(self.paths.champion)

    def _trusted_manifest_hash(self, ref: str) -> str | None:
        cp = self.git.run("show", f"{ref}:gates/TRUSTED_MANIFEST.json", check=False)
        return hashlib.sha256(cp.stdout.encode("utf-8")).hexdigest() if cp.returncode == 0 else None

    # ------------------------------------------------------------- main loop
    def run(self, max_iterations: int | None = None) -> str:
        if os.environ.get("TBS_RUNNER_CHILD"):
            raise RunnerError("refusing to start a runner inside a runner-managed agent session")
        if os.environ.get("ANTHROPIC_API_KEY") and not self.cfg["allow_api_key"]:
            raise RunnerError("ANTHROPIC_API_KEY is set; the runner will not switch to paid API "
                              "credentials without explicit authorization (set allow_api_key in config)")
        self.state = read_json(self.paths.state) or {}
        if not self.state:
            raise RunnerError("no run state; run `python -m orchestrator init` first")
        recorded = self.state.get("config_hash")
        if recorded and recorded != config_hash(self.cfg):
            raise RunnerError(f"the configuration changed since init ({recorded[:12]} -> "
                              f"{config_hash(self.cfg)[:12]}); the authorization covers the configuration "
                              "recorded at init")
        with RunLock(self.paths.lock):
            self._install_signals()
            if self.state["status"] in TERMINAL:
                if self._pending():
                    self._deliver()
                else:
                    self._log(f"run already {self.state['status']}")
                return self.state["status"]
            self._check_trust()
            if not self._resume_bookkeeping():
                return self.state["status"]
            try:
                agent_end = self._recover_inflight()
                self._record_outage(agent_end)
                return self._loop(max_iterations)
            finally:
                self.state["last_heartbeat"] = self.clock.now()
                self._save()

    def _install_signals(self) -> None:
        def handler(signum, _frame):
            self._signal_stop = True
            self._log(f"signal {signum}: stopping after the current step")
        try:
            signal.signal(signal.SIGINT, handler)
            signal.signal(signal.SIGTERM, handler)
        except ValueError:
            pass  # not on main thread (tests)

    def _check_trust(self) -> None:
        """Re-derive the trusted manifest hash from git; the state file is agent-reachable data."""
        ref = self.state.get("trusted_ref")
        if not ref:
            return
        derived = self._trusted_manifest_hash(ref)
        if derived != self.state.get("trusted_manifest_hash"):
            self._event("trust_mismatch", f"state's trusted manifest hash does not match {ref[:10]}'s; "
                                          "using the hash derived from git")
            self.state["trusted_manifest_hash"] = derived

    def _resume_bookkeeping(self) -> bool:
        now = self.clock.now()
        last = max([float(self.state.get("last_heartbeat") or now)]
                   + [float(s.get("ended_at") or 0) for s in self.state["sessions"]])
        gap = now - last
        was = self.state["status"]
        self._outage = None
        if was == "initialised":
            self._event("start", "runner started")
        else:
            if was == "running":  # the previous runner did not exit cleanly
                self.state["restarts"] = self.state.get("restarts", 0) + 1
            # R5: the pause is recorded after recovery, from the last recorded activity (an agent that
            # kept working under its watchdog while the runner was down was active, not paused)
            self._outage = (last, now)
            self._event("resume", f"resumed {gap:.0f}s after the last recorded activity")
        if self.state.get("restarts", 0) > self.cfg["max_restarts"]:
            self.state["status"] = "stopped_restart_limit"
            self._event("restart_limit", f"{self.state['restarts']} unclean restarts; not dispatching more work")
            return False
        self.state["status"] = "running"
        self._beat(force=True)
        return True

    def _record_outage(self, active_until: float | None = None) -> None:
        if not getattr(self, "_outage", None):
            return
        start, now = self._outage
        self._outage = None
        start = max(start, active_until or start)
        if now - start > self.cfg["heartbeat_gap_seconds"]:
            self._pause(start, now, "runner_not_running")
            self._event("outage", f"runner was not running for {(now - start)/3600:.2f}h after the last activity; "
                                  "recorded as paused time")

    def _loop(self, max_iterations: int | None) -> str:
        it = 0
        while True:
            now = self.clock.now()
            self._beat(force=True)
            if self._signal_stop or self.paths.stop_flag.exists():
                if self.paths.stop_flag.exists():
                    self.paths.stop_flag.unlink()
                self.state["status"] = "stopped"
                self._flush_pending(final=False)
                self._event("stop", "graceful stop requested; state saved, resume with `run`")
                return "stopped"
            k = self.cycle_index(now)
            if k == 0:  # initialised with a future start time
                self._sleep(max(1.0, min(self.cfg["poll_seconds"], self.state["started_at"] - now)))
                continue
            if self.state["current_cycle"] == 0:
                self.state["current_cycle"] = k
                self._start_cycle(k)
            if self.state.get("inflight"):  # a session an unexpected error interrupted
                if not self._guard(self._recover_inflight):
                    return self.state["status"]
                continue
            # close every cycle whose window has passed (several, after long downtime)
            while self.state["current_cycle"] < k:
                if not self._guard(self.checkpoint_cycle, self.state["current_cycle"]):
                    return self.state["status"]
                if not self.state["cycles"].get(str(self.state["current_cycle"]), {}).get("checkpointed"):
                    break  # the error path backed off; try the checkpoint again on the next pass
                self.state["current_cycle"] += 1
                if self.state["current_cycle"] <= self.cfg["cycles"]:
                    self._start_cycle(self.state["current_cycle"])
            if self.state["current_cycle"] < k:
                continue
            if now >= self.state["ends_at"] or k > self.cfg["cycles"]:
                return self._complete("the authorized window ended; no further sessions will start")
            finish = self._finish_request()
            if finish is not None:
                self.checkpoint_cycle(k, final_reason=f"finished early at a session's request: {finish}")
                return self._complete(f"finished early at a session's request: {finish}")
            decision = budget_decision(self.usage.totals(), self.cfg["token_budget"], self.cfg["usage_policy"],
                                       int(self.cfg["usage_charge_per_open_item"] or 0))
            if not decision["may_dispatch"]:
                if decision["complete"]:
                    self.checkpoint_cycle(k, final_reason="token budget reached")
                    self.state["status"] = "budget_exhausted"
                    self._deliver()
                    self._event("budget", "soft token ceiling reached; stopping")
                    return "budget_exhausted"
                self.state["status"] = "usage_unknown"
                self._deliver()
                self._event("usage_unknown", decision["reason"])
                return "usage_unknown"
            if max_iterations is not None and it >= max_iterations:
                self.state["status"] = "paused"
                self._event("iteration_cap", f"stopped after {it} sessions (test/limited mode)")
                return "paused"
            paused_until = self.state.get("paused_until")
            if paused_until and now < paused_until:
                self._sleep(max(1.0, min(paused_until - now, self.cfg["poll_seconds"], self.cycle_window(k)[1] - now)))
                continue
            if paused_until:
                self.state["paused_until"] = None
                self._event("unpause", "pause window over")
            if self._pending():
                self._flush_pending(final=False)
            remaining_cycle = self.cycle_window(k)[1] - now
            if remaining_cycle < self.cfg["min_session_minutes"] * 60:
                self._sleep(max(1.0, remaining_cycle))  # too little time for a session
                continue
            if not self._guard(self._one_session, k, min(self.cfg["session_timeout_minutes"] * 60, remaining_cycle,
                                                         self.state["ends_at"] - now)):
                return self.state["status"]
            it += 1

    def _guard(self, fn, *args) -> bool:
        """Run one step; an unexpected error is recorded, backed off and retried on the next pass, and
        after ``max_runner_errors`` in a row the runner stops cleanly. RunnerError (a safety refusal)
        and BaseException (a kill) are never caught. Returns False when the loop must return."""
        try:
            fn(*args)
            self.state["runner_errors"] = 0
            return True
        except RunnerError:
            raise
        except Exception as ex:
            n = self.state.get("runner_errors", 0) + 1
            self.state["runner_errors"] = n
            self._event("runner_error", f"{fn.__name__}: {type(ex).__name__}: {str(ex)[:300]}",
                        traceback=traceback.format_exc()[-3000:])
            if n >= int(self.cfg.get("max_runner_errors") or 3):
                self.state["status"] = "stopped_error"
                self._event("stopped_error", f"{n} unexpected errors in a row; stopping cleanly (state kept)")
                try:
                    self._deliver()
                except Exception:  # never mask the stop
                    pass
                return False
            self._sleep(float(self.cfg["failure_backoff_seconds"]))
            return True

    def _deliver(self) -> bool:
        """Final delivery: retry what is pending, record the outcome in the state (E9)."""
        delivered = self._flush_pending(final=True)
        self.state["delivery"] = "verified" if delivered else "pending"
        self._event("delivery", "every pending push delivered and verified on the remote" if delivered else
                    "PUSH PENDING: the remote is behind; run `python -m orchestrator run` again to retry")
        return delivered

    def _complete(self, why: str) -> str:
        self.state["status"] = "completed"
        self.state["completion_reason"] = why
        self._deliver()
        self._event("complete", why)
        return "completed"

    def _finish_request(self) -> str | None:
        f = self.paths.finish_flag
        if not f.exists():
            return None
        reason = re.sub(r"\s+", " ", f.read_text(encoding="utf-8", errors="replace")).strip()[:300] or "(no reason given)"
        f.unlink()
        self._event("finish_requested", reason)
        return reason

    def _start_cycle(self, k: int) -> None:
        s, e = self.cycle_window(k)
        c = self.state["cycles"].setdefault(str(k), {})
        c.setdefault("started_at", max(s, self.clock.now()))
        c.setdefault("window", [s, e])
        c.setdefault("label", self.label(k))
        self._event("cycle_start", f"cycle {self.label(k)} window {iso(s)} .. {iso(e)}", cycle=k)

    # -------------------------------------------------------------- sessions
    def handoff_mode(self) -> str:
        mode = self.cfg["handoff_mode"]
        if mode == "alternate":
            return "tbs" if self.state["session_counter"] % 2 == 0 else "nl"
        return mode

    def _goals_file(self) -> Path:
        return self.paths.repo / self.cfg["goals_file"] if self.cfg.get("goals_file") else CYCLE_GOALS_FILE

    def _prompt_file(self) -> Path:
        return self.paths.repo / self.cfg["prompt_file"] if self.cfg.get("prompt_file") else PROMPT_FILE

    def build_prompt(self, k: int, mode: str, budget_s: float) -> str:
        goals = (read_json(self._goals_file(), {}) or {}).get(str(self.label(k)), {})
        pf = self._prompt_file()
        template = pf.read_text(encoding="utf-8") if pf.exists() else "{goals}"
        handoff = ""
        tbs_path, nl_path = self.paths.handoff_in, self.paths.handoff_md
        if not tbs_path.exists() and not nl_path.exists():
            # first session of a run: start from the committed bootstrap handoff
            tbs_path = self.paths.checkpoints / "bootstrap_handoff.json"
            nl_path = self.paths.checkpoints / "bootstrap_handoff.md"
        if mode == "tbs" and tbs_path.exists():
            handoff = self._load_tbs_handoff(tbs_path)
        elif mode == "nl" and nl_path.exists():
            handoff = nl_path.read_text(encoding="utf-8")[:12000]
        now = self.clock.now()
        t = self.usage.totals()
        fields = {
            "cycle": k, "cycles": self.cfg["cycles"], "cycle_label": self.label(k), "phase": self.phase(now),
            "goals": json.dumps(goals, indent=2),
            "cycle_remaining_h": f"{(self.cycle_window(k)[1] - now)/3600:.2f}",
            "run_remaining_h": f"{(self.state['ends_at'] - now)/3600:.2f}",
            "window_end": iso(self.state["ends_at"]), "now": iso(now),
            "session_minutes": f"{budget_s/60:.0f}",
            "session_deadline": iso(now + budget_s),
            "tokens_used": f"{t.total_tokens:,}" + ("" if t.complete else f" (a lower bound: {t.open_items} open item(s))"),
            "token_budget": f"{self.cfg['token_budget']:,}",
            "handoff_mode": mode,
            "handoff": handoff or "(no handoff from a previous session)",
            "champion": json.dumps(self.champion() or {}),
            "session_number": self.state["session_counter"],
            "run_id": self.state["run_id"],
        }
        return template.format(**fields)

    def _load_tbs_handoff(self, path: Path) -> str:
        from tbs.composer import ConceptPacket
        try:
            pkt = ConceptPacket.from_json(path.read_text(encoding="utf-8"))
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            self._event("handoff_invalid", f"TBS handoff rejected: {e}")
            return f"(previous TBS handoff was invalid: {e})"
        return pkt.render_markdown()

    def _agent_command(self, sid: str | None) -> list[str]:
        cmd = list(self.cfg["agent_command"])
        if self.cfg.get("agent_sandbox"):
            settings = self._trusted_dir() / "agent_settings.json"
            sandbox.write_settings(self.paths.repo, settings)
            cmd += ["--settings", str(settings)]
        if sid and self.cfg.get("assign_session_id") and Path(cmd[0]).name == "claude":
            cmd += ["--session-id", sid]
        if self.cfg.get("max_budget_usd_per_session"):
            cmd += ["--max-budget-usd", str(self.cfg["max_budget_usd_per_session"])]
        return cmd

    def _one_session(self, k: int, budget_s: float) -> None:
        mode = self.handoff_mode()
        self.state["session_counter"] += 1
        n = self.state["session_counter"]
        inv = f"{self.state['run_id']}/s{n:04d}"
        sid = str(uuid.uuid4())
        now = self.clock.now()
        rec = {"n": n, "cycle": k, "label": self.label(k), "mode": mode, "invocation_id": inv, "session_id": sid,
               "started_at": now, "ended_at": None, "phase_at_start": self.phase(now)}
        self.state["sessions"].append(rec)
        self.state["inflight"] = {"n": n, "cycle": k, "mode": mode, "invocation_id": inv, "session_id": sid,
                                  "stage": "agent", "started_at": now, "budget_s": budget_s,
                                  "log_dir": str(self.paths.agent_logs / f"s{n:04d}")}
        self._save()  # R1: the number is taken before anything can fail
        self.usage.append(make_event(inv, "started", kind="session", lineage_id=sid, source="runner",
                                     at=iso(now), event_id=f"{inv}/started"))
        prompt = self.build_prompt(k, mode, budget_s)
        self._log(f"session {n} (cycle {self.label(k)}, {self.phase(now)}, handoff={mode}, limit {budget_s/60:.0f} min)")
        head_before = self.git.head()
        cmd = self._agent_command(sid)
        env = {"TBS_HANDOFF_MODE": mode, "TBS_CYCLE": str(self.label(k)), "TBS_INVOCATION_ID": inv,
               **{str(a): str(b) for a, b in (self.cfg.get("agent_env") or {}).items()}}
        if self.real_agent:
            problems = sandbox.command_problems(cmd) if self.cfg.get("agent_sandbox") else []
            if problems:
                raise RunnerError(f"refusing to start the agent: {problems}")
            res = self.session_fn(cmd, prompt, str(self.paths.repo), budget_s, env,
                                  log_dir=self.state["inflight"]["log_dir"], on_spawn=self._on_spawn,
                                  on_wait=self._on_wait)
        else:
            res = self.session_fn(cmd, prompt, str(self.paths.repo), budget_s, env)
        if self.git.head() != head_before:
            self._event("agent_committed", "agent created commits despite instructions; they are kept and gated")
        self._collect(self.state["inflight"], res, prompt_chars=len(prompt))
        self._after_session(n, res)
        self._integrate_session(self.state["inflight"])
        self.state["inflight"] = None
        self._save()

    def _on_spawn(self, info: dict[str, Any]) -> None:
        inf = self.state.get("inflight") or {}
        inf.update({"pid": info["pid"], "pgid": info["pgid"], "deadline": info["deadline"], "grace": info["grace"]})
        self.state["inflight"] = inf
        self._save()

    def _on_wait(self) -> bool:
        self._beat()
        return self._signal_stop

    def _collect(self, inf: dict[str, Any], res: SessionResult, prompt_chars: int | None = None) -> None:
        """Record a finished (or recovered) session: its file, its usage and its legacy row. Idempotent."""
        n, inv, sid = inf["n"], inf["invocation_id"], inf.get("session_id")
        rec = self._session_rec(n)
        self.paths.sessions_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_json(self.paths.sessions_dir / f"session_{n:04d}.json",
                          {**res.to_dict(), "prompt_chars": prompt_chars, "invocation_id": inv})
        rec.update({"started_at": res.started_at, "ended_at": res.ended_at, "exit_code": res.exit_code,
                    "ok": res.ok, "usage_limited": res.usage_limited, "timed_out": res.timed_out,
                    "interrupted": res.interrupted, "tokens": total_tokens(res.usage)})
        if res.session_id and sid and res.session_id != sid and self.real_agent:
            self._event("session_id_mismatch", f"session {n}: assigned {sid}, the CLI reported {res.session_id}")
        self._usage_event(inf, res)
        if not any(r.get("invocation_id") == inv for r in self.ledger.entries()):
            self.ledger.append({"run_id": self.state["run_id"], "session": n, "cycle": self.label(inf["cycle"]),
                                "mode": inf["mode"], "at": iso(res.ended_at), "usage": res.usage,
                                "complete_usage": res.complete_usage, "usage_complete": res.usage_complete,
                                "cost_usd": res.cost_usd, "num_turns": res.num_turns,
                                "seconds": round(res.ended_at - res.started_at, 1), "ok": res.ok,
                                "invocation_id": inv, "session_id": res.session_id or sid})
        inf["stage"] = "collected"
        self._save()

    def _usage_event(self, inf: dict[str, Any], res: SessionResult) -> None:
        inv, sid = inf["invocation_id"], res.session_id or inf.get("session_id")
        common = dict(kind="session", lineage_id=inf.get("session_id"), at=iso(res.ended_at))
        if res.complete_usage is not None and res.usage_complete:
            self.usage.append(make_event(inv, "final", usage=res.complete_usage, usage_scope=res.usage_scope,
                                         cost_usd_estimate=res.cost_usd, source=res.usage_source,
                                         notes=res.usage_notes, event_id=f"{inv}/final", **common))
            return
        if res.usage_complete is None:  # a stand-in agent (tests, drills): what it reports is all it used
            self.usage.append(make_event(inv, "final", usage={k: int(res.usage.get(k) or 0) for k in
                                         ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                          "cache_read_input_tokens")}, cost_usd_estimate=res.cost_usd,
                                         source="session_fn.usage", event_id=f"{inv}/final", **common))
            return
        # no complete report: keep every lower bound there is (never a guess)
        fields = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        bounds, sources, notes = [], [], list(res.usage_notes)
        if res.usage:
            bounds.append({k: int(res.usage.get(k) or 0) for k in fields})
            sources.append(res.usage_source or "cli_result.usage")
        tr = transcript_usage(projects_dir(self.paths.repo), sid) if sid and self.real_agent else None
        if tr is not None:
            bounds.append(tr.usage)
            sources.append("transcripts")
            notes += tr.notes
        if bounds:
            lower = {k: max(b[k] for b in bounds) for k in fields}
            self.usage.append(make_event(inv, "partial", usage=lower, usage_scope="self_and_children" if tr else "self",
                                         source="+".join(sources), notes=notes,
                                         reason="no complete result (no modelUsage); these counts are a lower bound",
                                         event_id=f"{inv}/partial", **common))
            return
        why = "no result and no transcript" if self.real_agent else "the stand-in reported no usage"
        self.usage.append(make_event(inv, "unknown", reason=why, source="runner", event_id=f"{inv}/unknown", **common))

    def _after_session(self, n: int, res: SessionResult) -> None:
        if res.interrupted:
            self._event("session_interrupted", f"session {n} was interrupted by a runner restart; not counted as a failure")
            return
        if res.usage_limited:
            self._handle_usage_limit(res)
            return
        if not res.ok:
            self.state["consecutive_failures"] += 1
            f = self.state["consecutive_failures"]
            wait = self.cfg["failure_backoff_seconds"] * (2 ** (f - 1))
            if f >= self.cfg["max_consecutive_failures"]:
                wait = max(wait, self.cfg["usage_limit_backoff_seconds"])
            now = self.clock.now()
            self.state["paused_until"] = now + wait
            self._pause(now, now + wait, f"session_failure x{f}")
            self._event("session_failed", f"session {n} failed (exit {res.exit_code}, timeout={res.timed_out}); "
                        f"backing off {wait:.0f}s")
        else:
            self.state["consecutive_failures"] = 0
            self.state["usage_limit_streak"] = 0

    def _handle_usage_limit(self, res: SessionResult) -> None:
        now = self.clock.now()
        streak = self.state.get("usage_limit_streak", 0) + 1
        self.state["usage_limit_streak"] = streak
        wait = min(self.cfg["usage_limit_backoff_seconds"] * (2 ** (streak - 1)),
                   self.cfg["usage_limit_backoff_max_seconds"])
        until = now + wait
        if res.reset_at and res.reset_at > now:
            until = min(res.reset_at + 60, now + self.cfg["usage_limit_backoff_max_seconds"])
        until = min(until, self.state["ends_at"])
        self.state["paused_until"] = until
        self._pause(now, until, "usage_limit")
        self._event("usage_limit", f"usage limit detected; pausing until {iso(until)} (not bypassing it)")

    def _session_rec(self, n: int) -> dict[str, Any]:
        for s in self.state["sessions"]:
            if s["n"] == n:
                return s
        rec = {"n": n}
        self.state["sessions"].append(rec)
        return rec

    # ------------------------------------------------------------- recovery
    def _recover_inflight(self) -> float | None:
        """Finish, exactly once, the session a killed runner left in flight (R1, R3, R4, E7).
        Returns when its agent stopped, if it was still running at the kill."""
        inf = self.state.get("inflight")
        if not inf:
            return None
        self._event("recover", f"session {inf['n']} was in flight at stage {inf['stage']}")
        agent_end = None
        if inf["stage"] == "agent":
            res = self._reattach(inf)
            agent_end = res.ended_at
            self._collect(inf, res)
            self._after_session(inf["n"], res)
        if inf["stage"] in ("collected", "integrating"):
            self._integrate_session(inf)
        self.state["inflight"] = None
        self._save()
        return agent_end

    def _reattach(self, inf: dict[str, Any]) -> SessionResult:
        """Wait for a still-running agent group (bounded by its deadline), then collect its files."""
        pid = inf.get("pid")
        if pid and self._is_our_watchdog(pid, inf):
            self._event("reattach", f"session {inf['n']}'s agent group {pid} is still running; waiting for it "
                                    f"(deadline {iso(inf.get('deadline') or self.clock.now())})")
            hard = float(inf.get("deadline") or self.clock.now()) + 3 * float(inf.get("grace") or 30) + 60
            while group_alive(pid) and self.clock.now() < hard:
                self.clock.sleep(5)
                self._beat()
            if group_alive(pid):
                kill_group(pid)
        log = inf.get("log_dir")
        outage = getattr(self, "_outage", None)
        last = float(outage[0] if outage else (self.state.get("last_heartbeat") or inf["started_at"]))
        if log and (Path(log) / "prompt.txt").exists():
            return collect(Path(log), inf["started_at"], max(last, inf["started_at"]), interrupted=True)
        return SessionResult(exit_code=None, started_at=inf["started_at"], ended_at=max(last, inf["started_at"]),
                             interrupted=True, usage_complete=False)

    def _is_our_watchdog(self, pid: int, inf: dict[str, Any]) -> bool:
        """True if ``pid`` is alive and is this session's watchdog (guards against a reused pid)."""
        if not group_alive(pid):
            return False
        status = read_json(Path(inf.get("log_dir") or "/nonexistent") / "watchdog.json", {}) or {}
        if status.get("watchdog_pid") != pid:
            return False
        cp = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True)
        return "watchdog.py" in cp.stdout

    # ------------------------------------------------------------ integration
    def run_gates(self, changed: list[str]):
        if self.gates_fn:
            return self.gates_fn(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())
        if self.cfg.get("trusted_snapshot"):
            return self._trusted_gates(changed)
        from gates import run_gates
        return run_gates(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())

    def _trusted_dir(self) -> Path:
        d = Path(os.path.expanduser(self.cfg["trusted_dir"])) / self.state.get("run_id", "none")
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _snapshot(self) -> Path:
        """``gates/`` as the trusted commit holds it, extracted outside the working tree."""
        ref = self.state["trusted_ref"]
        snap = self._trusted_dir() / f"trusted-{ref[:12]}"
        marker = snap / ".complete"
        if marker.exists():
            return snap
        cp = subprocess.run(["git", "archive", "--format=tar", ref, "gates"], cwd=self.paths.repo,
                            capture_output=True, check=True)
        with tarfile.open(fileobj=io.BytesIO(cp.stdout)) as tf:
            tf.extractall(snap, filter="data")
        marker.write_text(ref + "\n")
        return snap

    def _trusted_gates(self, changed: list[str]) -> _GateReport:
        snap = self._snapshot()
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            cp = subprocess.run([sys.executable, "-c", GATE_SNIPPET, str(snap), str(self.paths.repo), json.dumps(changed),
                                 self.state.get("trusted_manifest_hash") or "", json.dumps(self.champion())],
                                cwd=self.paths.repo, capture_output=True, text=True, env=env, timeout=1800)
        except subprocess.TimeoutExpired:
            return _GateReport([_GateResult("trusted_gate_process", False, "the trusted gates timed out after 1800 s")])
        line = next((l for l in cp.stdout.splitlines() if l.startswith("TBS_GATES_JSON ")), None)
        if cp.returncode != 0 or line is None:
            return _GateReport([_GateResult("trusted_gate_process", False,
                                            f"exit {cp.returncode}: {(cp.stderr or cp.stdout).strip()[-400:]}")])
        d = json.loads(line[len("TBS_GATES_JSON "):])
        return _GateReport([_GateResult(r["name"], bool(r["passed"]), str(r.get("detail", "")), dict(r.get("data") or {}))
                            for r in d["results"]])

    def _changed(self) -> list[str]:
        excl = self.cfg["commit_exclude"]
        return [f for f in self.git.changed_files() if not any(fnmatch(f, p) for p in excl)]

    def _marker(self, k: int, n: int, checkpoint: bool = False) -> str:
        what = f"checkpoint after session {n}" if checkpoint else f"session {n}"
        return f"TBS runner: run {self.state['run_id']}, cycle {self.label(k)}, {what}"

    def _integrate_session(self, inf: dict[str, Any]) -> str:
        """Gate the tree; commit and push, or preserve on a candidate branch. Each step is saved first."""
        inf["stage"] = "integrating"
        k, n, mode = inf["cycle"], inf["n"], inf["mode"]
        integ = inf.setdefault("integration", {})
        cpt = bool(inf.get("checkpoint"))
        rec = {} if cpt else self._session_rec(n)  # a checkpoint never rewrites a session's record
        report = None
        if "verdict" not in integ:
            if self.git.branch() != self.cfg["branch"]:
                self.git.ensure_branch(self.cfg["branch"])
            changed = self._changed()
            if not changed:
                integ["verdict"] = "no_changes"
                rec["integrated"] = "no_changes"
                self._save()
                return "no_changes"
            report = self.run_gates(changed)
            atomic_write_json(self.paths.sessions_dir / f"session_{n:04d}_gates.json", report.to_dict())
            integ.update({"verdict": "pass" if report.passed else "fail", "failed": report.failed(),
                          "summary": report.summary()})
            self._save()  # R3: the verdict is on disk before any commit
        if integ["verdict"] == "no_changes":
            return "no_changes"
        marker = self._marker(k, n, cpt)
        tail = f"\n\n{marker}, handoff={mode}\nGates: {integ['summary']}"
        if integ["verdict"] == "pass":
            if "commit" not in integ:
                found = self.git.tip_message("HEAD")
                if found and marker + "," in found[1]:
                    sha = found[0]  # a killed runner had committed but not saved
                else:
                    title = self._agent_commit_title() or f"Cycle {self.label(k)} session {n}: verified progress"
                    sha = self.git.commit_all(title + tail, self.cfg["commit_exclude"])
                integ["commit"] = sha
                rec["integrated"] = "committed"
                self.state["pending_push"] = True
                self._save()  # E7: recorded before the push
                if report is not None:
                    self._maybe_promote(report)
                self._event("integrated", f"session {n} passed gates; committed {sha[:10] if sha else '-'}", sha=sha)
            self._push(f"session {n}")
            return "committed"
        # failed gates: preserve the work on a candidate branch
        if "candidate" not in integ:
            integ["candidate"] = self.git.unique_branch(f"candidate/c{self.label(k):02d}-s{n:04d}"
                                                        + ("-checkpoint" if mode == "checkpoint" else ""))
            self._save()  # R3: the branch name is on disk before the checkout
        cand = integ["candidate"]
        if "candidate_commit" not in integ:
            found = self.git.tip_message(f"refs/heads/{cand}") if self.git.branch_exists(cand) else None
            if found and marker + "," in found[1]:
                sha = found[0]
                if self.git.branch() != self.cfg["branch"]:
                    self.git.ensure_branch(self.cfg["branch"])
            else:
                ledgers = [str(self._run_path(self.cfg["legacy_ledger"]).relative_to(self.paths.repo)),
                           str(self._run_path(self.cfg["usage_ledger"]).relative_to(self.paths.repo))]
                sha = self.git.commit_to_candidate(cand, f"Candidate (failed gates: {', '.join(integ['failed'])}){tail}",
                                                   self.cfg["commit_exclude"] + ledgers)
            integ["candidate_commit"] = sha
            rec["integrated"] = "candidate"
            secrets_failed = "no_secrets" in integ["failed"]
            if secrets_failed:
                integ["candidate_held"] = "no_secrets failed: kept local, never pushed"
            else:
                self.state.setdefault("pending_candidates", []).append(cand)
            self._save()
            self._event("candidate", f"session {n} failed gates {integ['failed']}; preserved on {cand}"
                        + (" (LOCAL ONLY: a secret was found; not pushed)" if secrets_failed else ""), sha=sha)
        self._flush_pending(final=False)
        return "candidate"

    def integrate(self, k: int, n: int, mode: str) -> str:
        """Gate and commit outstanding work outside a session (cycle checkpoints)."""
        inf = {"n": n, "cycle": k, "mode": mode, "invocation_id": f"{self.state['run_id']}/checkpoint-{n}",
               "stage": "collected", "checkpoint": True}
        return self._integrate_session(inf)

    def _agent_commit_title(self) -> str | None:
        p = self.paths.state_dir / "commit_message.txt"
        if p.exists():
            title = p.read_text(encoding="utf-8").strip().splitlines()
            p.unlink()
            if title:
                return re.sub(r"\s+", " ", title[0])[:100]
        return None

    def _maybe_promote(self, report) -> None:
        bench = next((r for r in report.results if r.name == "benchmark_non_regression"), None)
        if not bench or "f1" not in bench.data:
            return
        champ = self.champion()
        if champ is None or bench.data["f1"] > champ.get("f1", -1):
            new = {"benchmark": bench.data.get("benchmark"), "f1": bench.data["f1"],
                   "precision": bench.data.get("precision"), "recall": bench.data.get("recall"),
                   "promoted_at": iso(self.clock.now()), "commit": self.git.head()}
            atomic_write_json(self.paths.champion, new)
            self.git.commit_all(f"Promote research champion: elicitation f1 {new['f1']}", self.cfg["commit_exclude"])
            self.state["pending_push"] = True
            self._event("champion", f"new champion f1={new['f1']}")

    # ---------------------------------------------------------------- delivery
    def _pending(self) -> bool:
        return bool(self.state.get("pending_push") or self.state.get("pending_tags")
                    or self.state.get("pending_candidates"))

    def _push(self, why: str) -> bool:
        res = self.git.push(self.cfg["branch"], retries=int(self.cfg["push_retries"]))
        self.state["pending_push"] = not res.ok
        if res.ok:
            self.state["last_pushed_sha"] = res.local_sha
            self._event("pushed", f"{why}: remote {self.cfg['branch']} = {res.local_sha[:10]} (verified)")
        else:
            self._event("push_failed", f"{why}: local commit kept, will retry: {res.error[:200]}")
        self._save()
        return res.ok

    def _flush_pending(self, final: bool) -> bool:
        """Retry every pending push (E9). With ``final``, bounded backoff; returns True when nothing is pending."""
        attempts = int(self.cfg["final_push_attempts"]) if final else 1
        delay = float(self.cfg["final_push_backoff_seconds"])
        for attempt in range(1, attempts + 1):
            if self.state.get("pending_push"):
                self._push("retry" if not final else f"final delivery, attempt {attempt}")
            for t in list(self.state.get("pending_tags") or []):
                try:
                    self.git.ensure_tag(t["tag"], t["commit"], t["message"])
                    self.state["pending_tags"].remove(t)
                    c = self.state["cycles"].get(str(t["cycle"]), {})
                    c["tag"], c["tag_verified"] = t["tag"], True
                    self._event("tag_pushed", f"{t['tag']} at {t['commit'][:10]} verified on the remote")
                except GitError as ex:
                    self._event("tag_failed", str(ex)[:300])
            for cand in list(self.state.get("pending_candidates") or []):
                res = self.git.push(cand, retries=0)
                if res.ok:
                    self.state["pending_candidates"].remove(cand)
                    self._event("candidate_pushed", f"{cand} = {res.local_sha[:10]} (verified)")
            self._save()
            if not self._pending():
                return True
            if attempt < attempts:
                self._sleep(delay)
                delay = min(delay * 2, 600.0)
        if final:
            self._event("delivery_pending", f"after {attempts} attempts the remote is still behind: "
                        f"branch {'pending' if self.state.get('pending_push') else 'ok'}, "
                        f"tags {[t['tag'] for t in self.state.get('pending_tags') or []]}, "
                        f"candidates {self.state.get('pending_candidates')}")
        return not self._pending()

    # ------------------------------------------------------------ checkpoints
    def checkpoint_cycle(self, k: int, final_reason: str = "") -> None:
        c = self.state["cycles"].setdefault(str(k), {})
        if c.get("checkpointed"):
            return
        now = self.clock.now()
        s, e = self.cycle_window(k)
        end = min(now, e)
        if "work_commit" not in c:
            self.integrate(k, self.state["session_counter"], "checkpoint")
            c["work_commit"] = self.git.head()
            self._save()  # E6: the work commit is fixed before the checkpoint commit exists
        work_sha = c["work_commit"]
        work_pushed = True if self.state.get("last_pushed_sha") == work_sha else self._push(f"cycle {self.label(k)} work")
        if not c.get("checkpoint_commit"):
            acct = self.cycle_accounting(k, until=end)
            t = self.usage.totals()
            cp = {
                "cycle": self.label(k), "run_id": self.state["run_id"], "window": [iso(s), iso(e)],
                "started_at": iso(c.get("started_at", s)), "ended_at": iso(end),
                **{k2: round(v, 1) for k2, v in acct.items()},
                "work_commit": work_sha, "branch": self.cfg["branch"],
                "work_commit_pushed_verified": work_pushed,
                "tokens": self.ledger.for_cycle(self.label(k)),
                "usage": t.to_dict(),
                "sessions": [x for x in self.state["sessions"] if x.get("cycle") == k],
                "pauses": [p for p in self.state["pauses"] if self._overlap(p["start"], p["end"], s, e) > 0],
                "champion": self.champion(),
                "candidates": [ev["detail"] for ev in self.state["events"] if ev["kind"] == "candidate" and s <= ev["at"] < e],
                "note": final_reason,
            }
            atomic_write_json(self.paths.checkpoints / f"cycle_{self.label(k):02d}.json", cp)
            self.write_cycle_report(k, cp)
            sha = self.git.commit_all(f"Cycle {self.label(k)} checkpoint: report and state snapshot", self.cfg["commit_exclude"])
            c["checkpoint_commit"] = sha or self.git.head()
            self.state["pending_push"] = True
            self._save()
        pushed = self._push(f"cycle {self.label(k)} checkpoint")
        tag = f"tbs-cycle-{self.label(k):02d}"
        if not c.get("tag_verified"):
            msg = f"TBS cycle {self.label(k)} checkpoint ({self.state['run_id']})"
            try:
                self.git.ensure_tag(tag, c["checkpoint_commit"], msg)
                c["tag"], c["tag_verified"] = tag, True
            except GitError as ex:
                self._event("tag_failed", str(ex)[:300])
                if "not moved" not in str(ex):  # a conflict is never retried into an overwrite
                    pend = self.state.setdefault("pending_tags", [])
                    if not any(t["tag"] == tag for t in pend):
                        pend.append({"tag": tag, "commit": c["checkpoint_commit"], "message": msg, "cycle": k})
        c.update({"checkpointed": True, "ended_at": end, "pushed": pushed})
        self._event("cycle_checkpoint", f"cycle {self.label(k)} closed at {c['checkpoint_commit'][:10]}; "
                    f"pushed={pushed}; tag {'verified' if c.get('tag_verified') else 'pending or conflict (not overwritten)'}",
                    cycle=k)

    def write_cycle_report(self, k: int, cp: dict[str, Any]) -> Path:
        path = self.paths.repo / self.cfg["report_file"].format(label=self.label(k))
        h = lambda sec: f"{sec/3600:.2f} h"
        sess = cp["sessions"]
        ok = sum(1 for x in sess if x.get("integrated") == "committed")
        u = cp["usage"]
        block = "\n".join([
            "<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->",
            "## Runner record",
            "",
            f"- Run: `{cp['run_id']}`, cycle {cp['cycle']} window {cp['window'][0]} to {cp['window'][1]}",
            f"- Actual start: {cp['started_at']}; checkpoint at: {cp['ended_at']}",
            f"- Active (agent sessions): {h(cp['active_seconds'])}; paused: {h(cp['paused_seconds'])}; "
            f"idle/overhead: {h(cp['idle_seconds'])}",
            f"- Sessions: {len(sess)} ({ok} committed after passing gates)",
            f"- Work commit: `{cp['work_commit']}` on `{cp['branch']}`; pushed and read back from remote: "
            f"{'yes' if cp['work_commit_pushed_verified'] else 'NO (push failed; local commit kept, retry pending)'}",
            f"- This report is committed on top of the work commit and tagged `tbs-cycle-{cp['cycle']:02d}` if that tag did not already exist",
            f"- Usage ledger (`{self.cfg['usage_ledger'].format(run_id=cp['run_id'])}`): {u['total_tokens']:,} tokens known "
            f"over {u['invocations']} invocation(s); complete: {'yes' if u['complete'] else 'NO'}; input {u['usage']['input_tokens']:,}, "
            f"output {u['usage']['output_tokens']:,}, cache write {u['usage']['cache_creation_input_tokens']:,}, "
            f"cache read {u['usage']['cache_read_input_tokens']:,}; estimated USD {u['cost_usd_estimate']:.2f} (CLI list-price estimate, not a bill)",
            *( [f"  - open: {x['invocation_id']}: {x['reason']}" for x in u['unknown'] + u['partial']] ),
            f"- Research champion: {json.dumps(cp['champion']) if cp['champion'] else 'none'}",
            f"- Candidates that failed gates: {len(cp['candidates'])}",
            *[f"  - {c}" for c in cp["candidates"]],
            f"- Pauses: {len(cp['pauses'])}",
            *[f"  - {iso(p['start'])} to {iso(p['end'])}: {p['reason']}" for p in cp["pauses"]],
            *( [f"- Note: {cp['note']}"] if cp["note"] else [] ),
            "<!-- runner:end -->",
        ])
        if path.exists():
            text = path.read_text(encoding="utf-8")
            if "<!-- runner:begin" in text:
                text = re.sub(r"<!-- runner:begin.*?<!-- runner:end -->", lambda _m: block, text, flags=re.S)
            else:
                text = text.rstrip() + "\n\n" + block + "\n"
        else:
            text = f"# Cycle {cp['cycle']:02d} report\n\n{block}\n\n## Narrative\n\n(The agent adds findings, failed hypotheses and next-cycle priorities here.)\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    # ----------------------------------------------------------------- status
    def status(self) -> dict[str, Any]:
        st = read_json(self.paths.state) or {}
        if not st:
            return {"status": "not_initialised", "state_file": str(self.paths.state)}
        self.state = st
        now = self.clock.now()
        k = self.cycle_index(now)
        t = self.usage.totals()
        inf = st.get("inflight")
        return {
            "run_id": st["run_id"], "status": st["status"], "delivery": st.get("delivery"),
            "window": [iso(st["started_at"]), iso(st["ends_at"])], "now": iso(now),
            "cycle_by_clock": self.label(k) if 1 <= k <= self.cfg["cycles"] else ("ended" if k else "not started"),
            "phase": self.phase(now) if 1 <= k <= self.cfg["cycles"] else None,
            "sessions": len(st["sessions"]),
            "inflight": {x: inf.get(x) for x in ("n", "stage", "pid", "started_at", "deadline")} if inf else None,
            "usage": {"known_tokens": t.total_tokens, "complete": t.complete, "open_items": t.open_items,
                      "cost_usd_estimate": round(t.cost_usd_estimate, 2), "budget": self.cfg["token_budget"]},
            "paused_until": iso(st["paused_until"]) if st.get("paused_until") else None,
            "pending_push": st.get("pending_push"), "pending_tags": [x["tag"] for x in st.get("pending_tags") or []],
            "pending_candidates": st.get("pending_candidates"), "last_pushed_sha": st.get("last_pushed_sha"),
            "last_heartbeat": iso(st["last_heartbeat"]), "restarts": st.get("restarts", 0),
            "start_commit": st.get("start_commit"), "config_hash": st.get("config_hash"),
            "state_file": str(self.paths.state), "champion": self.champion(),
        }

    def reconcile(self) -> dict[str, Any]:
        """Try to close open usage items from transcripts; never invents a number."""
        self.state = read_json(self.paths.state) or {}
        if not self.state:
            raise RunnerError("no run state")
        before = self.usage.totals()
        added = []
        sessions = {s.get("invocation_id"): s for s in self.state["sessions"]}
        for item in before.unknown + before.partial:
            s = sessions.get(item["invocation_id"])
            sid = s and s.get("session_id")
            tr = transcript_usage(projects_dir(self.paths.repo), sid) if sid else None
            if tr is None:
                continue
            self.usage.append(make_event(item["invocation_id"], "partial", kind="session", lineage_id=sid,
                                         usage=tr.usage, usage_scope="self_and_children", source="reconcile:transcripts",
                                         reason="reconstructed from transcripts after the fact (a lower bound)",
                                         notes=tr.notes, event_id=f"{item['invocation_id']}/reconcile-{total(tr.usage)}"))
            added.append(item["invocation_id"])
        after = self.usage.totals()
        return {"before": before.to_dict(), "after": after.to_dict(), "reconstructed": added}


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m orchestrator")
    ap.add_argument("--repo", default=str(HERE.parent))
    ap.add_argument("--config", help="configuration file (default orchestrator/config.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--start-at", help="ISO UTC start time (default now), e.g. 2026-11-03T04:07:58Z")
    i.add_argument("--force", action="store_true", help="re-initialise; the old state is kept as run_state.<run_id>.json")
    r = sub.add_parser("run")
    r.add_argument("--max-sessions", type=int)
    sub.add_parser("status")
    sub.add_parser("stop")
    sub.add_parser("reconcile")
    a = ap.parse_args(argv)
    runner = Runner(Path(a.repo), config_file=Path(a.config).resolve() if a.config else None)
    try:
        if a.cmd == "init":
            st = runner.init(parse_iso(a.start_at) if a.start_at else None, force=a.force)
            print(f"initialised {st['run_id']}: {iso(st['started_at'])} .. {iso(st['ends_at'])}")
        elif a.cmd == "run":
            runner.git.ensure_branch(runner.cfg["branch"])
            if runner.cfg.get("keep_awake") and sys.platform == "darwin" and Path("/usr/bin/caffeinate").exists():
                # keep the Mac from idle sleep while this process lives (caffeinate exits with it)
                subprocess.Popen(["/usr/bin/caffeinate", "-i", "-s", "-w", str(os.getpid())],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            out = runner.run(a.max_sessions)
            print(out)
            if runner._pending():
                print("error: the remote is behind (pending pushes); run `python -m orchestrator run` again to "
                      "retry, or check the network and credentials", file=sys.stderr)
                return 4
            if out in ("usage_unknown", "stopped_restart_limit", "stopped_error"):
                return 5
        elif a.cmd == "status":
            print(json.dumps(runner.status(), indent=2, default=str))
        elif a.cmd == "stop":
            runner.paths.stop_flag.parent.mkdir(parents=True, exist_ok=True)
            runner.paths.stop_flag.write_text("stop\n")
            print("stop requested; the runner stops after its current session")
        elif a.cmd == "reconcile":
            print(json.dumps(runner.reconcile(), indent=2))
    except RunnerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
