"""One bounded Claude Code subprocess per session.

The runner never starts more than one agent at a time. The child gets
TBS_RUNNER_CHILD=1 so a nested runner refuses to start (no uncontrolled
recursion). Usage-limit messages are detected and reported so the runner can
pause until the limit resets; they are never worked around.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from dataclasses import dataclass, field
from typing import Any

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
    usage: dict[str, int] = field(default_factory=dict)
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

    @property
    def ok(self) -> bool:
        return (self.exit_code == 0 and not self.is_error and not self.timed_out
                and not self.usage_limited and not self.no_result)

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items()}


def parse_output(stdout: str) -> dict[str, Any]:
    """Parse `claude -p --output-format json` output (last JSON object wins)."""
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


def run_session(command: list[str], prompt: str, cwd: str, timeout_s: float,
                env_extra: dict[str, str] | None = None, now=time.time) -> SessionResult:
    env = dict(os.environ)
    env.update(env_extra or {})
    env["TBS_RUNNER_CHILD"] = "1"
    started = now()
    proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env, start_new_session=True)
    timed_out = False
    try:
        out, err = proc.communicate(prompt, timeout=max(1.0, timeout_s))
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_group(proc)
        out, err = proc.communicate()
    ended = now()
    data = parse_output(out or "")
    usage = {k: int(v) for k, v in (data.get("usage") or {}).items() if isinstance(v, (int, float))}
    result_text = str(data.get("result") or "")
    limited, reset = detect_usage_limit("\n".join([result_text, err or "", "" if data else (out or "")]))
    # a successful run that merely mentions "rate limit" in its answer is not limited
    if limited and proc.returncode == 0 and data and not data.get("is_error"):
        limited, reset = False, None
    transient = (not limited) and proc.returncode not in (0, None) and any(
        p.search((err or "") + (out or "")) for p in TRANSIENT_PATTERNS)
    return SessionResult(
        exit_code=proc.returncode, started_at=started, ended_at=ended, timed_out=timed_out,
        usage=usage, cost_usd=float(data.get("total_cost_usd") or data.get("cost_usd") or 0.0),
        num_turns=data.get("num_turns"), session_id=data.get("session_id"),
        is_error=bool(data.get("is_error")), result_text=result_text[-4000:],
        usage_limited=limited, reset_at=reset, transient=transient,
        stdout_tail=(out or "")[-2000:], stderr_tail=(err or "")[-2000:],
        no_result=(proc.returncode == 0 and not data),
    )


def _kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
