"""User-level launchd supervision of the runner (Cycle 05).

    python3 -m orchestrator.supervisor plist     --config orchestrator/config.cycle05.json  # print, install nothing
    python3 -m orchestrator.supervisor install   --config orchestrator/config.cycle05.json  # write the job and start it
    python3 -m orchestrator.supervisor status    --config orchestrator/config.cycle05.json
    python3 -m orchestrator.supervisor stop      --config orchestrator/config.cycle05.json  # graceful: after this session
    python3 -m orchestrator.supervisor stop-now  --config orchestrator/config.cycle05.json  # SIGTERM to the runner
    python3 -m orchestrator.supervisor uninstall                                             # remove the job

The job runs ``python3 -m orchestrator --repo <repo> --config <config> run`` under launchd in the
user's GUI domain, with an explicit PATH and HOME, and logs to
``orchestrator/state/runner/runner.log``. launchd owns the process, so it keeps running when the
terminal, the SSH connection or the Claude Code session that installed it goes away, as long as
the Mac is on; the runner holds ``caffeinate`` against idle sleep (``keep_awake``).

``KeepAlive`` restarts the job only after it was ended by a signal (a crash), never after a normal
exit, so a finished or stopped run is not started again; the runner caps unclean restarts itself
(``max_restarts``) and never extends its window. ``stop`` asks for a graceful stop after the
current session. ``stop-now`` sends SIGTERM: the runner asks the agent to end its turn (SIGINT),
collects and integrates it, and exits.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

LABEL = "com.univcompute.tbs.cycle05"
REPO = Path(__file__).resolve().parents[1]


def domain() -> str:
    return f"gui/{os.getuid()}"


def plist_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / "Library/LaunchAgents" / f"{LABEL}.plist"


def job(config: Path, repo: Path = REPO, python: str | None = None, home: Path | None = None) -> dict[str, Any]:
    home = home or Path.home()
    python = python or sys.executable
    log = repo / "orchestrator/state/runner/runner.log"
    path = ":".join([str(home / ".local/bin"), str(Path(python).parent), "/usr/local/bin", "/usr/bin", "/bin",
                     "/usr/sbin", "/sbin"])
    return {
        "Label": LABEL,
        # -B: the runner never writes bytecode, and PYTHONPYCACHEPREFIX (below) means it never reads a .pyc from a
        # __pycache__ folder an agent could reach (Cycle 05.1, sandbox review F3)
        "ProgramArguments": [python, "-B", "-m", "orchestrator", "--repo", str(repo), "--config", str(config), "run"],
        "WorkingDirectory": str(repo),
        "EnvironmentVariables": {"PATH": path, "HOME": str(home), "LANG": "en_US.UTF-8", "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
                                 "PYTHONPYCACHEPREFIX": str(home / "Library/Caches/tbs-runner/pycache-empty"),
                                 "TMPDIR": os.environ.get("TMPDIR") or "/tmp", "SHELL": os.environ.get("SHELL") or "/bin/zsh",
                                 "USER": os.environ.get("USER") or home.name, "LOGNAME": os.environ.get("USER") or home.name,
                                 "TBS_SUPERVISOR": f"launchd:{LABEL}"},
        "RunAtLoad": True,
        "KeepAlive": {"Crashed": True},
        "ThrottleInterval": 120,
        "ExitTimeOut": 900,
        "ProcessType": "Standard",
        "StandardOutPath": str(log),
        "StandardErrorPath": str(log),
    }


def launchctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def job_info() -> dict[str, Any]:
    cp = launchctl("print", f"{domain()}/{LABEL}")
    if cp.returncode != 0:
        return {"loaded": False}
    info: dict[str, Any] = {"loaded": True}
    for line in cp.stdout.splitlines():
        line = line.strip()
        for key in ("state", "pid", "last exit code", "runs"):
            if line.startswith(key + " = "):
                info[key.replace(" ", "_")] = line.split(" = ", 1)[1]
    return info


def runner_status(config: Path) -> dict[str, Any]:
    cp = subprocess.run([sys.executable, "-m", "orchestrator", "--repo", str(REPO), "--config", str(config), "status"],
                        cwd=REPO, capture_output=True, text=True)
    try:
        return json.loads(cp.stdout)
    except json.JSONDecodeError:
        return {"error": (cp.stderr or cp.stdout).strip()[-500:]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m orchestrator.supervisor")
    ap.add_argument("cmd", choices=("plist", "install", "status", "stop", "stop-now", "uninstall"))
    ap.add_argument("--config", type=Path, default=REPO / "orchestrator/config.cycle05.json")
    a = ap.parse_args(argv)
    config = a.config.resolve()
    if os.environ.get("TBS_RUNNER_CHILD") and a.cmd in ("install", "stop", "stop-now", "uninstall"):
        print("refusing: supervising the runner is the operator's action, not an agent session's", file=sys.stderr)
        return 3
    if a.cmd == "plist":
        sys.stdout.write(plistlib.dumps(job(config)).decode())
        return 0
    if a.cmd == "install":
        if job_info()["loaded"]:
            print(f"error: {LABEL} is already loaded; `uninstall` it first", file=sys.stderr)
            return 2
        p = plist_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        (REPO / "orchestrator/state/runner").mkdir(parents=True, exist_ok=True)
        p.write_bytes(plistlib.dumps(job(config)))
        cp = launchctl("bootstrap", domain(), str(p))
        if cp.returncode != 0:
            print(f"error: launchctl bootstrap failed: {cp.stderr.strip()}", file=sys.stderr)
            return 2
        print(json.dumps({"installed": str(p), "domain": domain(), "label": LABEL, **job_info()}, indent=2))
        return 0
    if a.cmd == "status":
        print(json.dumps({"job": job_info(), "plist": str(plist_path()), "runner": runner_status(config)}, indent=2))
        return 0
    if a.cmd == "stop":
        flag = REPO / "orchestrator/state/runner/STOP"
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("stop\n")
        print("stop requested: the runner stops after its current session and keeps its state")
        return 0
    if a.cmd == "stop-now":
        lock = REPO / "orchestrator/state/runner/runner.lock"
        try:
            pid = int(lock.read_text().strip())
            os.kill(pid, signal.SIGTERM)
        except (OSError, ValueError) as e:
            print(f"error: no running runner found ({e})", file=sys.stderr)
            return 2
        print(f"SIGTERM sent to runner pid {pid}: it ends the agent's turn, integrates it, and exits")
        return 0
    if a.cmd == "uninstall":
        cp = launchctl("bootout", f"{domain()}/{LABEL}")
        p = plist_path()
        if p.exists():
            p.unlink()
        print(f"bootout: exit {cp.returncode} {cp.stderr.strip()}; plist removed")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
