"""Process-group watchdog for one agent session (runner v2, Cycle 05; repairs runner defect R4).

    python3 orchestrator/watchdog.py --deadline EPOCH --grace SECONDS --status FILE -- COMMAND...

The runner starts this script as the leader of a new process group, and the agent command runs as
its child in the same group. The watchdog, not the runner, enforces the session's deadline. So a
runner that is killed (SIGKILL, a crash, a closed terminal) no longer leaves ``claude -p`` running
with no time limit, as EXP-0038's R4 found. A resumed runner reads the status file and waits for
the group, instead of starting a second agent in the same tree.

At the deadline the watchdog sends SIGINT to the agent (the CLI then ends its turn and can still
print its result), waits ``--grace`` seconds, sends SIGTERM to the whole group, waits again, and
finally SIGKILL. A SIGTERM, SIGINT or SIGHUP sent to the watchdog itself is passed on to the agent.
FILE gets the pids, the deadline, start and end times, the exit code and whether the deadline
fired; each write is atomic. Exit code: the agent's, 128 + signal if a signal ended it, or 124 if
the deadline fired. Standard library only, no imports from the repository, so it runs from any
working directory.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time


def write_status(path: str, data: dict) -> None:
    tmp = f"{path}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _wait(child: subprocess.Popen, seconds: float) -> int | None:
    try:
        return child.wait(timeout=max(0.0, seconds))
    except subprocess.TimeoutExpired:
        return None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        print("usage: watchdog.py --deadline EPOCH --grace S --status FILE -- COMMAND...", file=sys.stderr)
        return 2
    cut = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--deadline", type=float, required=True)
    ap.add_argument("--grace", type=float, default=30.0)
    ap.add_argument("--status", required=True)
    a = ap.parse_args(argv[:cut])
    command = argv[cut + 1:]
    if not command:
        print("watchdog: no command", file=sys.stderr)
        return 2
    status = {"watchdog_pid": os.getpid(), "pgid": os.getpgrp(), "deadline": a.deadline, "grace": a.grace,
              "started_at": time.time(), "child_pid": None, "state": "starting", "timed_out": False,
              "signals": [], "command0": command[0]}
    write_status(a.status, status)
    try:
        child = subprocess.Popen(command)
    except OSError as e:
        status.update(state="spawn_failed", error=str(e), ended_at=time.time(), exit_code=127)
        write_status(a.status, status)
        return 127
    status.update(child_pid=child.pid, state="running")
    write_status(a.status, status)

    def forward(signum, _frame):
        status["signals"].append({"received": signum, "at": time.time()})
        try:
            os.kill(child.pid, signum)
        except ProcessLookupError:
            pass

    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, forward)

    code = None
    while code is None and time.time() < a.deadline:
        code = _wait(child, min(5.0, a.deadline - time.time()))
    if code is None:  # the deadline fired
        status.update(state="deadline", timed_out=True)
        write_status(a.status, status)
        try:
            os.kill(child.pid, signal.SIGINT)
            status["signals"].append({"sent": "SIGINT", "at": time.time()})
        except ProcessLookupError:
            pass
        code = _wait(child, a.grace)
        if code is None:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            os.killpg(os.getpgrp(), signal.SIGTERM)
            status["signals"].append({"sent": "SIGTERM to group", "at": time.time()})
            code = _wait(child, a.grace)
        if code is None:
            status.update(state="killed", ended_at=time.time(), exit_code=None)
            status["signals"].append({"sent": "SIGKILL to group", "at": time.time()})
            write_status(a.status, status)
            os.killpg(os.getpgrp(), signal.SIGKILL)  # ends this process too
    status.update(child_returncode=code, ended_at=time.time(),
                  state="deadline" if status["timed_out"] else "exited")
    exit_code = 124 if status["timed_out"] else (128 - code if code < 0 else code)
    status["exit_code"] = exit_code
    write_status(a.status, status)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
