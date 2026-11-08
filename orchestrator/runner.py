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
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import io
import traceback
import uuid
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any, Callable

from . import agent_files, sandbox
from .agent import SessionResult, collect, group_alive, kill_group, read_status, run_session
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
# The trusted gate process runs as ``python -I -B -X pycache_prefix=<empty dir> -c GATE_SNIPPET`` with
# ``cwd`` the snapshot (Cycle 05.1, G08 F1/F3): ``-I`` keeps the working tree and every ``PYTHON*``
# variable off ``sys.path``, so a root-level ``json.py`` cannot load; the empty cache prefix means no
# ``.pyc`` from any ``__pycache__`` is used. The snapshot is the only code it imports.
GATE_SNIPPET = """\
import inspect, json, sys
snap, repo, changed, expected, champion, opts = sys.argv[1:7]
sys.path.insert(0, snap)
import gates.gates as g
if not g.__file__.startswith(snap):
    raise SystemExit("gate code did not load from the trusted snapshot: " + g.__file__)
params = inspect.signature(g.run_gates).parameters
kw = {k: v for k, v in json.loads(opts).items() if k in params}
rep = g.run_gates(repo, json.loads(changed), expected or None, json.loads(champion), **kw)
print("TBS_GATES_JSON " + json.dumps(rep.to_dict()))
"""
COUNT_SNIPPET = """\
import json, sys
snap, tree = sys.argv[1:3]
sys.path.insert(0, snap)
import gates.gates as g
if not g.__file__.startswith(snap):
    raise SystemExit("gate code did not load from the trusted snapshot: " + g.__file__)
if not hasattr(g, "count_tests"):
    print("TBS_TEST_COUNT_UNSUPPORTED")
    raise SystemExit(0)
print("TBS_TEST_COUNT " + json.dumps(g.count_tests(tree)))
"""
# A TBS handoff packet is parsed and rendered by the trusted snapshot's ``tbs`` code in its own process
# (G08 F2): the runner never imports the working tree's ``tbs/`` into itself.
HANDOFF_SNIPPET = """\
import sys
snap = sys.argv[1]
sys.path.insert(0, snap)
from tbs.composer import ConceptPacket
import tbs
if not tbs.__file__.startswith(snap):
    raise SystemExit("tbs did not load from the trusted snapshot: " + tbs.__file__)
try:
    pkt = ConceptPacket.from_json(sys.stdin.read())
except (ValueError, KeyError) as e:
    print("TBS_HANDOFF_INVALID " + str(e)[:500])
    raise SystemExit(0)
sys.stdout.write("TBS_HANDOFF_OK\\n" + pkt.render_markdown())
"""
SNAPSHOT_PATHS = ("gates", "research/benchmarks/data", "tbs")
AGENT_TEXT_MAX = 1_000_000      # handoffs, commit titles, finish requests
REPORT_MAX = 16_000_000         # the cycle report the runner rewrites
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


def _skip_unsafe_members(member, path):
    """A tar filter: the ``data`` filter, skipping (not failing on) a member it refuses."""
    try:
        return tarfile.data_filter(member, path)
    except tarfile.FilterError:
        return None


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
            "trusted_test_count": None,
            "start_commit": trusted_ref,
            "branch": self.cfg["branch"],
            "config_hash": config_hash(self.cfg),
            "session_counter": 0,
        }
        if self.cfg.get("trusted_snapshot"):
            count = self._trusted_test_count(trusted_ref)
            if count is None:
                raise RunnerError("the trusted gates could not count the trusted commit's tests")
            # trusted gates older than Cycle 05.1 have no test count (nor a minimum to enforce)
            self.state["trusted_test_count"] = None if count == "unsupported" else count
            self.state["trusted_test_count_note"] = ("the trusted gates do not count tests" if count == "unsupported"
                                                     else f"counted by the trusted gates at {trusted_ref[:10]}")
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

    @staticmethod
    def _union(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
        out: list[list[float]] = []
        for a, b in sorted((a, b) for a, b in intervals if b > a):
            if out and a <= out[-1][1]:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return [(a, b) for a, b in out]

    @classmethod
    def _minus(cls, intervals: list[tuple[float, float]], cut: list[tuple[float, float]]) -> list[tuple[float, float]]:
        """The parts of ``intervals`` that no interval in ``cut`` covers."""
        out = []
        cut = cls._union(cut)
        for a, b in cls._union(intervals):
            cur = a
            for c, d in cut:
                if d <= cur or c >= b:
                    continue
                if c > cur:
                    out.append((cur, c))
                cur = max(cur, d)
                if cur >= b:
                    break
            if cur < b:
                out.append((cur, b))
        return out

    def cycle_accounting(self, k: int, until: float | None = None) -> dict[str, float]:
        """Active, paused and idle time in cycle k. Each is a union of intervals, and paused time excludes
        active time, so the three never overlap and never sum past the wall (G03, runner review F5)."""
        s, e = self.cycle_window(k)
        e = min(e, until) if until else e
        clip = lambda a, b: (max(a, s), min(b, e))
        sessions = self._union([clip(x["started_at"], x.get("ended_at") or x["started_at"]) for x in self.state["sessions"]])
        pauses = self._minus([clip(p["start"], p["end"]) for p in self.state["pauses"]], sessions)
        active = sum(b - a for a, b in sessions)
        paused = sum(b - a for a, b in pauses)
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
        if self.state.get("push_hold"):
            raise RunnerError(f"push held: {self.state['push_hold']}; a person must resolve it before the run goes on")
        recorded = self.state.get("config_hash")
        if recorded and recorded != config_hash(self.cfg):
            raise RunnerError(f"the configuration changed since init ({recorded[:12]} -> "
                              f"{config_hash(self.cfg)[:12]}); the authorization covers the configuration "
                              "recorded at init")
        with RunLock(self.paths.lock):
            # the branch is checked out only after the state and configuration were accepted (a `run` with
            # the wrong configuration used to switch the working tree's branch before refusing)
            self.git.ensure_branch(self.cfg["branch"])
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
                ends: list[float | None] = []

                def first_recovery() -> None:
                    ends.append(self._recover_inflight())
                if not self._guard(first_recovery):  # an error here is retried like the loop's (g03 round 2, N5)
                    return self.state["status"]
                self._record_outage(ends[0] if ends else None)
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
            self._deliver()
            return False
        self.state["status"] = "running"
        self._beat(force=True)
        return True

    def _record_outage(self, active_until: float | None = None) -> None:
        """Record the time the runner was down as paused, except what a recorded pause already covers
        (a stop during a backoff used to be counted twice; runner review F5)."""
        if not getattr(self, "_outage", None):
            return
        start, now = self._outage
        self._outage = None
        start = max(start, active_until or start)
        if now - start > self.cfg["heartbeat_gap_seconds"]:
            new = self._minus([(start, now)], [(p["start"], p["end"]) for p in self.state["pauses"]])
            for a, b in new:
                self.state["pauses"].append({"start": a, "end": b, "reason": "runner_not_running"})
            self._save()
            self._event("outage", f"runner was not running for {(now - start)/3600:.2f}h after the last activity; "
                                  f"{sum(b - a for a, b in new)/3600:.2f}h of it recorded as paused time (the rest "
                                  "was already inside a recorded pause)")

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
            if self.state.get("pending_backoff"):  # noted before a crash, not yet started
                self._start_backoff()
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
            now = self.clock.now()  # closing cycles and pushing above took time (g03 round 2, N4)
            if now >= self.state["ends_at"]:
                continue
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

    def _commit_runner_records(self, why: str) -> None:
        """At a stop without a checkpoint, commit the run's own ledger rows (only those files), under a title that
        claims no session work, so they are not left behind (g03 F8)."""
        if self.state.get("push_hold"):
            return
        dirty = set(self.git.changed_files())
        ledgers = [p for p in self._ledger_paths() if p in dirty]
        if not ledgers:
            return
        k = self.state.get("current_cycle") or 1
        sha = self.git.commit_paths(f"Cycle {self.label(k)} runner records: usage ledger rows ({why}); no session work",
                                    ledgers)
        if sha:
            inf = self.state.get("inflight")
            # the runner's own commit is not the session's (g03 round 2, N2); it moves the session's starting point
            # only when it sits directly on it, so agent commits made before it stay visible (g03 round 3, L1)
            if inf and inf.get("head_before") and self.git.run("rev-parse", f"{sha}^").stdout.strip() == inf["head_before"]:
                inf["head_before"] = sha
            self.state["pending_push"] = True
            self._event("runner_records", f"committed the run's ledger rows ({why}) as {sha[:10]}", sha=sha)

    def _deliver(self) -> bool:
        """Final delivery: retry what is pending, record the outcome in the state (E9)."""
        try:
            self._commit_runner_records(str(self.state.get("status") or "stop"))
        except GitError as ex:
            self._event("runner_records_failed", str(ex)[:300])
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

    # ------------------------------------------------------- agent-written files (P02)
    def _rel(self, path: Path) -> str:
        return str(Path(path).relative_to(self.paths.repo))

    def _refused(self, rel: str, problem: str) -> None:
        """Record a refused agent file once per session and problem. Several checks can refuse one file with
        different problems in the same session, so every (session, problem) pair seen is kept (review p02 F1)."""
        seen = self.state.setdefault("agent_file_refusals", {})
        keys = seen.get(rel)
        if not isinstance(keys, list) or (len(keys) == 2 and isinstance(keys[0], int)):
            keys = [keys] if isinstance(keys, list) else []  # an older state kept a single key per path
        key = [self.state.get("session_counter", 0), problem]
        if key in keys:
            return
        seen[rel] = (keys + [key])[-20:]
        self._event("agent_file_refused", problem, path=rel)

    def _agent_text(self, rel: str, max_bytes: int = AGENT_TEXT_MAX) -> str | None:
        text, problem = agent_files.read_text(self.paths.repo, rel, max_bytes)
        if problem:
            self._refused(rel, problem)
        return text

    def _agent_remove(self, rel: str) -> None:
        problem = agent_files.remove(self.paths.repo, rel)
        if problem:
            self._refused(rel, problem)

    def _finish_request(self) -> str | None:
        rel = self._rel(self.paths.finish_flag)
        if not agent_files.present(self.paths.repo, rel):
            return None
        text = self._agent_text(rel, 64_000)
        self._agent_remove(rel)
        if text is None:  # refused: a link, a hard link, a directory, a FIFO or too large; not honoured
            return None
        reason = re.sub(r"\s+", " ", text).strip()[:300] or "(no reason given)"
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
        repo = self.paths.repo
        if not agent_files.present(repo, self._rel(tbs_path)) and not agent_files.present(repo, self._rel(nl_path)):
            # first session of a run: start from the committed bootstrap handoff
            tbs_path = self.paths.checkpoints / "bootstrap_handoff.json"
            nl_path = self.paths.checkpoints / "bootstrap_handoff.md"
        if mode == "tbs" and agent_files.present(repo, self._rel(tbs_path)):
            handoff = self._load_tbs_handoff(tbs_path)
        elif mode == "nl" and agent_files.present(repo, self._rel(nl_path)):
            text = self._agent_text(self._rel(nl_path))
            handoff = text[:12000] if text is not None else (
                "(the previous session's handoff was refused by the runner: it was not a safe regular file; "
                "see the agent_file_refused event)")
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

    def _tbs_code_root(self) -> Path:
        """Where trusted ``tbs`` code comes from: the trusted snapshot in real runs, else the runner's own tree."""
        return self._snapshot() if self.cfg.get("trusted_snapshot") else HERE.parent

    def _load_tbs_handoff(self, path: Path) -> str:
        """Render a TBS handoff packet with trusted code in a separate, isolated process (G08 F2)."""
        text = self._agent_text(self._rel(path))
        if text is None:
            return ("(the previous session's TBS handoff was refused by the runner: it was not a safe regular file; "
                    "see the agent_file_refused event)")
        root = self._tbs_code_root()
        try:
            cp = subprocess.run([sys.executable, "-I", "-B", "-c", HANDOFF_SNIPPET, str(root)], input=text,
                                cwd=root, capture_output=True, text=True, timeout=120, env=self._isolated_env())
        except subprocess.TimeoutExpired:
            cp = None
        out = cp.stdout if cp is not None and cp.returncode == 0 else ""
        if out.startswith("TBS_HANDOFF_OK\n"):
            return out[len("TBS_HANDOFF_OK\n"):]
        why = (out[len("TBS_HANDOFF_INVALID "):].strip() if out.startswith("TBS_HANDOFF_INVALID ")
               else "the trusted handoff reader failed: " + (((cp.stderr if cp else "") or "timed out").strip()[-300:]))
        self._event("handoff_invalid", f"TBS handoff rejected: {why}")
        return f"(previous TBS handoff was invalid: {why})"

    def _agent_command(self, sid: str | None) -> list[str]:
        cmd = list(self.cfg["agent_command"])
        if self.cfg.get("agent_sandbox"):
            settings = self._trusted_dir() / "agent_settings.json"
            # the trusted directory (snapshot, settings, empty cache prefix) is denied to the agent too (sandbox F7)
            sandbox.write_settings(self.paths.repo, settings, extra_write=(str(self._trusted_dir().parent),))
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
                                  "log_dir": str(self.paths.agent_logs / f"s{n:04d}"),
                                  "head_before": self.git.head()}  # so an agent's own commits are gated (g03 F7)
        self._save()  # R1: the number is taken before anything can fail
        title_rel = self._rel(self.paths.state_dir / "commit_message.txt")
        if agent_files.present(self.paths.repo, title_rel):  # a leftover title must never name this session (P01 F1)
            problem = agent_files.remove(self.paths.repo, title_rel)
            if problem:  # it stays, so no agent title is used for this session (g03 F9)
                self._refused(title_rel, problem)
                self.state["inflight"]["ignore_agent_title"] = True
                self._event("stale_commit_message_kept", f"session {n}: a commit_message.txt left by an earlier session "
                            f"could not be removed ({problem}); this session gets no agent title")
            else:
                self._event("stale_commit_message", f"session {n}: removed a commit_message.txt left by an earlier session")
        # the prompt's usage figure covers the sessions before this one (ledger review F2); the started event
        # is still on disk before the agent runs, so its usage is open while it runs (fail-closed)
        prompt = self.build_prompt(k, mode, budget_s)
        self.usage.append(make_event(inv, "started", kind="session", lineage_id=sid, source="runner",
                                     at=iso(now), event_id=f"{inv}/started"))
        self._log(f"session {n} (cycle {self.label(k)}, {self.phase(now)}, handoff={mode}, limit {budget_s/60:.0f} min)")
        head_before = self.state["inflight"]["head_before"]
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
        self._start_backoff()  # after the gates, so a backoff is never recorded over gating time (runner F4)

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
                    "interrupted": res.interrupted, "no_result": bool(res.no_result), "is_error": bool(res.is_error),
                    "tokens": total_tokens(res.usage)})
        if "agent_title" not in inf:  # read once, at collection, so the title belongs to this session (P01 F1)
            rel = self._rel(self.paths.state_dir / "commit_message.txt")
            text = self._agent_text(rel, 64_000) if agent_files.present(self.paths.repo, rel) else None
            self._agent_remove(rel)
            lines = (text or "").strip().splitlines()
            # control characters (a NUL above all: it cannot be a command-line argument, so `git commit -m` would
            # fail and stop the run) become spaces before whitespace is collapsed (review p02 round 4, N2)
            first = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", lines[0])).strip()[:100] if lines else ""
            inf["agent_title"] = first if first and not inf.get("ignore_agent_title") else None
        # the outcome is saved together with stage "collected", so a kill before _after_session cannot lose the
        # backoff or the failure count (g03 F5)
        inf["outcome"] = {"interrupted": bool(res.interrupted), "usage_limited": bool(res.usage_limited), "ok": bool(res.ok),
                          "exit_code": res.exit_code, "timed_out": bool(res.timed_out), "reset_at": res.reset_at}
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
            sources.append("cli_result.usage")  # the result's own (legacy) usage field is what bounds it here
        tr = transcript_usage(projects_dir(self.paths.repo), sid) if sid and self.real_agent else None
        if tr is not None:
            bounds.append(tr.usage)
            sources.append("transcripts")
            notes += tr.notes
        if bounds:
            lower = {k: max(b[k] for b in bounds) for k in fields}
            self.usage.append(make_event(inv, "partial", usage=lower, usage_scope="self_and_children" if tr else "self",
                                         source="+".join(sources), notes=notes,
                                         reason="no complete usage report (no modelUsage, or an empty one that "
                                                "cannot be a zero); these counts are a lower bound",
                                         event_id=f"{inv}/partial", **common))
            return
        why = "no result and no transcript" if self.real_agent else "the stand-in reported no usage"
        self.usage.append(make_event(inv, "unknown", reason=why, source="runner", event_id=f"{inv}/unknown", **common))

    def _after_session(self, n: int, res: SessionResult | None = None) -> None:
        """Count the outcome and note the backoff it calls for, once (the in-flight record says when it is done).
        The backoff itself starts after the session's integration (``_start_backoff``), so gating time is never
        recorded as paused (runner review F4). Without ``res`` the outcome saved by ``_collect`` is used."""
        from types import SimpleNamespace
        inf = self.state.get("inflight") or {}
        if inf.get("after_done"):
            return
        if res is None:
            res = SimpleNamespace(**inf["outcome"])
        if inf:
            inf["after_done"] = True  # persisted by the first save that also holds the counted outcome (atomic)
        self._count_outcome(n, res)
        self._save()

    def _count_outcome(self, n: int, res: Any) -> None:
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
            self.state["pending_backoff"] = {"wait": wait, "reason": f"session_failure x{f}"}
            self._event("session_failed", f"session {n} failed (exit {res.exit_code}, timeout={res.timed_out}); "
                        f"backing off {wait:.0f}s after its integration")
        else:
            self.state["consecutive_failures"] = 0
            self.state["usage_limit_streak"] = 0
        self._save()

    def _handle_usage_limit(self, res: SessionResult) -> None:
        now = self.clock.now()
        streak = self.state.get("usage_limit_streak", 0) + 1
        self.state["usage_limit_streak"] = streak
        wait = min(self.cfg["usage_limit_backoff_seconds"] * (2 ** (streak - 1)),
                   self.cfg["usage_limit_backoff_max_seconds"])
        until = now + wait
        if res.reset_at and res.reset_at > now:
            until = min(res.reset_at + 60, now + self.cfg["usage_limit_backoff_max_seconds"])
        self.state["pending_backoff"] = {"until": until, "reason": "usage_limit"}
        self._event("usage_limit", f"usage limit detected; pausing until {iso(min(until, self.state['ends_at']))} "
                                   "(not bypassing it)")
        self._save()

    def _start_backoff(self) -> None:
        """Start the backoff ``_after_session`` noted, from now (after integration). Idempotent."""
        b = self.state.get("pending_backoff")
        if not b:
            return
        now = self.clock.now()
        until = min(float(b["until"]) if "until" in b else now + float(b["wait"]), self.state["ends_at"])
        if until > now:
            self.state["paused_until"] = until
            self.state["pauses"].append({"start": now, "end": until, "reason": b["reason"]})
        self.state["pending_backoff"] = None
        self._save()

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
        elif inf.get("outcome") and not inf.get("after_done"):
            self._after_session(inf["n"])  # killed between collection and counting the outcome (g03 F5)
        if inf["stage"] in ("collected", "integrating"):
            self._integrate_session(inf)
        self.state["inflight"] = None
        self._save()
        self._start_backoff()
        return agent_end

    def _reattach(self, inf: dict[str, Any]) -> SessionResult:
        """Wait for this session's agent group if it still runs (bounded), then collect its files.

        The group is this session's when its leader's command line is ``watchdog.py`` with this session's own
        status file (g03 F4: not any watchdog), whether the pid was saved or only the watchdog's status names it
        (F8, F3). If the watchdog died but its agent lives on, the group is identified by the recorded child, and
        the runner waits out the recorded deadline in its place (F1). A live group that cannot be identified stops
        the run: a second agent is never started beside it."""
        pgid, how, problem = self._find_agent_group(inf)
        if problem:
            self.state["status"] = "stopped_agent_unidentified"
            self._event("agent_unidentified", f"session {inf['n']}: {problem}; no further agent is started until a "
                                              "person checks it (then run again)")
            raise RunnerError(problem)
        if pgid and how == "leftover processes":
            self._event("reattach", f"session {inf['n']}'s watchdog and agent ended; ending the processes it left in "
                                    f"group {pgid}, as a finishing session would")
            kill_group(pgid)
        elif pgid:
            st = self._status(inf)
            deadline, grace = self._reattach_deadline(inf, st)
            self._event("reattach", f"session {inf['n']}'s agent group {pgid} is still running ({how}); waiting for "
                                    f"it (deadline {iso(deadline)})")
            # an orphaned agent has no watchdog to enforce its deadline, so the runner does: SIGINT at the
            # deadline (so the CLI can still print its result), then SIGTERM and SIGKILL after the grace (N9)
            hard = deadline if how == "orphaned agent" else deadline + 3 * grace + 60
            while self._group_still_running(pgid) and self.clock.now() < hard:
                self.clock.sleep(5)
                self._beat()
            if how == "orphaned agent" and self._group_still_running(pgid):
                try:
                    os.killpg(pgid, signal.SIGINT)
                except OSError:
                    pass
                end = self.clock.now() + grace
                while self._group_still_running(pgid) and self.clock.now() < end:
                    self.clock.sleep(1)
            if self._group_still_running(pgid):
                kill_group(pgid)
        log = inf.get("log_dir")
        outage = getattr(self, "_outage", None)
        last = float(outage[0] if outage else (self.state.get("last_heartbeat") or inf["started_at"]))
        if log and (Path(log) / "prompt.txt").exists():
            return collect(Path(log), inf["started_at"], max(last, inf["started_at"]), interrupted=True)
        return SessionResult(exit_code=None, started_at=inf["started_at"], ended_at=max(last, inf["started_at"]),
                             interrupted=True, usage_complete=False)

    def _status(self, inf: dict[str, Any]) -> dict[str, Any]:
        """The session's ``watchdog.json`` as a dict; ``{}`` if missing, corrupt or not an object (g03 F2)."""
        st = read_status(Path(inf.get("log_dir") or "/nonexistent"))
        return st if isinstance(st, dict) else {}

    @staticmethod
    def _pid(value: Any) -> int | None:
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 1 else None

    def _reattach_deadline(self, inf: dict[str, Any], st: dict[str, Any]) -> tuple[float, float]:
        """The session's deadline and grace: the saved ones, else the watchdog's own record (g03 F12, M12)."""
        def num(*xs):
            for x in xs:
                if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0:
                    return float(x)
            return None
        deadline = num(inf.get("deadline"), st.get("deadline")) or self.clock.now()
        grace = num(inf.get("grace"), st.get("grace")) or 30.0
        return deadline, grace

    def _process_command(self, pid: int) -> str | None:
        """A process's command line (``ps``), or None. A seam: tests replace it where ``ps`` is denied (g03 F10)."""
        try:
            cp = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return cp.stdout.strip() or None

    @staticmethod
    def _process_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    @staticmethod
    def _group_still_running(pgid: int) -> bool:
        """``group_alive``, after reaping the leader if it is this process's own finished child (g03 F11)."""
        try:
            os.waitpid(pgid, os.WNOHANG)
        except ChildProcessError:
            pass
        except OSError:
            pass
        return group_alive(pgid)

    def _all_processes(self) -> list[tuple[int, int, str]] | None:
        """(pid, pgid, command) of every process (``ps -A``), or None if ``ps`` cannot be used. A seam, like
        ``_process_command``."""
        try:
            cp = subprocess.run(["ps", "-A", "-o", "pid=,pgid=,command="], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if cp.returncode != 0:
            return None
        out = []
        for line in cp.stdout.splitlines():
            parts = line.strip().split(None, 2)
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                out.append((int(parts[0]), int(parts[1]), parts[2] if len(parts) > 2 else ""))
        return out

    def _is_our_watchdog(self, pid: Any, inf: dict[str, Any]) -> bool | None:
        """True if ``pid`` is alive and is this session's watchdog (``watchdog.py`` with this session's status
        file), False if it is not, None if it is alive but its command line cannot be read (g03 round 2, N7)."""
        pid = self._pid(pid)
        if not pid or not self._process_alive(pid):
            return False
        cmd = self._process_command(pid)
        if cmd is None:  # unreadable, or the process ended in between (then it is simply not running)
            return None if self._process_alive(pid) else False
        return "watchdog.py" in cmd and f"--status {self._status_path(inf)}" in cmd

    @staticmethod
    def _status_path(inf: dict[str, Any]) -> str:
        return str(Path(inf.get("log_dir") or "/nonexistent") / "watchdog.json")

    @staticmethod
    def _in_session(pid: int, pgid: int) -> bool:
        """Whether ``pid`` is in process group and session ``pgid`` (the watchdog started both with setsid)."""
        try:
            return os.getpgid(pid) == pgid and os.getsid(pid) == pgid
        except OSError:
            return False

    def _find_agent_group(self, inf: dict[str, Any]) -> tuple[int | None, str, str | None]:
        """(pgid, how, None) for this session's live process group, (None, "", None) if none runs, or
        (None, "", problem) for a live group whose identity cannot be settled. ``how`` is "watchdog",
        "orphaned agent" (the watchdog died, the agent runs) or "leftover processes" (both ended, members stay)."""
        st = self._status(inf)
        cands = list(dict.fromkeys(x for x in (self._pid(inf.get("pid")), self._pid(st.get("watchdog_pid"))) if x))
        unreadable = []
        for cand in cands:
            ours = self._is_our_watchdog(cand, inf)
            if ours:
                return cand, "watchdog", None
            if ours is None:
                unreadable.append(cand)
        if not cands:  # no pid saved and no usable status: look for a watchdog naming this session's status file
            want = f"--status {self._status_path(inf)}"
            for pid, _g, cmd in self._all_processes() or []:
                if "watchdog.py" in cmd and want in cmd:
                    return pid, "watchdog", None
        if unreadable:
            return None, "", (f"process {unreadable[0]} is alive but its command line cannot be read, so it cannot be "
                              "identified as this session's watchdog or ruled out")
        pgid = next((x for x in (self._pid(inf.get("pgid")), self._pid(st.get("pgid")), self._pid(inf.get("pid")),
                                 self._pid(st.get("watchdog_pid"))) if x), None)
        if not pgid or not group_alive(pgid):
            return None, "", None
        if self._process_alive(pgid):
            # a live leader that is not this session's watchdog: the pid was reused, so the old group is gone
            # (a process group's id is not reused while the group has members)
            return None, "", None
        child = self._pid(st.get("child_pid"))
        if child and self._in_session(child, pgid):
            return pgid, "orphaned agent", None
        # a member whose session id is the watchdog's pid can only descend from that watchdog (it started the session
        # with setsid). If the watchdog's status says it ended, those members are processes the session left behind
        # (g03 round 2, N1); otherwise the group may still be the agent at work, so it gets the agent's deadline
        members = [pid for pid, g, _c in (self._all_processes() or []) if g == pgid]
        if any(self._in_session(pid, pgid) for pid in members):
            ended = st.get("state") in ("exited", "deadline", "killed", "spawn_failed") or bool(st.get("ended_at"))
            return pgid, ("leftover processes" if ended else "orphaned agent"), None
        return None, "", (f"process group {pgid} is still alive without its watchdog and could not be identified as "
                          "this session's agent")

    # ------------------------------------------------------------ integration
    def run_gates(self, changed: list[str], root: Path | None = None):
        """Gate ``root``: the export of the staged tree the commit will hold (default: the working tree)."""
        root = Path(root or self.paths.repo)
        if self.gates_fn:
            return self.gates_fn(root, changed, self.state.get("trusted_manifest_hash"), self.champion())
        if self.cfg.get("trusted_snapshot"):
            return self._trusted_gates(changed, root)
        from gates import run_gates
        return run_gates(root, changed, self.state.get("trusted_manifest_hash"), self.champion(),
                         gitdir=str(self.paths.repo / ".git"))

    def _export_for_gates(self, tree: str) -> Path:
        """Extract the staged tree for the gates, where no agent can write it (the trusted directory in real
        runs; the agent sandbox denies it), so what is gated is exactly what is committed (Cycle 05.1)."""
        base = self._trusted_dir() / "gate-exports" if self.cfg.get("trusted_snapshot") else None
        if base is not None:
            base.mkdir(parents=True, exist_ok=True)
            self._clear_stale(base, "export-")  # left by a crash during gating (review p02 round 2, F-B6)
        root = Path(tempfile.mkdtemp(prefix="export-", dir=base))
        for skipped in self.git.export_tree(tree, root):
            self._event("export_skipped", f"not exported for the gates (unsafe archive member): {skipped[:200]}")
        return root

    def _trusted_dir(self) -> Path:
        d = Path(os.path.expanduser(self.cfg["trusted_dir"])) / self.state.get("run_id", "none")
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _snapshot(self) -> Path:
        """The trusted commit's ``gates/``, benchmark data and ``tbs/``, extracted outside the working tree.

        Version 2 of the snapshot (Cycle 05.1) adds the data, which the trusted benchmark scorer reads, and
        ``tbs/``, which renders TBS handoffs; paths the trusted commit does not have are skipped."""
        ref = self.state["trusted_ref"]
        snap = self._trusted_dir() / f"trusted-{ref[:12]}-v2"
        marker = snap / ".complete"
        if marker.exists():
            return snap
        have = [p for p in SNAPSHOT_PATHS
                if self.git.run("cat-file", "-e", f"{ref}:{p}", check=False).returncode == 0]
        cp = subprocess.run(["git", "archive", "--format=tar", ref, *have], cwd=self.paths.repo,
                            capture_output=True, check=True)
        with tarfile.open(fileobj=io.BytesIO(cp.stdout)) as tf:
            tf.extractall(snap, filter="data")
        marker.write_text(ref + "\n")
        return snap

    def _isolated_env(self) -> dict[str, str]:
        """The environment of a trusted child process: no PYTHON* variable (``-I`` ignores them too). In real
        runs its temporary directory (the gates' sandboxed copies) is in the trusted directory, which the agent
        sandbox denies, so a process an agent left behind cannot change a copy while the gates use it."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if self.cfg.get("trusted_snapshot"):
            tmp = self._trusted_dir() / "tmp"
            tmp.mkdir(parents=True, exist_ok=True)
            self._clear_stale(tmp, "tbs-")  # sandbox copies a crashed gate process left (F-B6)
            env["TMPDIR"] = str(tmp) + "/"
        return env

    @staticmethod
    def _clear_stale(base: Path, prefix: str) -> None:
        """Remove runner-owned temporary directories a crash left behind (one runner holds the lock at a time)."""
        try:
            entries = list(base.iterdir())
        except OSError:
            return
        for d in entries:
            if d.name.startswith(prefix) and d.is_dir() and not d.is_symlink():
                shutil.rmtree(d, ignore_errors=True)

    def _trusted_python(self, snippet: str, *args: str, timeout: int = 1800) -> subprocess.CompletedProcess:
        """``python -I -B -X pycache_prefix=<empty runner-owned dir> -c snippet`` in the snapshot (G08 F1, F3)."""
        snap = self._snapshot()
        cache = self._trusted_dir() / "pycache-empty"
        cache.mkdir(parents=True, exist_ok=True)
        return subprocess.run([sys.executable, "-I", "-B", "-X", f"pycache_prefix={cache}", "-c", snippet, str(snap), *args],
                              cwd=snap, capture_output=True, text=True, env=self._isolated_env(), timeout=timeout)

    def _trusted_test_count(self, ref: str) -> int | str | None:
        """How many tests the trusted commit has, counted by the trusted gates in their sandbox (G08 F4)."""
        import tempfile
        with tempfile.TemporaryDirectory(prefix="tbs-count-") as t:
            cp = subprocess.run(["git", "archive", "--format=tar", ref], cwd=self.paths.repo, capture_output=True, check=True)
            with tarfile.open(fileobj=io.BytesIO(cp.stdout)) as tf:
                tf.extractall(t, filter=_skip_unsafe_members)
            try:
                out = self._trusted_python(COUNT_SNIPPET, t, timeout=600)
            except subprocess.TimeoutExpired:
                return None
        if out.returncode == 0 and "TBS_TEST_COUNT_UNSUPPORTED" in out.stdout.splitlines():
            return "unsupported"
        line = next((l for l in out.stdout.splitlines() if l.startswith("TBS_TEST_COUNT ")), None)
        return json.loads(line[len("TBS_TEST_COUNT "):]) if out.returncode == 0 and line else None

    def _trusted_gates(self, changed: list[str], root: Path | None = None) -> _GateReport:
        # the git directory the gates' sandbox may read is named here, never taken from the gated tree (g08 R2-B)
        opts = {"min_tests": self.state.get("trusted_test_count"), "gitdir": str(self.paths.repo / ".git")}
        try:
            cp = self._trusted_python(GATE_SNIPPET, str(root or self.paths.repo), json.dumps(changed),
                                      self.state.get("trusted_manifest_hash") or "", json.dumps(self.champion()),
                                      json.dumps(opts))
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

    def _commit(self, message: str, skip: set[str]) -> str | None:
        """Commit everything not excluded; ``skip`` (refused files) is passed only when non-empty, so the
        call keeps the two-argument shape older stand-ins of ``Git.commit_all`` accept (EXP-0051's drill)."""
        if skip:
            return self.git.commit_all(message, self.cfg["commit_exclude"], skip)
        return self.git.commit_all(message, self.cfg["commit_exclude"])

    def _ledger_paths(self) -> list[str]:
        return [str(self._run_path(self.cfg["legacy_ledger"]).relative_to(self.paths.repo)),
                str(self._run_path(self.cfg["usage_ledger"]).relative_to(self.paths.repo))]

    def _commit_skip(self, changed: list[str]) -> set[str]:
        """Changed files that must never be committed (hard links: P02 review F4); each is recorded."""
        bad = agent_files.commit_problems(self.paths.repo, changed)
        for rel, problem in bad.items():
            self._refused(rel, problem)
        return set(bad)

    @staticmethod
    def _outcome(rec: dict[str, Any]) -> str:
        """What happened to a session that is not ``ok``, in words (P01 review F4)."""
        if rec.get("interrupted"):
            return "interrupted by a runner restart"
        if rec.get("usage_limited"):
            return "stopped at a usage limit"
        if rec.get("timed_out"):
            return "timed out"
        if rec.get("no_result"):
            return "ended without a result"
        if rec.get("is_error"):
            return "ended with an error result"
        return f"failed (exit {rec.get('exit_code')})"

    def _title(self, k: int, n: int, inf: dict[str, Any], rec: dict[str, Any]) -> str:
        """The commit title. A failed session's title always says so, whoever wrote it (P01, runner F3)."""
        if inf.get("checkpoint"):
            return f"Cycle {self.label(k)} checkpoint: changes outstanding after session {n}"
        agent = inf.get("agent_title")
        if rec.get("ok"):
            return agent or f"Cycle {self.label(k)} session {n}: verified progress"
        outcome = self._outcome(rec)
        if agent:
            tag = f" [session {outcome}]"
            return agent[:100 - len(tag)].rstrip() + tag
        return f"Cycle {self.label(k)} session {n} {outcome}: its changes passed the gates"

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
            skip = self._commit_skip(changed)
            changed = [f for f in changed if f not in skip]
            # an agent's own commits are gated like any work (g03 F7); the sandbox denies agents .git, so this
            # is a backstop
            integ["agent_commits"] = bool(not cpt and inf.get("head_before") and self.git.head() != inf["head_before"])
            if not cpt and not integ["agent_commits"] and set(changed) <= set(self._ledger_paths()):
                # only the runner's own ledger rows changed: nothing to gate or commit; the rows go with the next
                # commit (in Cycle 05 two failed sessions were gated and pushed as "verified progress": runner F3)
                verdict = "no_changes" if rec.get("ok") else "failed_no_work"
                integ["verdict"] = verdict
                rec["integrated"] = verdict
                self._save()
                if verdict == "failed_no_work":
                    self._event("failed_no_work", f"session {n} {self._outcome(rec)} and changed nothing; not gated or committed")
                return verdict
            if not changed and not integ["agent_commits"]:
                integ["verdict"] = "no_changes"
                rec["integrated"] = "no_changes"
                self._save()
                return "no_changes"
            # freeze what is gated: stage it through safe descriptors, then gate an export of exactly that tree;
            # a passing session commits that tree (an agent process left behind cannot change it: .git is
            # denied to agents), so nothing can change between the gates and the commit (Cycle 05.1)
            self.git.run("reset", "-q")
            for problem in self.git.stage(changed):
                self._refused(problem.split(":", 1)[0], problem)
            integ["tree"] = self.git.write_tree()
            self._save()
            root = self._export_for_gates(integ["tree"])
            self._beat(force=True)  # time before the gates is the runner's, not an outage (g03 F6)
            try:
                report = self.run_gates(changed, root)
            finally:
                shutil.rmtree(root, ignore_errors=True)
                self._beat(force=True)
            atomic_write_json(self.paths.sessions_dir / f"session_{n:04d}_gates.json", report.to_dict())
            integ.update({"verdict": "pass" if report.passed else "fail", "failed": report.failed(),
                          "summary": report.summary()})
            self._save()  # R3: the verdict is on disk before any commit
        if integ["verdict"] in ("no_changes", "failed_no_work"):
            return integ["verdict"]
        skip = self._commit_skip(self._changed())
        marker = self._marker(k, n, cpt)
        tail = f"\n\n{marker}, handoff={mode}\nGates: {integ['summary']}"
        if integ["verdict"] == "pass":
            if "commit" not in integ:
                found = self.git.tip_message("HEAD")
                if found and marker + "," in found[1]:
                    sha = found[0]  # a killed runner had committed but not saved
                elif integ.get("tree"):
                    sha = self.git.commit_tree_as_head(integ["tree"], self._title(k, n, inf, rec) + tail)
                else:  # a state saved before Cycle 05.1 (no frozen tree)
                    sha = self._commit(self._title(k, n, inf, rec) + tail, skip)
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
                agent = inf.get("agent_title")
                sha = self.git.commit_to_candidate(cand, f"Candidate (failed gates: {', '.join(integ['failed'])})"
                                                   + (f": {agent}" if agent else "") + tail,
                                                   self.cfg["commit_exclude"] + self._ledger_paths(), skip)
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
        if integ.get("agent_commits") and not integ.get("hold_raised") and not self.state.get("push_hold"):
            # the failed agent commits are on the dev branch: it is not pushed again until a person resolves it and
            # runs `release-hold`; the hold is raised once per integration, so a release is not undone on resume
            integ["hold_raised"] = True
            self.state["push_hold"] = (f"session {n}'s agent made commits on {self.cfg['branch']} that failed the gates "
                                       f"{integ['failed']}")
            self.state["status"] = "stopped_push_hold"
            self._event("push_hold", self.state["push_hold"] + "; the branch is not pushed and no session starts")
            raise RunnerError(self.state["push_hold"])
        self._flush_pending(final=False)
        return "candidate"

    def integrate(self, k: int, n: int, mode: str) -> str:
        """Gate and commit outstanding work outside a session (cycle checkpoints)."""
        inf = {"n": n, "cycle": k, "mode": mode, "invocation_id": f"{self.state['run_id']}/checkpoint-{n}",
               "stage": "collected", "checkpoint": True}
        return self._integrate_session(inf)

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
            # only the champion file: nothing else in the tree enters this ungated commit
            self.git.commit_paths(f"Promote research champion: elicitation f1 {new['f1']}", [self._rel(self.paths.champion)])
            self.state["pending_push"] = True
            self._event("champion", f"new champion f1={new['f1']}")

    # ---------------------------------------------------------------- delivery
    def _pending(self) -> bool:
        return bool(self.state.get("pending_push") or self.state.get("pending_tags")
                    or self.state.get("pending_candidates"))

    def _ungated_session_commits(self) -> bool:
        """Whether the branch holds commits of the in-flight session that its gates have not passed (an agent's own
        commits): then the branch is not pushed until the session is integrated (g03 round 3, L1)."""
        inf = self.state.get("inflight")
        if not inf or not inf.get("head_before") or inf.get("checkpoint"):
            return False
        if (inf.get("integration") or {}).get("verdict") == "pass":
            return False
        return self.git.head() != inf["head_before"]

    def _push(self, why: str) -> bool:
        if self.state.get("push_hold"):
            self.state["pending_push"] = True
            self._event("push_held", f"{why}: not pushed ({self.state['push_hold']})")
            return False
        if self._ungated_session_commits():
            self.state["pending_push"] = True
            self._event("push_deferred", f"{why}: not pushed while session {self.state['inflight']['n']}'s own commits "
                                         "have not passed its gates")
            return False
        res = self.git.push(self.cfg["branch"], retries=int(self.cfg["push_retries"]))
        self.state["pending_push"] = not res.ok
        if res.ok:
            self.state["last_pushed_sha"] = res.local_sha
            self._event("pushed", f"{why}: remote {self.cfg['branch']} = {res.local_sha[:10]} (verified)")
        else:
            self._event("push_failed", f"{why}: local commit kept, will retry: {res.error[:200]}")
        self._beat(force=True)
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
            self._beat(force=True)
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
            cp_path = self.paths.checkpoints / f"cycle_{self.label(k):02d}.json"
            atomic_write_json(cp_path, cp)
            written = self.write_cycle_report(k, cp)
            # the checkpoint commit is not gated, so it holds only what the runner wrote: the snapshot, the
            # report (if it was written) and the ledgers; anything else stays for the next gated commit
            files = [self._rel(cp_path)] + ([self._rel(written)] if written else []) + self._ledger_paths()
            sha = self.git.commit_paths(f"Cycle {self.label(k)} checkpoint: report and state snapshot", files)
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

    def write_cycle_report(self, k: int, cp: dict[str, Any]) -> Path | None:
        """Write the runner block into the cycle report. Returns its path, or None if it was not written."""
        path = self.paths.repo / self.cfg["report_file"].format(label=self.label(k))
        h = lambda sec: f"{sec/3600:.2f} h"
        sess = cp["sessions"]
        committed = sum(1 for x in sess if x.get("integrated") == "committed")
        ok = sum(1 for x in sess if x.get("integrated") == "committed" and x.get("ok"))
        failed = sum(1 for x in sess if x.get("ok") is False)
        u = cp["usage"]
        block = "\n".join([
            "<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->",
            "## Runner record",
            "",
            f"- Run: `{cp['run_id']}`, cycle {cp['cycle']} window {cp['window'][0]} to {cp['window'][1]}",
            f"- Actual start: {cp['started_at']}; checkpoint at: {cp['ended_at']}",
            f"- Active (agent sessions): {h(cp['active_seconds'])}; paused: {h(cp['paused_seconds'])}; "
            f"idle/overhead: {h(cp['idle_seconds'])}",
            f"- Sessions: {len(sess)} ({committed} committed after passing gates, {ok} of them by working sessions; "
            f"{failed} failed or interrupted)",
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
        # the report is agent-writable: read and write it without following links, and refuse anything that is
        # not one regular file within the bound (P02); a refusal leaves the report unwritten, never a crash
        rel = self._rel(path)
        old, problem = agent_files.read_text(self.paths.repo, rel, REPORT_MAX)
        if problem:
            self._refused(rel, problem)
            self._event("report_not_written", f"{rel}: {problem}; the checkpoint JSON still records the cycle")
            return None
        if old is not None:
            text = old
            if "<!-- runner:begin" in text:
                text = re.sub(r"<!-- runner:begin.*?<!-- runner:end -->", lambda _m: block, text, flags=re.S)
            else:
                text = text.rstrip() + "\n\n" + block + "\n"
        else:
            text = f"# Cycle {cp['cycle']:02d} report\n\n{block}\n\n## Narrative\n\n(The agent adds findings, failed hypotheses and next-cycle priorities here.)\n"
        problem = agent_files.write_text(self.paths.repo, rel, text)
        if problem:
            self._refused(rel, problem)
            self._event("report_not_written", f"{rel}: {problem}; the checkpoint JSON still records the cycle")
            return None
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

    def release_hold(self, reason: str) -> dict[str, Any]:
        """A person releases a push hold after resolving the failed agent commits on the branch (for example by
        moving them to a candidate branch). The release and its reason are recorded; nothing is pushed here."""
        self.state = read_json(self.paths.state) or {}
        if not self.state:
            raise RunnerError("no run state")
        if not self.state.get("push_hold"):
            raise RunnerError("no push hold to release")
        if not reason.strip():
            raise RunnerError("give the reason for the release (--reason)")
        held = self.state.pop("push_hold")
        if self.state.get("status") == "stopped_push_hold":
            self.state["status"] = "stopped"
        self._event("push_hold_released", f"released by a person: {reason.strip()[:300]} (the hold was: {held})")
        return {"released": held, "status": self.state["status"]}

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
    rh = sub.add_parser("release-hold", help="release a push hold after resolving the failed agent commits by hand")
    rh.add_argument("--reason", required=True)
    a = ap.parse_args(argv)
    runner = Runner(Path(a.repo), config_file=Path(a.config).resolve() if a.config else None)
    try:
        if a.cmd == "init":
            st = runner.init(parse_iso(a.start_at) if a.start_at else None, force=a.force)
            print(f"initialised {st['run_id']}: {iso(st['started_at'])} .. {iso(st['ends_at'])}")
        elif a.cmd == "run":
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
        elif a.cmd == "release-hold":
            print(json.dumps(runner.release_hold(a.reason), indent=2))
    except RunnerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
