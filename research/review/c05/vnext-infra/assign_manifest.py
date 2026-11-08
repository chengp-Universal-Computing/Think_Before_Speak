"""Reviewer scratch script (vnext-infra): V6 and V7 probes. Run from the clean copy root:
cd TREE && python3 -B SCRATCH/assign_manifest.py
Writes only under SCRATCH/work."""
import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TREE = "/tmp/claude-501/s08rev-vnext-infra/tree"
WORK = Path("/tmp/claude-501/s08rev-vnext-infra/scratch/work")
sys.path.insert(0, TREE)
from research.benchmarks import vnext_harness as H   # noqa: E402

def say(*a):
    print(*a, flush=True)

def cli(*argv):
    p = subprocess.run([sys.executable, "-B", "-m", "research.benchmarks.vnext_harness", *argv],
                       cwd=TREE, capture_output=True, text=True)
    tail = (p.stdout.strip().splitlines() or [""])
    err = (p.stderr.strip().splitlines() or [""])[-1]
    return p.returncode, p.stdout, err

if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)

# ------------------------------------------------------------------ V6 design balance
say("== V6 Williams design")
for k in range(1, 13):
    rows = H.williams_rows(k)
    n = len(rows)
    col_ok = all(sum(1 for r in rows if r[j] == a) == n // k for a in range(k) for j in range(k))
    pairs = {}
    for r in rows:
        for a, b in zip(r, r[1:]):
            pairs[(a, b)] = pairs.get((a, b), 0) + 1
    car_ok = len(pairs) == k * (k - 1) and len(set(pairs.values())) <= 1
    say(f"  k={k}: rows={n} column-balanced={col_ok} carryover-balanced={car_ok} pair-count={sorted(set(pairs.values()))}")
for k, mult in ((2, 3), (3, 2), (4, 3), (5, 1), (5, 2), (6, 2), (7, 1)):
    arms = [chr(65 + i) for i in range(k)]
    rows = len(H.williams_rows(k))
    tasks = [f"t{n:03d}" for n in range(1, rows * mult + 1)]
    for seed in ("s1", "x-9", "c05-vnext-test"):
        rec = H.assignment(tasks, arms, seed)
        bal = {v for b in rec["balance"].values() for v in b}
        car = set(H.carryover(rec["assignment"]).values())
        firsts = [r["order"][0] for r in rec["assignment"]]
        alloc = {a: firsts.count(a) for a in arms}
        ok = len(bal) == 1 and len(car) == 1 and len(set(alloc.values())) == 1
        if not ok:
            say(f"  UNBALANCED k={k} tasks={len(tasks)} seed={seed}: {bal} {car} {alloc}")
    say(f"  k={k} tasks={len(tasks)}: balance, carryover and first-slot allocation equal for 3 seeds")

# cross-process (hash randomisation) determinism
outs = set()
for hs in ("0", "1", "4242", "random"):
    env = dict(os.environ, PYTHONHASHSEED=hs)
    p = subprocess.run([sys.executable, "-B", "-m", "research.benchmarks.vnext_harness", "assign", "--seed",
                        "c05-vnext-test", "--arms", "D", "C", "B", "A", "--tasks",
                        *[f"t{n:02d}" for n in range(12, 0, -1)]], cwd=TREE, capture_output=True, text=True, env=env)
    outs.add(json.loads(p.stdout)["hash"])
say("  hashes under 4 PYTHONHASHSEED values and reversed input order:", outs)

# ------------------------------------------------------------------ V6 verify tampering
say("== V6 assign --verify tampering")
TASKS = [f"t{n:02d}" for n in range(1, 13)]
rec = H.assignment(TASKS, ["A", "B", "C", "D"], "c05-vnext-test")
reg = rec["hash"]
say("  registered hash:", reg)

def t_seed(r): r["seed"] = "c05-vnext-tesu"
def t_other_seed_full(r): r.clear(); r.update(H.assignment(TASKS, ["A", "B", "C", "D"], "c05-vnext-tesu"))
def t_swap_rows(r): r["assignment"][0], r["assignment"][1] = r["assignment"][1], r["assignment"][0]
def t_swap_tasks(r): r["assignment"][0]["task_id"], r["assignment"][1]["task_id"] = r["assignment"][1]["task_id"], r["assignment"][0]["task_id"]
def t_order(r): o = r["assignment"][3]["order"]; o[0], o[1] = o[1], o[0]
def t_balance(r): r["balance"]["A"][0] += 1
def t_balance_float(r): r["balance"]["A"][0] = float(r["balance"]["A"][0])
def t_extra(r): r["registered_by"] = "x"
def t_drop_balance(r): del r["balance"]
def t_drop_seed(r): del r["seed"]
def t_hash(r): r["hash"] = "sha256:" + "1" * 64
def t_arms_unsorted(r): r["arms"] = list(reversed(r["arms"]))
def t_add_task(r): r.clear(); r.update(H.assignment(TASKS + ["t13"], ["A", "B", "C", "D"], "c05-vnext-test"))
def t_drop_arm(r): r.clear(); r.update(H.assignment(TASKS, ["A", "B", "C"], "c05-vnext-test"))
def t_algorithm(r): r["algorithm"] = "random.shuffle"
def t_schema(r): r["schema"] = "tbs.vnext-assignment/0.2"
def t_seed_type(r): r["seed"] = ["c05-vnext-test"]
def t_row_extra(r): r["assignment"][0]["note"] = "x"
cases = [t_seed, t_other_seed_full, t_swap_rows, t_swap_tasks, t_order, t_balance, t_balance_float, t_extra,
         t_drop_balance, t_drop_seed, t_hash, t_arms_unsorted, t_add_task, t_drop_arm, t_algorithm, t_schema,
         t_seed_type, t_row_extra]
missed = []
for fn in cases:
    r = copy.deepcopy(rec)
    fn(r)
    path = WORK / f"rec_{fn.__name__}.json"
    path.write_text(json.dumps(r, indent=2), encoding="utf-8")
    code, out, err = cli("assign", "--verify", str(path), "--expect", reg)
    api = H.verify_assignment(r, reg)
    caught = code == 1 and '"FAIL"' in out and bool(api)
    say(f"  {fn.__name__}: CLI exit {code}, API problems {len(api)} -> {'found' if caught else 'MISSED'}")
    if not caught:
        missed.append(fn.__name__)
# duplicate key in the file
dup = WORK / "rec_dupkey.json"
dup.write_text('{"seed": "zzz", ' + json.dumps(rec)[1:], encoding="utf-8")
code, out, err = cli("assign", "--verify", str(dup), "--expect", reg)
say(f"  duplicate seed key (first value differs): CLI exit {code} {'FAIL' in out}")
good = WORK / "rec_good.json"
good.write_text(json.dumps(rec), encoding="utf-8")
code, out, err = cli("assign", "--verify", str(good), "--expect", reg)
say(f"  untampered record: CLI exit {code}, {json.loads(out)['outcome']}")
code, out, err = cli("assign", "--verify", str(good))
say(f"  --verify without --expect: exit {code} ({err[:80]})")
say("  tampering missed:", missed)

# ------------------------------------------------------------------ V7 manifests
say("== V7 manifests")
root = WORK / "data"
def fresh():
    if root.exists():
        subprocess.run(["chmod", "-R", "u+rwx", str(root)], check=True)
        shutil.rmtree(root)
    (root / "tasks/t01").mkdir(parents=True)
    (root / "tasks/t01/task.json").write_text('{"id": "t01"}\n')
    (root / "tasks/t01/doc.md").write_text("hello\n")
    (root / "gold.jsonl").write_text("{}\n")
fresh()
man = H.dataset_manifest(root)
mpath = WORK / "manifest.json"
mpath.write_text(json.dumps(man), encoding="utf-8")
say("  files:", [f["path"] for f in man["files"]], "hash", man["hash"][:20])
def probe(name, mutate, expect_hash=None):
    fresh()
    mutate()
    try:
        probs = H.verify_manifest(root, man, expect_hash)
        res = probs if probs else "NO DIFFERENCE"
    except (ValueError, OSError) as e:
        res = f"raised {type(e).__name__}: {e}"
    say(f"  {name}: {res}")
probe("unchanged", lambda: None)
probe("added file", lambda: (root / "tasks/t01/extra.txt").write_text("x"))
probe("added hidden file", lambda: (root / ".hidden").write_text("x"))
probe("removed file", lambda: (root / "gold.jsonl").unlink())
probe("same-size edit", lambda: (root / "tasks/t01/doc.md").write_text("hellO\n"))
probe("renamed file", lambda: (root / "gold.jsonl").rename(root / "gold2.jsonl"))
probe("mtime only", lambda: os.utime(root / "gold.jsonl", (1, 1)))
probe("empty directory added (documented: not recorded)", lambda: (root / "emptydir").mkdir())
outside = WORK / "outside.txt"
outside.write_text("secret\n")
probe("symlink to an outside file", lambda: os.symlink(outside, root / "tasks/link.txt"))
probe("dangling symlink", lambda: os.symlink(WORK / "nope", root / "dangling"))
probe("symlink to a directory", lambda: os.symlink(WORK, root / "dirlink"))
probe("FIFO", lambda: os.mkfifo(root / "tasks/fifo"))
probe("unreadable directory", lambda: os.chmod(root / "tasks/t01", 0))
probe("unreadable file", lambda: os.chmod(root / "gold.jsonl", 0))
# root itself a symlink
fresh()
link_root = WORK / "rootlink"
if link_root.exists() or link_root.is_symlink():
    link_root.unlink()
os.symlink(root, link_root)
try:
    H.dataset_manifest(link_root); say("  root is a symlink: ACCEPTED")
except ValueError as e:
    say(f"  root is a symlink: refused ({e})")
# forged but self-consistent manifest: the tree changed and the manifest was remade to match
fresh()
(root / "gold.jsonl").write_text('{"forged": true}\n')
forged = H.dataset_manifest(root)
say("  forged self-consistent, no expect:", H.verify_manifest(root, forged) or "PASS")
say("  forged self-consistent, expect registered:", H.verify_manifest(root, forged, man["hash"]))
fpath = WORK / "forged_manifest.json"
fpath.write_text(json.dumps(forged), encoding="utf-8")
code, out, err = cli("manifest", str(root), "--verify", str(fpath), "--expect", man["hash"])
say(f"  CLI forged with --expect: exit {code} {json.loads(out)['outcome']}")
code, out, err = cli("manifest", str(root), "--verify", str(fpath))
say(f"  CLI forged without --expect: exit {code} {json.loads(out)['outcome']}")
code, out, err = cli("manifest", str(root), "--expect", man["hash"])
say(f"  CLI 'manifest DIR --expect HASH' without --verify (tree differs from registration): exit {code}, "
    f"stdout starts {out.strip()[:30]!r}, stderr {err[:60]!r}")
# CLI on refusals in make mode
fresh()
os.symlink(outside, root / "tasks/link.txt")
code, out, err = cli("manifest", str(root))
say(f"  CLI 'manifest DIR' on a tree with a symlink: exit {code}, stdout {out.strip()[:30]!r}, stderr last line {err[:90]!r}")
fresh()
os.chmod(root / "gold.jsonl", 0)
code, out, err = cli("manifest", str(root))
say(f"  CLI 'manifest DIR' with an unreadable file: exit {code}, stdout {out.strip()[:30]!r}, stderr last line {err[:90]!r}")
os.chmod(root / "gold.jsonl", 0o644)
