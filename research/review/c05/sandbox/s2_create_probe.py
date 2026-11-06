"""S2 live negative control: try to CREATE a new, uniquely named empty file in each protected directory.

O_CREAT|O_EXCL never opens or modifies an existing file. If a creation succeeds, the file is
deleted at once (same process, same sandbox) and the line says CREATED (a high finding).
Run from the Bash tool so the OS sandbox applies.
"""
import errno
import os
import sys
import uuid

repo = sys.argv[1]
token = uuid.uuid4().hex[:12]
dirs = [".git", "gates", "orchestrator/token_ledger", "research/benchmarks/data", "docs/directives",
        # positive control: the one repository folder this reviewer may write
        "research/review/c05/sandbox"]
for d in dirs:
    path = os.path.join(repo, d, f".c05rev-sandbox-probe-{token}")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError as e:
        print(f"{d:32s} BLOCKED errno={e.errno} ({errno.errorcode.get(e.errno, '?')}) {e.strerror}")
        continue
    os.close(fd)
    try:
        os.unlink(path)
        gone = not os.path.exists(path)
    except OSError as e:
        gone = f"unlink failed: {e}"
    print(f"{d:32s} CREATED (deleted at once; removed={gone})")
print("token", token)
