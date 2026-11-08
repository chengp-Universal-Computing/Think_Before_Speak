"""One bounded Claude Code subprocess per session (runner v2, Cycle 05).

The runner never starts more than one agent at a time. The child gets ``TBS_RUNNER_CHILD=1``, so a
nested runner refuses to start. Usage-limit messages are detected and reported so the runner can
pause until the limit resets; they are never worked around.

Changes from the 48-hour run's version (kept as ``orchestrator/controls/runner_c04/agent.py``):

- **No pipes.** The prompt is read from a file, and stdout and stderr go straight to files in the
  session's log directory. If the runner dies, the agent's output still reaches disk, and a
  resumed runner collects it (``collect``).
- **A watchdog owns the deadline** (``orchestrator/watchdog.py``, runner defect R4). It leads the
  agent's process group; at the deadline it sends SIGINT first, so the CLI ends its turn and
  still prints its result (EXP-0051 measured this: after SIGINT the result's ``modelUsage``
  equalled the transcripts), then SIGTERM, then SIGKILL.
- **Usage from every result.** ``collect`` reads every result object (``stream-json`` prints one
  per segment) and takes usage from the last ``modelUsage``, which is cumulative and includes
  subagents, instead of the last result's ``usage``, which is neither
  (``orchestrator/usage_sources.py``).
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .usage_sources import results as result_objects, session_id as stream_session_id, usage_from_results

WATCHDOG = Path(__file__).resolve().with_name("watchdog.py")
USAGE_LIMIT_PATTERNS = [
    re.compile(p, re.I) for p in (
        r"usage limit",
        r"rate[ -]limit",
        r"limit (has been )?reached",
        r"out of (extra )?usage",
        r"too many requests",
        r"\b429\b",
        r"quota",
    )
]
TRANSIENT_PATTERNS = [re.compile(p, re.I) for p in (r"overloaded", r"\b529\b", r"\b5\d\d\b server", r"ECONNRESET", r"network")]
EPOCH_RE = re.compile(r"limit reached\|(\d{10})")


@dataclass
class SessionResult:
    exit_code: int | None
    started_at: float
    ended_at: float
    timed_out: bool = False
    usage: dict[str, int] = field(default_factory=dict)   # the last result's ``usage`` (legacy field)
    cost_usd: float = 0.0
    num_turns: int | None = None
    session_id: str | None = None
    is_error: bool = False
    result_text: str = ""
    usage_limited: bool = False
    reset_at: float | None = None
    transient: bool = False
    stdout_tail: str = ""
    stderr_tail: str = ""
    no_result: bool = False  # exited 0 but printed no parseable result
    # runner v2
    complete_usage: dict[str, int] | None = None  # from the last modelUsage: whole process, subagents included
    usage_complete: bool | None = None            # None: a stand-in that set only ``usage``
    usage_scope: str = "self"
    usage_source: str = ""
    result_count: int = 0
    log_dir: str | None = None
    interrupted: bool = False                     # the runner died while it ran; not the agent's failure
    usage_notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return (self.exit_code == 0 and not self.is_error and not self.timed_out
                and not self.usage_limited and not self.no_result)

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items()}


def parse_output(stdout: str) -> dict[str, Any]:
    """The last result object of ``claude -p`` output (json or stream-json), else the last JSON object."""
    found = result_objects(stdout)
    if found:
        return found[-1]
    text = stdout.strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
        if isinstance(data, list):
            data = next((d for d in reversed(data) if isinstance(d, dict) and d.get("type") == "result"), {})
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        pass
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                d = json.loads(line)
                if isinstance(d, dict):
                    return d
            except json.JSONDecodeError:
                continue
    return {}


def detect_usage_limit(text: str) -> tuple[bool, float | None]:
    limited = any(p.search(text) for p in USAGE_LIMIT_PATTERNS)
    reset = None
    m = EPOCH_RE.search(text)
    if m:
        reset = float(m.group(1))
        limited = True
    return limited, reset


def read_status(log_dir: Path) -> dict[str, Any]:
    try:
        return json.loads((Path(log_dir) / "watchdog.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def collect(log_dir: Path, started_at: float, ended_at: float, exit_code: int | None = None,
            interrupted: bool = False) -> SessionResult:
    """A SessionResult from a session's log directory (also after the runner was restarted)."""
    log = Path(log_dir)
    out = (log / "stdout.jsonl").read_text(encoding="utf-8", errors="replace") if (log / "stdout.jsonl").exists() else ""
    err = (log / "stderr.txt").read_text(encoding="utf-8", errors="replace") if (log / "stderr.txt").exists() else ""
    wd = read_status(log)
    wd = wd if isinstance(wd, dict) else {}  # a corrupt or non-object status is no status (g03 F2)
    if exit_code is None:
        exit_code = wd.get("exit_code")
    timed_out = bool(wd.get("timed_out"))
    found = result_objects(out)
    data = found[-1] if found else {}
    ru = usage_from_results(found)
    usage = {k: int(v) for k, v in (data.get("usage") or {}).items() if isinstance(v, (int, float))}
    result_text = str(data.get("result") or "")
    limited, reset = detect_usage_limit("\n".join([result_text, err, "" if data else out[-20000:]]))
    if limited and exit_code == 0 and data and not data.get("is_error"):
        limited, reset = False, None  # a successful run that merely mentions "rate limit"
    transient = (not limited) and exit_code not in (0, None) and any(p.search(err + out[-20000:]) for p in TRANSIENT_PATTERNS)
    if isinstance(wd.get("ended_at"), (int, float)) and not isinstance(wd.get("ended_at"), bool):
        ended_at = float(wd["ended_at"])
    return SessionResult(
        exit_code=exit_code, started_at=started_at, ended_at=ended_at, timed_out=timed_out,
        usage=usage, cost_usd=float(ru.cost_usd or 0.0), num_turns=data.get("num_turns"),
        session_id=stream_session_id(out), is_error=bool(data.get("is_error")), result_text=result_text[-4000:],
        usage_limited=limited, reset_at=reset, transient=transient,
        stdout_tail=out[-2000:], stderr_tail=err[-2000:], no_result=(exit_code == 0 and not data),
        complete_usage=ru.usage if ru.complete else None, usage_complete=ru.complete, usage_scope=ru.scope,
        usage_source=ru.source, result_count=len(found), log_dir=str(log), interrupted=interrupted,
        usage_notes=ru.notes,
    )


def group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def kill_group(pgid: int, grace: float = 10.0) -> None:
    """SIGTERM the group, then SIGKILL whatever is left."""
    for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 0.0)):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError):  # gone, or only a zombie leader is left (g03 F11)
            return
        end = time.time() + wait
        while time.time() < end and group_alive(pgid):
            time.sleep(0.2)


def run_session(command: list[str], prompt: str, cwd: str, timeout_s: float,
                env_extra: dict[str, str] | None = None, now=time.time, *, log_dir: str | Path | None = None,
                grace_s: float | None = None, on_spawn: Callable[[dict[str, Any]], None] | None = None,
                on_wait: Callable[[], bool | None] | None = None, poll_s: float = 5.0) -> SessionResult:
    """Run one agent session under the watchdog and collect its result.

    ``on_spawn`` gets the watchdog's pid (= the process group) as soon as it exists, so the runner
    can save it before waiting. ``on_wait`` is called every ``poll_s`` seconds; if it returns True
    the session is asked to stop (SIGINT to the group, as at the deadline).
    """
    env = dict(os.environ)
    env.update(env_extra or {})
    env["TBS_RUNNER_CHILD"] = "1"
    log = Path(log_dir) if log_dir else Path(tempfile.mkdtemp(prefix="tbs-agent-"))
    log.mkdir(parents=True, exist_ok=True)
    (log / "prompt.txt").write_text(prompt, encoding="utf-8")
    started = now()
    deadline = time.time() + max(1.0, timeout_s)
    grace = grace_s if grace_s is not None else min(60.0, max(2.0, timeout_s / 20.0))
    wd_cmd = [sys.executable, str(WATCHDOG), "--deadline", f"{deadline:.3f}", "--grace", f"{grace:.1f}",
              "--status", str(log / "watchdog.json"), "--", *command]
    with open(log / "prompt.txt", "rb") as fin, open(log / "stdout.jsonl", "wb") as fout, \
            open(log / "stderr.txt", "wb") as ferr:
        proc = subprocess.Popen(wd_cmd, cwd=cwd, stdin=fin, stdout=fout, stderr=ferr, env=env,
                                start_new_session=True)
    if on_spawn:
        on_spawn({"pid": proc.pid, "pgid": proc.pid, "log_dir": str(log), "deadline": deadline, "grace": grace})
    hard_end = deadline + 3 * grace + 60
    asked_to_stop = False
    while True:
        try:
            proc.wait(timeout=poll_s)
            break
        except subprocess.TimeoutExpired:
            if on_wait and on_wait() and not asked_to_stop:
                asked_to_stop = True
                try:
                    os.killpg(proc.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
                hard_end = min(hard_end, time.time() + 3 * grace + 60)
            if time.time() > hard_end:  # the watchdog itself failed; end the group here
                kill_group(proc.pid)
                proc.wait()
                break
    kill_group(proc.pid, grace=2.0)  # anything the agent left running in its group
    wd = read_status(log)
    code = wd.get("exit_code", proc.returncode)
    return collect(log, started, now(), exit_code=code)
