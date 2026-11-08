"""python -m gates pin    # human-only: re-pin protected evaluator files
   python -m gates check  # run all gates against the working tree
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from .gates import MANIFEST, build_manifest, manifest_hash, run_gates


def main(argv: list[str]) -> int:
    repo = Path.cwd()
    cmd = argv[0] if argv else "check"
    if cmd == "pin":
        if os.environ.get("TBS_RUNNER_CHILD"):
            print("refusing: pinning the trusted manifest is a human action", file=sys.stderr)
            return 3
        m = build_manifest(repo)
        (repo / MANIFEST).write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")
        print(f"pinned {len(m['files'])} files; manifest {manifest_hash(repo)}")
        return 0
    if cmd == "check":
        # NUL-separated and unquoted, so a file whose name git would quote (non-ASCII, a tab, a quote) is still
        # checked by no_secrets and file_size (Cycle 05.1, review p02 round 3)
        raw = subprocess.run(["git", "status", "--porcelain", "-z", "-uall"], cwd=repo, capture_output=True).stdout
        fields, files, i = raw.split(b"\0"), [], 0
        while i < len(fields):
            entry = fields[i]
            i += 1
            if len(entry) < 4:
                continue
            files.append(os.fsdecode(entry[3:]))
            if entry[:1] in (b"R", b"C") and i < len(fields):
                files.append(os.fsdecode(fields[i]))
                i += 1
        champ_path = repo / "orchestrator/checkpoints/champion.json"
        champion = json.loads(champ_path.read_text()) if champ_path.exists() else None
        rep = run_gates(repo, files, None, champion)
        print(json.dumps(rep.to_dict(), indent=2))
        return 0 if rep.passed else 1
    print(__doc__)
    return 2


raise SystemExit(main(sys.argv[1:]))
