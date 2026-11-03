"""python -m gates pin    # human-only: re-pin protected evaluator files
   python -m gates check  # run all gates against the working tree
"""

import json
import subprocess
import sys
from pathlib import Path

from .gates import MANIFEST, build_manifest, manifest_hash, run_gates


def main(argv: list[str]) -> int:
    repo = Path.cwd()
    cmd = argv[0] if argv else "check"
    if cmd == "pin":
        import os
        if os.environ.get("TBS_RUNNER_CHILD"):
            print("refusing: pinning the trusted manifest is a human action", file=sys.stderr)
            return 3
        m = build_manifest(repo)
        (repo / MANIFEST).write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")
        print(f"pinned {len(m['files'])} files; manifest {manifest_hash(repo)}")
        return 0
    if cmd == "check":
        out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=repo,
                             capture_output=True, text=True).stdout.splitlines()
        files = [l[3:] for l in out]
        champ_path = repo / "orchestrator/checkpoints/champion.json"
        champion = json.loads(champ_path.read_text()) if champ_path.exists() else None
        rep = run_gates(repo, files, None, champion)
        print(json.dumps(rep.to_dict(), indent=2))
        return 0 if rep.passed else 1
    print(__doc__)
    return 2


raise SystemExit(main(sys.argv[1:]))
