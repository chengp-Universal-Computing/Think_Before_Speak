"""What ``python3 -m gates pin`` would write, computed in memory; nothing is written (Cycle 05.1).

    python3 -B research/experiments/C05_1/pin_values.py            # from the repository root

Prints the protected set, each file's sha256, the exact manifest text ``pin`` would write, its sha256
(the hash the runner records at ``init``), and how it differs from the manifest committed now.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from gates.gates import MANIFEST, PROTECTED, build_manifest  # noqa: E402


def main() -> int:
    m = build_manifest(ROOT)
    text = json.dumps(m, indent=2, sort_keys=True) + "\n"  # byte for byte what `pin` writes
    current = (ROOT / MANIFEST).read_bytes()
    cur = json.loads(current)["files"]
    print(json.dumps({
        "protected": list(PROTECTED),
        "files": m["files"],
        "missing": [f for f, h in m["files"].items() if h is None],
        "proposed_manifest_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "current_manifest_sha256": hashlib.sha256(current).hexdigest(),
        "changed_from_current": sorted(f for f in set(m["files"]) | set(cur) if m["files"].get(f) != cur.get(f)),
        "proposed_manifest_text": text,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
