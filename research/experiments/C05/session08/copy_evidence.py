"""Session 8: copy the scratch files each Reviewer named into its topic folder, with their sha256.

Usage (from the repository root):
    python3 -B research/experiments/C05/session08/copy_evidence.py TOPIC FILE [FILE ...]

FILE is relative to /tmp/claude-501/s08rev-TOPIC/scratch and may contain one folder level
(`probes/x.py`). Each file is copied byte for byte to research/review/c05/TOPIC/FILE; an existing
destination file is never overwritten. Prints `sha256  path` per file.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    topic, files = argv[0], argv[1:]
    src_root = Path("/tmp/claude-501") / ("s08rev-" + topic) / "scratch"
    dst_root = ROOT / "research" / "review" / "c05" / topic
    bad = 0
    for name in files:
        if name.startswith("/") or ".." in Path(name).parts:
            print("REFUSED", name)
            bad += 1
            continue
        src, dst = src_root / name, dst_root / name
        if not src.is_file() or src.is_symlink():
            print("MISSING", name)
            bad += 1
            continue
        if dst.exists():
            print("EXISTS, not overwritten", name)
            bad += 1
            continue
        data = src.read_bytes()
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        print(hashlib.sha256(data).hexdigest() + "  " + str(dst.relative_to(ROOT)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
