"""R4 gap: a kill after the watchdog is spawned but before on_spawn's save leaves no pid in `inflight`.

    cd "$TMPDIR/c05rev-runner/tree" && python3 <this file> > <review folder>/repro_r4_unsaved_pid.out 2>&1

A real watchdog (orchestrator/watchdog.py at bf3ad7f) runs a 20 s stand-in agent in its own
process group and writes its pid to watchdog.json at once. The runner's state is set to what a
kill in that window leaves on disk: stage "agent", log_dir known, no pid. `_reattach` then returns
at once while the group is still alive, so a resumed runner would integrate the half-done tree and
start a second agent beside the first. With the pid recorded, the same call waits for the group.
Temporary repository only; the stand-in group is ended at the end.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ.pop("TBS_RUNNER_CHILD", None)  # in-process runner object on a temp repo; no agent is started by it

from orchestrator.agent import group_alive, kill_group  # noqa: E402
from orchestrator.runner import Runner  # noqa: E402


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


with tempfile.TemporaryDirectory(prefix="c05rev-runner-R4-") as t:
    root = Path(t)
    repo = root / "work"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    for k, v in (("user.email", "r@example.com"), ("user.name", "R"), ("commit.gpgsign", "false")):
        git(repo, "config", k, v)
    (repo / ".gitignore").write_text("orchestrator/state/\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "seed")
    r = Runner(repo, config={"cycles": 1, "cycle_hours": 1}, log=lambda m: print("  runner:", m))
    r.init()
    for case in ("no pid saved (kill between spawn and on_spawn)", "pid saved by on_spawn"):
        log = repo / f"orchestrator/state/runner/agent/{'a' if 'no pid' in case else 'b'}"
        log.mkdir(parents=True)
        (log / "prompt.txt").write_text("stand-in prompt\n")
        deadline = time.time() + 60
        wd = subprocess.Popen([sys.executable, str(Path("orchestrator/watchdog.py").resolve()), "--deadline", str(deadline),
                               "--grace", "1", "--status", str(log / "watchdog.json"), "--",
                               sys.executable, "-c", "import time; time.sleep(20)"],
                              stdout=open(log / "stdout.jsonl", "wb"), stderr=open(log / "stderr.txt", "wb"),
                              start_new_session=True)
        time.sleep(1.0)
        inf = {"n": 1, "cycle": 1, "mode": "tbs", "invocation_id": "x/s0001", "session_id": "sid", "stage": "agent",
               "started_at": time.time() - 1, "budget_s": 60, "log_dir": str(log)}
        if "saved" in case and "no pid" not in case:
            inf.update(pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        r.state["inflight"] = inf
        status = json.loads((log / "watchdog.json").read_text())
        t0 = time.time()
        res = r._reattach(inf)
        dt = time.time() - t0
        print(f"case: {case}")
        print(f"  watchdog.json names watchdog_pid={status['watchdog_pid'] == wd.pid} (the real pid); inflight pid={inf.get('pid')}")
        print(f"  _reattach returned after {dt:.1f}s; agent group still alive afterwards: {group_alive(wd.pid)}; "
              f"result interrupted={res.interrupted} exit_code={res.exit_code}")
        # the stand-in ends by itself within 20 s (os.killpg is refused with EPERM in the reviewer's sandbox)
        wd.wait()
        print(f"  the stand-in group ended by itself; watchdog exit {wd.returncode}")
