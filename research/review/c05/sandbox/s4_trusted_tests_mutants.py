"""S4: run the trusted-gate and permission-profile tests on the clean copy and on two runner mutants.

All copies are under $TMPDIR/c05rev-sandbox (argv[1]); nothing in the real repository is touched.
M1: the gate snippet puts the working tree (repo) first on sys.path instead of the snapshot, and the
    "loaded from the snapshot" check is disabled -> the re-pin test must fail.
M2: _check_trust keeps the state's hash instead of the one derived from git -> the tampered-hash
    test must fail.
"""
import shutil
import subprocess
import sys
from pathlib import Path

base = Path(sys.argv[1])
tree = base / "tree"
TESTS = ["tests.test_runner_v2.TrustedGates", "tests.test_runner_v2.PermissionProfile",
         "tests.test_gates"]


def run(where: Path, label: str) -> None:
    cp = subprocess.run([sys.executable, "-m", "unittest", "-v", *TESTS], cwd=where, capture_output=True, text=True,
                        timeout=600)
    lines = [l for l in cp.stderr.splitlines() if l.endswith((" ok", " FAIL", " ERROR")) or l.startswith(("Ran ", "OK", "FAILED"))]
    print(f"=== {label}: exit {cp.returncode}")
    for l in lines:
        print("   ", l)


def mutant(name: str, old: str, new: str) -> Path:
    m = base / name
    if m.exists():
        shutil.rmtree(m)
    shutil.copytree(tree, m)
    p = m / "orchestrator/runner.py"
    text = p.read_text()
    assert text.count(old) == 1, (name, text.count(old))
    p.write_text(text.replace(old, new))
    return m


run(tree, "clean bf3ad7f")
m1 = mutant("mut_runner_m1",
            "sys.path.insert(0, snap)\nimport gates.gates as g\nif not g.__file__.startswith(snap):",
            "sys.path.insert(0, repo)\nimport gates.gates as g\nif False:")
run(m1, "M1 gates loaded from the working tree")
m2 = mutant("mut_runner_m2",
            "            self.state[\"trusted_manifest_hash\"] = derived\n",
            "            pass\n")
run(m2, "M2 tampered hash kept")
for m in (m1, m2):
    shutil.rmtree(m)
