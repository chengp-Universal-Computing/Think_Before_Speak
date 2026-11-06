"""C3: what the arms CLI reports as input_error; C4: skip path and an on-disk mutant in a copy;
C6: in-memory mutants of the FY1 except clause. Writes only under the scratch directory."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCR = Path("/tmp/claude-501/s10rev-code/scratch")
ROOT = SCR / "work"
sys.path.insert(0, str(ROOT))
import research.benchmarks.vnext_harness as H  # noqa: E402
import research.benchmarks.selected_fact_set as S  # noqa: E402
import tests.test_selected_fact_set as T1  # noqa: E402
import tests.test_vnext_harness as T2  # noqa: E402

print("== C3: arms CLI kinds")
INTENT = T1.example()["intent"]


def arms(sfs_path, ctx, summary=None):
    argv = ["arms", str(sfs_path), "--task", "t01", "--intent", INTENT, "--context", str(ctx)]
    if summary:
        argv += ["--summary", str(summary)]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            code = H.main(argv)
        r = json.loads(out.getvalue())
        return code, r.get("kind", r.get("identity", {}).get("outcome")), (r.get("problems") or [""])[0][:70]
    except BaseException as e:  # noqa: BLE001
        return "RAISED", type(e).__name__, str(e)[:70]


with tempfile.TemporaryDirectory(dir=SCR) as tmp:
    tmp = Path(tmp)
    good = tmp / "sfs.json"
    good.write_text(json.dumps(T1.example()), encoding="utf-8")

    def ctx(name, extra=None):
        d = tmp / name
        for k, v in T1.CONTEXT.items():
            (d / k).parent.mkdir(parents=True, exist_ok=True)
            (d / k).write_text(v, encoding="utf-8")
        if extra:
            extra(d)
        return d

    cases = []
    cases.append(("control", good, ctx("c0"), None))
    cases.append(("symlink in context", good, ctx("c1", lambda d: os.symlink(d / "answers.md", d / "l.md")), None))
    cases.append(("FIFO in context", good, ctx("c2", lambda d: os.mkfifo(d / "pipe")), None))
    cases.append(("id with leading space", good, ctx("c3", lambda d: (d / " lead.md").write_text("x")), None))
    cases.append(("non-UTF-8 context file", good, ctx("c4", lambda d: (d / "bin.md").write_bytes(b"\xff\xfe")), None))
    c5 = ctx("c5")
    os.chmod(c5 / "answers.md", 0)
    cases.append(("mode-000 context file", good, c5, None))
    c6 = ctx("c6", lambda d: (d / "sub").mkdir())
    os.chmod(c6 / "sub", 0)
    cases.append(("mode-000 subdirectory", good, c6, None))
    cases.append(("context absent", good, tmp / "absent", None))
    os.symlink(tmp / "c0", tmp / "c7")
    cases.append(("context root a symlink", good, tmp / "c7", None))
    (tmp / "bad.json").write_text("{", encoding="utf-8")
    cases.append(("SFS not JSON", tmp / "bad.json", tmp / "c0", None))
    (tmp / "dup.json").write_text('{"a": 1, "a": 2}', encoding="utf-8")
    cases.append(("SFS repeated key", tmp / "dup.json", tmp / "c0", None))
    (tmp / "deep.json").write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
    cases.append(("SFS nested 100000 deep", tmp / "deep.json", tmp / "c0", None))
    cases.append(("SFS absent", tmp / "nope.json", tmp / "c0", None))
    (tmp / "sum.md").write_bytes(b"\xff")
    cases.append(("summary not UTF-8", good, tmp / "c0", tmp / "sum.md"))
    for label, s, c, m in cases:
        print(f"  {label}: {arms(s, c, m)}")
    os.chmod(c5 / "answers.md", 0o644)
    os.chmod(c6 / "sub", 0o755)

print("== C4: the mode-000 test, normal and with os.access patched to True (file 'readable')")
name = "tests.test_vnext_harness.CliTests.test_manifest_make_mode_reports_an_unreadable_file"


def run_one(label):
    suite = unittest.TestLoader().loadTestsFromName(name)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    print(f"  {label}: ran {res.testsRun}, failures {len(res.failures)}, errors {len(res.errors)}, "
          f"skipped {[(str(t).split(' ')[0], r) for t, r in res.skipped]}")


run_one("as is")
real_access = os.access
os.access = lambda *a, **k: True
try:
    run_one("os.access -> True")
finally:
    os.access = real_access

print("== C4: on-disk mutant in a copy (make mode catches ValueError only)")
mut = SCR / "mutC4"
if mut.exists():
    shutil.rmtree(mut)
shutil.copytree(ROOT, mut, symlinks=True)
f = mut / "research/benchmarks/vnext_harness.py"
src = f.read_text(encoding="utf-8")
old = "        made = dataset_manifest(args.root)\n    except (OSError, ValueError) as e:"
print("  snippet count:", src.count(old))
f.write_text(src.replace(old, "        made = dataset_manifest(args.root)\n    except ValueError as e:"), encoding="utf-8")
for t in (name, "tests.test_vnext_harness.CliTests.test_manifest_expect_needs_verify_and_make_mode_fails_cleanly"):
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", t], cwd=mut, capture_output=True, text=True)
    last = [ln for ln in p.stderr.splitlines() if ln.startswith(("Ran ", "OK", "FAILED", "PermissionError"))]
    print(f"  {t.split('.')[-1]}: exit {p.returncode}, {last}")

print("== C6: in-memory mutants of parse_packet's except clause")
SRC = open(S.__file__, encoding="utf-8").read()
OLD = "    except (ValueError, RecursionError) as e:   # PacketError is a ValueError"
MUTS = {
    "X1 except ValueError only (RecursionError dropped)": "    except ValueError as e:   # PacketError is a ValueError",
    "X2 except (PacketError, RecursionError) (plain ValueError dropped)":
        "    except (packet02.PacketError, RecursionError) as e:   # PacketError is a ValueError",
    "P27 as in mutate_check": "    except packet02.PacketError as e:   # PacketError is a ValueError",
}


def run_all():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.loadTestsFromModule(T1), loader.loadTestsFromModule(T2)])
    with contextlib.redirect_stderr(io.StringIO()):
        res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return res.testsRun, sorted({str(t[0]).split(" ")[0] for t in res.failures + res.errors})


print("  snippet count:", SRC.count(OLD), "| baseline:", run_all())
for label, new in MUTS.items():
    exec(compile(SRC.replace(OLD, new), S.__file__, "exec"), S.__dict__)
    try:
        print(f"  {label}: {run_all()}")
    finally:
        exec(compile(SRC, S.__file__, "exec"), S.__dict__)
print("  restored:", run_all())
print("PROBE_DONE")
