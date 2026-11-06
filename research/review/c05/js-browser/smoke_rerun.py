"""J5 optional re-run of the committed Chrome smoke driver from the clean copy, capped at 170 s.
Reviewer script (js-browser, Cycle 05). Writes only under $TMPDIR/c05rev-js-browser/smoke/.
Reads (never writes) the default Chrome crash database to count its files before and after.
Kills only the Chrome started for this run (matched by its scratch profile path).
"""
import os
import subprocess
import sys
import time
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp/claude-501"))
TREE = TMP / "c05rev-js-browser" / "tree"
WORK = TMP / "c05rev-js-browser" / "smoke"
CRASH = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / "Crashpad"


def crash_listing():
    if not CRASH.is_dir():
        return []
    return sorted(f"{p.relative_to(CRASH)} {p.stat().st_size} {int(p.stat().st_mtime)}"
                  for p in CRASH.rglob("*") if p.is_file())


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    log = WORK / "rerun.jsonl"
    before = crash_listing()
    print("start", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    print("crash db files before:", len(before), "dmp:", sum(".dmp" in x for x in before))
    cmd = [sys.executable, "research/experiments/C05/js/chrome_smoke.py", "--work", str(WORK), "--log", str(log)]
    print("$", " ".join(cmd[1:]), "(cwd = clean copy)")
    try:
        p = subprocess.run(cmd, cwd=TREE, capture_output=True, text=True, timeout=170)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out, err = "TIMEOUT", (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), \
            (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
    (WORK / "rerun_stdout.txt").write_text(out, encoding="utf-8")
    (WORK / "rerun_stderr.txt").write_text(err, encoding="utf-8")
    left = subprocess.run(["pgrep", "-f", str(WORK)], capture_output=True, text=True).stdout.split()
    if left:
        subprocess.run(["pkill", "-KILL", "-f", str(WORK)])
        time.sleep(1)
    left2 = subprocess.run(["pgrep", "-f", str(WORK)], capture_output=True, text=True).stdout.split()
    after = crash_listing()
    print("driver exit:", rc)
    for line in out.splitlines():
        if line.startswith(("step ", "observation browser", "observation crash", "observation cleanup")):
            print("  " + line[:300])
    print("stderr tail:", err.strip().splitlines()[-5:] if err.strip() else [])
    print("leftover pids matching the scratch folder:", left, "after kill:", left2)
    print("crash db files after:", len(after), "dmp:", sum(".dmp" in x for x in after),
          "new or changed entries:", sorted(set(after) - set(before)))
    print("end", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
