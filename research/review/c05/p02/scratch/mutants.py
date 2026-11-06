"""Negative controls for P02: copy the patched tree, remove one protection, run the proposed test.
Usage: python3 -B mutants.py NAME   (run from anywhere; writes only under the scratch directory)"""
import shutil
import subprocess
import sys
from pathlib import Path

S = Path("/tmp/claude-501/s10rev-p02/scratch")
SRC = S / "patched"

MUTANTS = {
    # the link walk, only where _agent_text uses it (the folder check keeps its own call)
    "M1_linkwalk_read": [(
        "        why = self._agent_path_problem(path)\n        if why is None:\n            try:\n",
        "        why = None\n        if why is None:\n            try:\n")],
    # the link walk everywhere (reads and the folder check)
    "M1b_linkwalk_all": [("            if cur.is_symlink():\n", "            if False:\n")],
    "M2_nofollow": [("os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NONBLOCK")],
    # the read-side link walk and O_NOFOLLOW together
    "M2b_linkwalk_read_and_nofollow": [
        ("        why = self._agent_path_problem(path)\n        if why is None:\n            try:\n",
         "        why = None\n        if why is None:\n            try:\n"),
        ("os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NONBLOCK")],
    "M3_nonblock": [("os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDONLY | os.O_NOFOLLOW")],
    "M4_s_isreg": [("                    if stat.S_ISREG(os.fstat(fh.fileno()).st_mode):\n",
                    "                    if True:\n")],
    "M5_atomic_replace": [(
        '        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-report-")\n'
        '        with os.fdopen(fd, "w", encoding="utf-8") as fh:\n'
        '            fh.write(text)\n'
        '        os.chmod(tmp, 0o644)\n'
        '        os.replace(tmp, path)  # P02: replaces a link at ``path`` itself; never writes through it\n',
        '        path.write_text(text, encoding="utf-8")\n')],
    "M6_folder_check": [("        why = self._agent_path_problem(path.parent)\n        if why is not None:",
                         "        why = None\n        if why is not None:")],
    # the read bound (not one of the six named protections; shows whether any test covers it)
    "M7_read_bound": [("data = fh.read() if limit is None else fh.read(limit)", "data = fh.read()")],
}


def main():
    name = sys.argv[1]
    dst = S / f"mut_{name}"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(SRC, dst, symlinks=True)
    p = dst / "orchestrator/runner.py"
    src = p.read_text(encoding="utf-8")
    for old, new in MUTANTS[name]:
        assert src.count(old) == 1, (name, old[:60])
        src = src.replace(old, new)
    p.write_text(src, encoding="utf-8")
    r = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_runner_agent_files"],
                       cwd=dst, capture_output=True, text=True, timeout=900)
    tail = [ln for ln in r.stderr.splitlines() if ln.startswith(("FAIL:", "ERROR:", "Ran ", "OK", "FAILED"))]
    print(f"{name}: exit={r.returncode}")
    for ln in tail:
        print("   ", ln)
    (S / f"mut_{name}.out").write_text(r.stdout + r.stderr)
    shutil.rmtree(dst)


if __name__ == "__main__":
    main()
