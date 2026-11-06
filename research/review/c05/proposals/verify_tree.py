"""Compare a clean copy with a commit's blobs (read-only).

Usage: python3 -I verify_tree.py REPO COMMIT TREE
Prints counts of files: total in commit, matching, missing, different, extra.
"""
import hashlib
import os
import subprocess
import sys

repo, commit, tree = sys.argv[1:4]
out = subprocess.run(
    ["git", "-C", repo, "ls-tree", "-r", "-z", commit],
    check=True, capture_output=True,
).stdout
entries = {}
for rec in out.split(b"\0"):
    if not rec:
        continue
    meta, path = rec.split(b"\t", 1)
    mode, typ, sha = meta.split(b" ")
    entries[path.decode()] = (mode.decode(), typ.decode(), sha.decode())

missing, different, match = [], [], 0
for path, (mode, typ, sha) in sorted(entries.items()):
    full = os.path.join(tree, path)
    if typ != "blob":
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
    h = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if h == sha:
        match += 1
    else:
        different.append(path)

extra = []
for root, dirs, files in os.walk(tree):
    for name in files + [d for d in dirs if os.path.islink(os.path.join(root, d))]:
        rel = os.path.relpath(os.path.join(root, name), tree)
        if rel not in entries:
            extra.append(rel)

print("commit_files", len(entries))
print("match", match)
print("missing", len(missing), missing[:10])
print("different", len(different), different[:10])
print("extra", len(extra), extra[:10])
