"""Session 8: check that a directory is an exact copy of a commit's tree.

Usage (from the repository root):
    python3 -B research/experiments/C05/session08/clean_copy_check.py COMMIT DIR [DIR ...]

For each DIR it compares every file with the commit's blob (git's blob hash of the file's bytes,
or of the link target for a symbolic link) and lists files that are missing, different or extra.
Read-only: it runs `git ls-tree` and reads files; it writes nothing. Exit 0 only if every DIR matches.
"""
import hashlib
import os
import subprocess
import sys


def blob_sha1(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def tree_entries(commit):
    out = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", commit],
                         capture_output=True, check=True).stdout
    entries = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, kind, sha = meta.split(b" ")
        entries[path.decode()] = (mode.decode(), kind.decode(), sha.decode())
    return entries


def check(entries, root):
    missing, differ = [], []
    for path, (mode, kind, sha) in entries.items():
        full = os.path.join(root, path)
        if kind != "blob":
            differ.append(path + " (kind " + kind + ")")
            continue
        if mode == "120000":
            if not os.path.islink(full):
                missing.append(path)
                continue
            data = os.readlink(full).encode()
        else:
            if not os.path.isfile(full) or os.path.islink(full):
                missing.append(path)
                continue
            with open(full, "rb") as fh:
                data = fh.read()
        if blob_sha1(data) != sha:
            differ.append(path)
    extra = []
    for dirpath, dirnames, filenames in os.walk(root):
        for name in filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            if rel not in entries:
                extra.append(rel)
    return missing, differ, extra


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    commit, dirs = argv[0], argv[1:]
    full = subprocess.run(["git", "rev-parse", commit + "^{commit}"], capture_output=True,
                          text=True, check=True).stdout.strip()
    entries = tree_entries(full)
    print("commit", full, "files in tree:", len(entries))
    bad = 0
    for d in dirs:
        missing, differ, extra = check(entries, d)
        ok = not (missing or differ or extra)
        bad += not ok
        print(("MATCH " if ok else "DIFFER ") + d + ": missing " + str(len(missing)) + ", different "
              + str(len(differ)) + ", extra " + str(len(extra)))
        for label, items in (("missing", missing), ("different", differ), ("extra", extra)):
            for p in sorted(items)[:20]:
                print("   ", label, p)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
