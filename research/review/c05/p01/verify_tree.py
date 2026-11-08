"""Compare a clean copy against a commit's blobs (read-only).

Usage: python3 -I -B verify_tree.py REPO COMMIT TREE_DIR
Computes git blob ids (sha1 of "blob <len>\\0" + bytes) for every file under
TREE_DIR and compares them to `git ls-tree -r COMMIT` in REPO. Symlinks are
hashed by their target text, as git does.
"""
import hashlib
import os
import subprocess
import sys


def blob_id(data: bytes) -> str:
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def main() -> int:
    repo, commit, tree = sys.argv[1:4]
    out = subprocess.run(
        ["git", "-C", repo, "ls-tree", "-r", "-z", commit],
        check=True, capture_output=True,
    ).stdout
    expected = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, kind, oid = meta.split(b" ")
        expected[path.decode()] = (mode.decode(), kind.decode(), oid.decode())

    actual = {}
    for root, dirs, files in os.walk(tree):
        for name in files + [d for d in dirs if os.path.islink(os.path.join(root, d))]:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, tree)
            if os.path.islink(full):
                data = os.readlink(full).encode()
            else:
                with open(full, "rb") as f:
                    data = f.read()
            actual[rel] = blob_id(data)

    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    differ = sorted(p for p in set(expected) & set(actual) if expected[p][2] != actual[p])
    print(f"commit files: {len(expected)}")
    print(f"tree files:   {len(actual)}")
    print(f"missing: {len(missing)}  extra: {len(extra)}  different: {len(differ)}")
    for label, items in (("MISSING", missing), ("EXTRA", extra), ("DIFFER", differ)):
        for p in items[:50]:
            print(label, p)
    return 0 if not (missing or extra or differ) else 1


if __name__ == "__main__":
    sys.exit(main())
