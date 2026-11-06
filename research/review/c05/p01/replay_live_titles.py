"""Replay: what title would the patched runner have given the live sessions 1 and 2? (read-only)

Usage: PYTHONPATH=<patched clone> python3 -B replay_live_titles.py CONFIG RUN_STATE REPO EMPTY_DIR
CONFIG: the live config.cycle05.json; RUN_STATE: the live run_state.json (only read);
REPO: the real repository (only `git show --name-only` is run); EMPTY_DIR: a scratch directory
used as the Runner's repo path (nothing is written there by this script).
"""
import json
import subprocess
import sys
from pathlib import Path

from orchestrator.runner import Runner

config, run_state, repo, empty = sys.argv[1:5]
st = json.loads(Path(run_state).read_text())
r = Runner(Path(empty), config_file=Path(config), log=lambda m: None)
r.state = {"run_id": st["run_id"]}
for n, sha in ((1, "da8aa56"), (2, "bf3ad7f")):
    rec = next(s for s in st["sessions"] if s["n"] == n)
    changed = subprocess.run(["git", "-C", repo, "show", "--name-only", "--format=", sha],
                             check=True, capture_output=True, text=True).stdout.split()
    actual = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%s", sha],
                            check=True, capture_output=True, text=True).stdout.strip()
    print(json.dumps({"session": n, "commit": sha, "changed": changed, "actual_title": actual,
                      "patched_title": r._default_title(rec["cycle"], n, rec, changed)}))
