"""Session 8: how every file changed between two commits, for acceptance gate G01.

Usage (from the repository root):
    python3 -B research/experiments/C05/session08/history_diff.py BASE HEAD

For each path that `git diff --name-status --no-renames BASE HEAD` lists, it prints one class:

- added: the file is new at HEAD;
- deleted: the file is gone at HEAD;
- append-only: BASE's bytes are a prefix of HEAD's bytes;
- insert-only: every BASE line is still there, in order; lines were only inserted (difflib);
- edited: some BASE line was removed or replaced (it prints how many);
- binary: a non-text file changed.

Then it gives counts by top-level folder and lists every deleted, edited and binary path. The
classes say what changed, not whether the change was allowed: a code file may be edited, a
historical record may not. Read-only: it runs `git` read commands and writes nothing.
"""
import collections
import difflib
import subprocess
import sys

LARGE = 2_000_000  # bytes; above this only the prefix test runs


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def blob(rev, path):
    return git("show", rev + ":" + path)


def classify(base, head, path):
    old, new = blob(base, path), blob(head, path)
    if new.startswith(old):
        return "append-only", ""
    try:
        a, b = old.decode("utf-8"), new.decode("utf-8")
    except UnicodeDecodeError:
        return "binary", ""
    if len(old) > LARGE or len(new) > LARGE:
        return "edited", "large file; prefix test only"
    al, bl = a.splitlines(keepends=True), b.splitlines(keepends=True)
    removed = replaced = 0
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, al, bl, autojunk=False).get_opcodes():
        if tag == "delete":
            removed += i2 - i1
        elif tag == "replace":
            replaced += i2 - i1
    if removed == replaced == 0:
        return "insert-only", ""
    return "edited", "%d base lines removed, %d replaced" % (removed, replaced)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    base, head = (git("rev-parse", r + "^{commit}").decode().strip() for r in argv)
    print("base", base)
    print("head", head)
    out = git("diff", "--name-status", "--no-renames", "-z", base, head).split(b"\0")
    items = [(out[i].decode(), out[i + 1].decode()) for i in range(0, len(out) - 1, 2)]
    rows = []
    for status, path in items:
        if status == "A":
            rows.append((path, "added", ""))
        elif status == "D":
            rows.append((path, "deleted", ""))
        elif status in ("M", "T"):
            rows.append((path, *classify(base, head, path)))
        else:
            rows.append((path, "status " + status, ""))
    by_top = collections.defaultdict(collections.Counter)
    for path, cls, _ in rows:
        by_top[path.split("/", 1)[0] if "/" in path else "(root)"][cls] += 1
    print("paths changed:", len(rows))
    for top in sorted(by_top):
        print("  %-14s %s" % (top, dict(sorted(by_top[top].items()))))
    for cls in ("deleted", "edited", "binary"):
        listed = [(p, note) for p, c, note in rows if c == cls]
        print(cls + ":", len(listed))
        for p, note in listed:
            print("   ", p, ("(" + note + ")") if note else "")
    others = [(p, c) for p, c, _ in rows if c.startswith("status ")]
    if others:
        print("other statuses:", others)
    for cls in ("append-only", "insert-only"):
        listed = [p for p, c, _ in rows if c == cls]
        print(cls + ":", len(listed))
        for p in listed:
            print("   ", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
