"""Compare a clean copy with a commit's ls-tree listing, by git blob hash.

Usage: python3 -I -B verify_tree.py LSTREE_FILE TREE_DIR
"""
import hashlib
import os
import sys


def blob_sha(path):
    if os.path.islink(path):
        data = os.readlink(path).encode()
    else:
        with open(path, "rb") as f:
            data = f.read()
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def main():
    lstree, root = sys.argv[1], sys.argv[2]
    expected = {}
    with open(lstree, encoding="utf-8") as f:
        for line in f:
            meta, path = line.rstrip("\n").split("\t", 1)
            mode, typ, sha = meta.split()
            if typ != "blob":
                print("non-blob entry", typ, path)
                continue
            expected[path] = (mode, sha)
    actual = set()
    for dirpath, dirnames, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            actual.add(os.path.relpath(full, root))
    missing = sorted(set(expected) - actual)
    extra = sorted(actual - set(expected))
    differ = []
    for path in sorted(set(expected) & actual):
        if blob_sha(os.path.join(root, path)) != expected[path][1]:
            differ.append(path)
    print("expected", len(expected), "actual", len(actual))
    print("missing", len(missing), missing[:10])
    print("extra", len(extra), extra[:10])
    print("differ", len(differ), differ[:10])


main()
