"""Y3: FX3 and FX4 at the CLI, in-process, on directories under the scratch dir (argv[2])."""
import contextlib, io, json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from research.benchmarks import vnext_harness as H
from tests.test_vnext_harness import CONTEXT, INTENT, example
work = Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
def run(argv):
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = H.main(argv)
    except SystemExit as e:
        code = e.code
    return code, out.getvalue().strip().replace("\n", " ")[:230], err.getvalue().strip()[-120:]
def tree(d, files):
    d.mkdir(parents=True, exist_ok=True)
    for k, v in files.items():
        (d / k).parent.mkdir(parents=True, exist_ok=True); (d / k).write_text(v, encoding="utf-8")
good = work / "good"; tree(good, CONTEXT)
print("manifest make:", run(["manifest", str(good)])[:2])
print("manifest --verify '':", run(["manifest", str(good), "--verify", ""]))
sfs = example(); sf = work / "sfs.json"; sf.write_text(json.dumps(sfs), encoding="utf-8")
task = sfs.get("task_id")
print("arms good:", run(["arms", str(sf), "--task", task, "--intent", INTENT, "--context", str(good)])[0])
bad = work / "badid"; tree(bad, dict(CONTEXT, **{" lead.md": "x\n"}))
print("arms refused id:", run(["arms", str(sf), "--task", task, "--intent", INTENT, "--context", str(bad)]))
ln = work / "link"; tree(ln, CONTEXT)
if not (ln / "l.md").exists(): os.symlink(good / sorted(CONTEXT)[0], ln / "l.md")
print("arms symlink:", run(["arms", str(sf), "--task", task, "--intent", INTENT, "--context", str(ln)]))
nu = work / "notutf8"; tree(nu, CONTEXT); (nu / "z.md").write_bytes(b"\xff\n")
print("arms non-UTF-8:", run(["arms", str(sf), "--task", task, "--intent", INTENT, "--context", str(nu)]))
