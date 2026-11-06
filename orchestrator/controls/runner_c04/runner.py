"""Persistent 4 x 12-hour cycle runner for TBS autonomous development.

Launch it from an ordinary terminal (ideally inside tmux/screen or as a
service) so it outlives any single Claude Code session:

    python -m orchestrator init            # once: pins run start, trusted manifest hash
    python -m orchestrator run             # runs / resumes until the 48h window ends
    python -m orchestrator status
    python -m orchestrator stop            # graceful stop after the current session

Time model: cycle k covers [start + 12h*k, start + 12h*(k+1)) of wall-clock
time from the recorded run start. Time the runner was not running (machine
off, crash, usage-limit wait) still passes; it is recorded as paused time, not
claimed as work. The run ends at start + 48h no matter what.
"""

from __future__ import annotations

import json
import os
import re
import signal
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .agent import SessionResult, run_session
from .clock import SystemClock, iso
from .gitops import Git, GitError
from .ledger import TokenLedger, total_tokens
from .state import RunLock, atomic_write_json, read_json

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
DEFAULT_CONFIG = {
    "branch": "dev/tbs-autonomous-research",
    "remote": "origin",
    "cycles": 4,
    "cycle_hours": 12,
    "token_budget": 6_000_000_000,
    "session_timeout_minutes": 90,
    "min_session_minutes": 10,
    "max_consecutive_failures": 5,
    "failure_backoff_seconds": 120,
    "usage_limit_backoff_seconds": 1800,
    "usage_limit_backoff_max_seconds": 18000,
    "poll_seconds": 60,
    "heartbeat_gap_seconds": 600,
    "handoff_mode": "alternate",
    "allow_api_key": False,
    "agent_command": [
        "claude", "-p", "--output-format", "json",
        "--permission-mode", "acceptEdits",
        "--model", "claude-opus-5-5",
        "--effort", "max",
        "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep",
        "Bash(python3:*)", "Bash(python:*)", "Bash(git status:*)", "Bash(git diff:*)",
        "Bash(git log:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(mkdir:*)",
        "--disallowedTools", "Bash(git push:*)", "Bash(git commit:*)", "Bash(git reset:*)",
        "Bash(git checkout:*)", "Bash(git tag:*)", "Bash(python3 -m orchestrator:*)",
        "Edit(gates/**)", "Write(gates/**)", "Edit(research/benchmarks/data/**)",
        "Write(research/benchmarks/data/**)",
    ],
    "commit_exclude": [
        "orchestrator/state/*", "orchestrator/state/**", ".tbs/*", "*.log", ".env", ".env.*",
    ],
}


class RunnerError(RuntimeError):
    pass


@dataclass
class Paths:
    repo: Path

    @property
    def state_dir(self) -> Path: return self.repo / "orchestrator/state"
    @property
    def state(self) -> Path: return self.state_dir / "run_state.json"
    @property
    def lock(self) -> Path: return self.state_dir / "runner.lock"
    @property
    def stop_flag(self) -> Path: return self.state_dir / "STOP"
    @property
    def sessions_dir(self) -> Path: return self.state_dir / "sessions"
    @property
    def handoff_in(self) -> Path: return self.state_dir / "handoff.json"
    @property
    def handoff_md(self) -> Path: return self.state_dir / "handoff.md"
    @property
    def ledger(self) -> Path: return self.repo / "orchestrator/token_ledger/ledger.jsonl"
    @property
    def checkpoints(self) -> Path: return self.repo / "orchestrator/checkpoints"
    @property
    def champion(self) -> Path: return self.checkpoints / "champion.json"
    @property
    def reports(self) -> Path: return self.repo / "reports"
    @property
    def config(self) -> Path: return self.repo / "orchestrator/config.json"


def load_config(paths: Paths, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(read_json(paths.config, {}) or {})
    cfg.update(overrides or {})
    return cfg


class Runner:
    def __init__(self, repo: Path, config: dict[str, Any] | None = None, clock=None,
                 session_fn: Callable[..., SessionResult] | None = None,
                 gates_fn: Callable[..., Any] | None = None, log=None):
        self.paths = Paths(Path(repo).resolve())
        self.cfg = load_config(self.paths, config)
        self.clock = clock or SystemClock()
        self.session_fn = session_fn or run_session
        self.gates_fn = gates_fn
        self.git = Git(self.paths.repo, self.cfg["remote"], sleep=self.clock.sleep)
        self.ledger = TokenLedger(self.paths.ledger)
        self._signal_stop = False
        self._log = log or (lambda msg: print(f"[{iso(self.clock.now())}] {msg}", flush=True))
        self.state: dict[str, Any] = {}

    # ------------------------------------------------------------------ setup
    def init(self, start_at: float | None = None, force: bool = False) -> dict[str, Any]:
        existing = read_json(self.paths.state)
        if existing and not force:
            raise RunnerError(f"run already initialised ({existing['run_id']}); use `run` to resume")
        from gates import manifest_hash
        start = float(start_at if start_at is not None else self.clock.now())
        hours = self.cfg["cycles"] * self.cfg["cycle_hours"]
        self.state = {
            "schema": "tbs.run-state/0.1",
            "run_id": "run-" + uuid.uuid4().hex[:8],
            "started_at": start,
            "ends_at": start + hours * 3600,
            "status": "initialised",
            "current_cycle": 0,
            "cycles": {},
            "sessions": [],
            "pauses": [],
            "events": [],
            "last_heartbeat": start,
            "consecutive_failures": 0,
            "pending_push": False,
            "trusted_manifest_hash": manifest_hash(self.paths.repo),
            "session_counter": 0,
        }
        self._save()
        self._event("init", f"run window {iso(start)} .. {iso(self.state['ends_at'])}")
        return self.state

    # --------------------------------------------------------------- helpers
    def _save(self) -> None:
        atomic_write_json(self.paths.state, self.state)

    def _event(self, kind: str, detail: str, **data: Any) -> None:
        self.state.setdefault("events", []).append({"at": self.clock.now(), "kind": kind, "detail": detail, **data})
        self._log(f"{kind}: {detail}")
        self._save()

    def cycle_index(self, t: float) -> int:
        """1-based cycle number for time t, or 0 before start, cycles+1 after end."""
        if t < self.state["started_at"]:
            return 0
        k = int((t - self.state["started_at"]) // (self.cfg["cycle_hours"] * 3600)) + 1
        return min(k, self.cfg["cycles"] + 1)

    def cycle_window(self, k: int) -> tuple[float, float]:
        span = self.cfg["cycle_hours"] * 3600
        s = self.state["started_at"] + (k - 1) * span
        return s, s + span

    def phase(self, t: float) -> str:
        k = self.cycle_index(t)
        s, e = self.cycle_window(k)
        frac = (t - s) / (e - s)
        name = PHASES[0][0]
        for n, start in PHASES:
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
        active = sum(self._overlap(x["started_at"], x["ended_at"], s, e) for x in self.state["sessions"])
        paused = sum(self._overlap(p["start"], p["end"], s, e) for p in self.state["pauses"])
        return {"wall_seconds": max(0.0, e - s), "active_seconds": active, "paused_seconds": paused,
                "idle_seconds": max(0.0, (e - s) - active - paused)}

    def tokens_used(self) -> int:
        return self.ledger.totals()["total_tokens"]

    def champion(self) -> dict[str, Any] | None:
        return read_json(self.paths.champion)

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
        if self.state["status"] in ("completed", "budget_exhausted"):
            self._log(f"run already {self.state['status']}")
            return self.state["status"]
        with RunLock(self.paths.lock):
            self._install_signals()
            self._resume_bookkeeping()
            try:
                return self._loop(max_iterations)
            finally:
                self.state["last_heartbeat"] = self.clock.now()
                self._save()

    def _install_signals(self) -> None:
        def handler(signum, _frame):
            self._signal_stop = True
            self._log(f"signal {signum}: stopping after current step")
        try:
            signal.signal(signal.SIGINT, handler)
            signal.signal(signal.SIGTERM, handler)
        except ValueError:
            pass  # not on main thread (tests)

    def _resume_bookkeeping(self) -> None:
        now = self.clock.now()
        gap = now - float(self.state.get("last_heartbeat", now))
        if self.state["status"] != "initialised" and gap > self.cfg["heartbeat_gap_seconds"]:
            self._pause(self.state["last_heartbeat"], now, "runner_not_running")
            self._event("resume", f"runner was not running for {gap/3600:.2f}h; recorded as paused time")
        elif self.state["status"] == "initialised":
            self._event("start", "runner started")
        else:
            self._event("resume", f"resumed after {gap:.0f}s")
        self.state["status"] = "running"
        self._save()

    def _loop(self, max_iterations: int | None) -> str:
        it = 0
        while True:
            now = self.clock.now()
            self.state["last_heartbeat"] = now
            if self._signal_stop or self.paths.stop_flag.exists():
                if self.paths.stop_flag.exists():
                    self.paths.stop_flag.unlink()
                self.state["status"] = "stopped"
                self._event("stop", "graceful stop requested; state saved, resume with `run`")
                return "stopped"
            k = self.cycle_index(now)
            if k == 0:  # initialised with a future start time
                self.clock.sleep(max(1.0, min(self.cfg["poll_seconds"], self.state["started_at"] - now)))
                continue
            if self.state["current_cycle"] == 0:
                self.state["current_cycle"] = k
                self._start_cycle(k)
            # close every cycle whose window has passed (several, after long downtime)
            while self.state["current_cycle"] < k:
                self.checkpoint_cycle(self.state["current_cycle"])
                self.state["current_cycle"] += 1
                if self.state["current_cycle"] <= self.cfg["cycles"]:
                    self._start_cycle(self.state["current_cycle"])
            if now >= self.state["ends_at"] or k > self.cfg["cycles"]:
                self.state["status"] = "completed"
                self._event("complete", "48h research window ended; no further sessions will start")
                return "completed"
            if self.tokens_used() >= self.cfg["token_budget"]:
                self.checkpoint_cycle(self.state["current_cycle"], final_reason="token budget reached")
                self.state["status"] = "budget_exhausted"
                self._event("budget", "soft token ceiling reached; stopping")
                return "budget_exhausted"
            if max_iterations is not None and it >= max_iterations:
                self.state["status"] = "paused"
                self._event("iteration_cap", f"stopped after {it} sessions (test/limited mode)")
                return "paused"
            paused_until = self.state.get("paused_until")
            if paused_until and now < paused_until:
                wait = min(paused_until - now, self.cfg["poll_seconds"],
                           self.cycle_window(k)[1] - now)
                self.clock.sleep(max(1.0, wait))
                continue
            if paused_until:
                self.state["paused_until"] = None
                self._event("unpause", "pause window over")
            if self.state.get("pending_push"):
                self._push("retry")
            remaining_cycle = self.cycle_window(k)[1] - now
            if remaining_cycle < self.cfg["min_session_minutes"] * 60:
                self.clock.sleep(max(1.0, remaining_cycle))  # too little time for a session
                continue
            self._one_session(k, min(self.cfg["session_timeout_minutes"] * 60, remaining_cycle,
                                     self.state["ends_at"] - now))
            it += 1

    def _start_cycle(self, k: int) -> None:
        s, e = self.cycle_window(k)
        c = self.state["cycles"].setdefault(str(k), {})
        c.setdefault("started_at", max(s, self.clock.now()))
        c.setdefault("window", [s, e])
        self._event("cycle_start", f"cycle {k} window {iso(s)} .. {iso(e)}", cycle=k)

    # -------------------------------------------------------------- sessions
    def handoff_mode(self) -> str:
        mode = self.cfg["handoff_mode"]
        if mode == "alternate":
            return "tbs" if self.state["session_counter"] % 2 == 0 else "nl"
        return mode

    def build_prompt(self, k: int, mode: str, budget_s: float) -> str:
        goals = (read_json(CYCLE_GOALS_FILE, {}) or {}).get(str(k), {})
        template = PROMPT_FILE.read_text(encoding="utf-8") if PROMPT_FILE.exists() else "{goals}"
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
        fields = {
            "cycle": k, "cycles": self.cfg["cycles"], "phase": self.phase(now),
            "goals": json.dumps(goals, indent=2),
            "cycle_remaining_h": f"{(self.cycle_window(k)[1] - now)/3600:.2f}",
            "run_remaining_h": f"{(self.state['ends_at'] - now)/3600:.2f}",
            "session_minutes": f"{budget_s/60:.0f}",
            "tokens_used": f"{self.tokens_used():,}",
            "token_budget": f"{self.cfg['token_budget']:,}",
            "handoff_mode": mode,
            "handoff": handoff or "(no handoff from a previous session)",
            "champion": json.dumps(self.champion() or {}),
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

    def _one_session(self, k: int, budget_s: float) -> None:
        mode = self.handoff_mode()
        self.state["session_counter"] += 1
        n = self.state["session_counter"]
        prompt = self.build_prompt(k, mode, budget_s)
        self._log(f"session {n} (cycle {k}, {self.phase(self.clock.now())}, handoff={mode}, "
                  f"limit {budget_s/60:.0f} min)")
        head_before = self.git.head()
        res = self.session_fn(self.cfg["agent_command"], prompt, str(self.paths.repo), budget_s,
                              {"TBS_HANDOFF_MODE": mode, "TBS_CYCLE": str(k)})
        self.paths.sessions_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_json(self.paths.sessions_dir / f"session_{n:04d}.json", {**res.to_dict(), "prompt_chars": len(prompt)})
        rec = {"n": n, "cycle": k, "mode": mode, "started_at": res.started_at, "ended_at": res.ended_at,
               "exit_code": res.exit_code, "ok": res.ok, "usage_limited": res.usage_limited,
               "timed_out": res.timed_out, "tokens": total_tokens(res.usage)}
        self.state["sessions"].append(rec)
        self.ledger.append({"run_id": self.state["run_id"], "session": n, "cycle": k, "mode": mode,
                            "at": iso(res.ended_at), "usage": res.usage, "cost_usd": res.cost_usd,
                            "num_turns": res.num_turns, "seconds": round(res.ended_at - res.started_at, 1),
                            "ok": res.ok})
        if self.git.head() != head_before:
            self._event("agent_committed", "agent created commits despite instructions; they are kept and gated")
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
        rec["integrated"] = self.integrate(k, n, mode)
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
        until = min(until, self.state["ends_at"])
        self.state["paused_until"] = until
        self._pause(now, until, "usage_limit")
        self._event("usage_limit", f"usage limit detected; pausing until {iso(until)} (not bypassing it)")

    # ------------------------------------------------------------ integration
    def run_gates(self, changed: list[str]):
        if self.gates_fn:
            return self.gates_fn(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())
        from gates import run_gates
        return run_gates(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())

    def integrate(self, k: int, n: int, mode: str) -> str:
        """Gate the working tree. Passing work is committed and pushed to the dev
        branch; failing work is preserved on a candidate branch."""
        excl = self.cfg["commit_exclude"]
        changed = [f for f in self.git.changed_files()
                   if not any(__import__("fnmatch").fnmatch(f, p) for p in excl)]
        if not changed:
            return "no_changes"
        report = self.run_gates(changed)
        gate_file = self.paths.sessions_dir / f"session_{n:04d}_gates.json"
        atomic_write_json(gate_file, report.to_dict())
        msg_tail = f"\n\nTBS runner: cycle {k}, session {n}, handoff={mode}\nGates: {report.summary()}"
        if report.passed:
            title = self._agent_commit_title() or f"Cycle {k} session {n}: verified progress"
            sha = self.git.commit_all(title + msg_tail, excl)
            self._maybe_promote(report)
            self._event("integrated", f"session {n} passed gates; committed {sha[:10] if sha else '-'}", sha=sha)
            self._push(f"session {n}")
            return "committed"
        cand = self.git.unique_branch(f"candidate/c{k:02d}-s{n:04d}" + ("-checkpoint" if mode == "checkpoint" else ""))
        # the token ledger is the run's record, not candidate work: it stays on the dev branch
        ledger_rel = str(self.paths.ledger.relative_to(self.paths.repo))
        sha = self.git.commit_to_candidate(cand, f"Candidate (failed gates: {', '.join(report.failed())}){msg_tail}",
                                           excl + [ledger_rel])
        res = self.git.push(cand, retries=1)
        self._event("candidate", f"session {n} failed gates {report.failed()}; preserved on {cand} "
                    f"({'pushed' if res.ok else 'local only'})", sha=sha)
        return "candidate"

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
            self._event("champion", f"new champion f1={new['f1']}")

    def _push(self, why: str) -> bool:
        res = self.git.push(self.cfg["branch"])
        self.state["pending_push"] = not res.ok
        if res.ok:
            self.state["last_pushed_sha"] = res.local_sha
            self._event("pushed", f"{why}: remote {self.cfg['branch']} = {res.local_sha[:10]} (verified)")
        else:
            self._event("push_failed", f"{why}: local commit kept, will retry: {res.error[:200]}")
        self._save()
        return res.ok

    # ------------------------------------------------------------ checkpoints
    def checkpoint_cycle(self, k: int, final_reason: str = "") -> None:
        c = self.state["cycles"].setdefault(str(k), {})
        if c.get("checkpointed"):
            return
        now = self.clock.now()
        s, e = self.cycle_window(k)
        end = min(now, e)
        self.integrate(k, self.state["session_counter"], "checkpoint")
        work_sha = self.git.head()
        work_pushed = self._push(f"cycle {k} work") if not self.state.get("last_pushed_sha") == work_sha else True
        acct = self.cycle_accounting(k, until=end)
        cp = {
            "cycle": k, "run_id": self.state["run_id"], "window": [iso(s), iso(e)],
            "started_at": iso(c.get("started_at", s)), "ended_at": iso(end),
            **{k2: round(v, 1) for k2, v in acct.items()},
            "work_commit": work_sha, "branch": self.cfg["branch"],
            "work_commit_pushed_verified": work_pushed,
            "tokens": self.ledger.for_cycle(k),
            "sessions": [x for x in self.state["sessions"] if x["cycle"] == k],
            "pauses": [p for p in self.state["pauses"] if self._overlap(p["start"], p["end"], s, e) > 0],
            "champion": self.champion(),
            "candidates": [ev["detail"] for ev in self.state["events"] if ev["kind"] == "candidate" and s <= ev["at"] < e],
            "note": final_reason,
        }
        atomic_write_json(self.paths.checkpoints / f"cycle_{k:02d}.json", cp)
        self.write_cycle_report(k, cp)
        self.git.commit_all(f"Cycle {k} checkpoint: report and state snapshot", self.cfg["commit_exclude"])
        pushed = self._push(f"cycle {k} checkpoint")
        tag = f"tbs-cycle-{k:02d}"
        tagged = False
        try:
            tagged = self.git.create_tag(tag, f"TBS cycle {k} checkpoint ({self.state['run_id']})")
        except GitError as ex:
            self._event("tag_failed", str(ex))
        c.update({"checkpointed": True, "ended_at": end, "work_commit": work_sha,
                  "checkpoint_commit": self.git.head(), "pushed": pushed, "tag": tag if tagged else None})
        self._event("cycle_checkpoint", f"cycle {k} closed at {self.git.head()[:10]}; pushed={pushed}; "
                    f"tag {'created' if tagged else 'exists or failed (not overwritten)'}", cycle=k)

    def write_cycle_report(self, k: int, cp: dict[str, Any]) -> Path:
        path = self.paths.reports / f"CYCLE_{k:02d}.md"
        h = lambda sec: f"{sec/3600:.2f} h"
        tok = cp["tokens"]
        sess = cp["sessions"]
        ok = sum(1 for x in sess if x.get("integrated") == "committed")
        block = "\n".join([
            "<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->",
            "## Runner record",
            "",
            f"- Run: `{cp['run_id']}`, cycle {k} window {cp['window'][0]} to {cp['window'][1]}",
            f"- Actual start: {cp['started_at']}; checkpoint at: {cp['ended_at']}",
            f"- Active (agent sessions): {h(cp['active_seconds'])}; paused: {h(cp['paused_seconds'])}; "
            f"idle/overhead: {h(cp['idle_seconds'])}",
            f"- Sessions: {len(sess)} ({ok} committed after passing gates)",
            f"- Work commit: `{cp['work_commit']}` on `{cp['branch']}`; pushed and read back from remote: "
            f"{'yes' if cp['work_commit_pushed_verified'] else 'NO (push failed; local commit kept, retry pending)'}",
            f"- This report is committed on top of the work commit and tagged `tbs-cycle-{k:02d}` if that tag did not already exist",
            f"- Tokens (all types, from CLI usage reports): {tok['total_tokens']:,} across {tok['sessions']} sessions; "
            f"input {tok['input_tokens']:,}, output {tok['output_tokens']:,}, cache write "
            f"{tok['cache_creation_input_tokens']:,}, cache read {tok['cache_read_input_tokens']:,}",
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
            text = f"# Cycle {k:02d} report\n\n{block}\n\n## Narrative\n\n(The agent adds findings, failed hypotheses and next-cycle priorities here.)\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    # ----------------------------------------------------------------- status
    def status(self) -> dict[str, Any]:
        st = read_json(self.paths.state) or {}
        if not st:
            return {"status": "not_initialised"}
        self.state = st
        now = self.clock.now()
        k = self.cycle_index(now)
        return {
            "run_id": st["run_id"], "status": st["status"],
            "window": [iso(st["started_at"]), iso(st["ends_at"])],
            "now": iso(now), "cycle_by_clock": k if k <= self.cfg["cycles"] else "ended",
            "current_cycle": st["current_cycle"], "phase": self.phase(now) if 1 <= k <= self.cfg["cycles"] else None,
            "sessions": len(st["sessions"]), "tokens": self.ledger.totals(),
            "paused_until": iso(st["paused_until"]) if st.get("paused_until") else None,
            "pending_push": st.get("pending_push"), "last_pushed_sha": st.get("last_pushed_sha"),
            "last_heartbeat": iso(st["last_heartbeat"]),
            "champion": self.champion(),
        }


def main(argv: list[str] | None = None) -> int:
    import argparse
    from .clock import parse_iso
    ap = argparse.ArgumentParser(prog="python -m orchestrator")
    ap.add_argument("--repo", default=str(HERE.parent))
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--start-at", help="ISO UTC start time (default now), e.g. 2026-11-03T04:07:58Z")
    i.add_argument("--force", action="store_true", help="re-initialise, discarding the run state file")
    r = sub.add_parser("run")
    r.add_argument("--max-sessions", type=int)
    sub.add_parser("status")
    sub.add_parser("stop")
    a = ap.parse_args(argv)
    runner = Runner(Path(a.repo))
    try:
        if a.cmd == "init":
            st = runner.init(parse_iso(a.start_at) if a.start_at else None, force=a.force)
            print(f"initialised {st['run_id']}: {iso(st['started_at'])} .. {iso(st['ends_at'])}")
        elif a.cmd == "run":
            runner.git.ensure_branch(runner.cfg["branch"])
            print(runner.run(a.max_sessions))
        elif a.cmd == "status":
            print(json.dumps(runner.status(), indent=2, default=str))
        elif a.cmd == "stop":
            runner.paths.stop_flag.parent.mkdir(parents=True, exist_ok=True)
            runner.paths.stop_flag.write_text("stop\n")
            print("stop requested; the runner stops after its current session")
    except RunnerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
