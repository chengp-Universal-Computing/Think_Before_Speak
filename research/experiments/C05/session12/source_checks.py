"""Session 12: check the `final-report-post` findings against their sources, read-only.

    python3 -B research/experiments/C05/session12/source_checks.py SCRATCH_DIR

SCRATCH_DIR must be a new directory under $TMPDIR. The script writes only there: it rebuilds the
tree the `final-report` Reviewer read (git archive 8e4b28f, then git apply of
research/review/c05/final-report/session11_work.diff) and compares it with HEAD and with the
working tree. It never writes into the repository and runs only read-only git commands there.
"""
import datetime
import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
scratch = Path(sys.argv[1])
scratch.mkdir(parents=True, exist_ok=False)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def show(label, b):
    print(label + ":", len(b), "bytes,", b.count(b"\n"), "lines, sha256", sha(b))


def git(*args, cwd=ROOT, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=check)


def utc(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%H:%M:%SZ")


print("now", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
print("HEAD", git("rev-parse", "HEAD").stdout.decode().strip())

# The reviewed tree.
rb = scratch / "rebuild"
rb.mkdir()
subprocess.run(["tar", "-x", "-C", str(rb)], input=git("archive", "8e4b28f").stdout, check=True)
patch = ROOT / "research/review/c05/final-report/session11_work.diff"
print("patch sha256", sha(patch.read_bytes()))
r = subprocess.run(["git", "apply", str(patch)], cwd=rb, capture_output=True, text=True)
print("git apply exit", r.returncode)

# M1: the INDEPENDENT_REVIEW_C05.md summary after its recorded append.
ir_rb = (rb / "reports/INDEPENDENT_REVIEW_C05.md").read_bytes()
notes = (ROOT / "orchestrator/state/c05/s11/notes/independent_final.md").read_bytes()
head_ir = git("show", "HEAD:reports/INDEPENDENT_REVIEW_C05.md").stdout
show("M1 reviewed tree's file", ir_rb)
show("M1 reviewed tree's file + notes/independent_final.md", ir_rb + notes)
show("M1 HEAD's file", head_ir)
show("M1 HEAD's file, first 74270 bytes", head_ir[:74270])
print("M1 HEAD starts with the reviewed tree's file:", head_ir.startswith(ir_rb))
a, b = scratch / "m1_appended_as_recorded.md", scratch / "m1_appended_as_committed.md"
a.write_bytes(notes)
b.write_bytes(head_ir[len(ir_rb):])
d = subprocess.run(["git", "diff", "--no-index", "-U0", "--", str(a), str(b)], capture_output=True, text=True)
print("M1 diff of the appended text, as recorded at 15:51:24Z against as committed:")
for line in d.stdout.splitlines():
    if line.startswith(("+", "-", "@@")) and not line.startswith(("+++", "---")):
        print("   ", line)

# M2: the draft's start time in the records.
for label, text in (("reviewed draft", (rb / "reports/CYCLE_05_STABILIZATION.md").read_text()),
                    ("HEAD report", git("show", "HEAD:reports/CYCLE_05_STABILIZATION.md").stdout.decode()),
                    ("HEAD session 11 README",
                     git("show", "HEAD:research/experiments/C05/session11/README.md").stdout.decode())):
    for i, line in enumerate(text.splitlines(), 1):
        if "about 15:22Z" in line or "about 15:23Z" in line:
            print("M2", label, "line", i, ":", line.strip())
for name in ("cr_entry.md", "final_section.md", "CYCLE_05_draft.md", "CYCLE_05_draft_reviewed.md",
             "final_section_reviewed.md", "check_record.md"):
    p = ROOT / "orchestrator/state/c05/s11" / name
    if p.exists():
        st = p.stat()
        print("M2 scratch", name, "birth", utc(st.st_birthtime), "modified", utc(st.st_mtime))

# M5: what the final-report scratch folder holds.
fs = ROOT / "research/review/c05/final-report/scratch"
print("M5 final-report/scratch:", sorted(os.listdir(fs)))

# M6: the README's section order.
readme = git("show", "HEAD:research/experiments/C05/session11/README.md").stdout.decode().splitlines()
print("M6 README headings:", [(i, line) for i, line in enumerate(readme, 1) if line.startswith("## ")])

# M7: links and FIFOs in the working tree now, and the agent files the runner reads.
found = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    if ".git" in dirnames:
        dirnames.remove(".git")
    for name in dirnames + filenames:
        full = os.path.join(dirpath, name)
        mode = os.lstat(full).st_mode
        if stat.S_ISLNK(mode) or stat.S_ISFIFO(mode):
            found.append(os.path.relpath(full, ROOT))
print("M7 links and FIFOs in the working tree (.git pruned):", found)
for rel in ("orchestrator/state/commit_message.txt", "orchestrator/state/handoff.md",
            "orchestrator/state/handoff.json", "orchestrator/state/REQUEST_FINISH",
            "reports/CYCLE_05_STABILIZATION.md"):
    p = ROOT / rel
    if not os.path.lexists(p):
        print("M7", rel, "absent")
        continue
    st = os.lstat(p)
    kind = ("regular" if stat.S_ISREG(st.st_mode) else "link" if stat.S_ISLNK(st.st_mode)
            else "FIFO" if stat.S_ISFIFO(st.st_mode) else "directory" if stat.S_ISDIR(st.st_mode) else "other")
    print("M7", rel, kind, st.st_size, "bytes, links", st.st_nlink)
log = (ROOT / "orchestrator/state/runner/runner.log").read_text().splitlines()
for key in ("passed gates; committed", "(verified)", ") session ", "] session "):
    print("M7 runner.log lines containing", repr(key) + ":", sum(key in line for line in log))
