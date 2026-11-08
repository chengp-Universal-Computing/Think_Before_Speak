"""Reviewer scratch script (vnext-infra): V8 negative controls. Copies the clean tree to
SCRATCH/mut_tree, applies one mutant at a time there, runs the tests, restores the file.
python3 -B SCRATCH/mutants.py  (never touches the clean copy)"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

TREE = Path("/tmp/claude-501/s08rev-vnext-infra/tree")
MUT = Path("/tmp/claude-501/s08rev-vnext-infra/scratch/mut_tree")
SFS = "research/benchmarks/selected_fact_set.py"
HAR = "research/benchmarks/vnext_harness.py"
PKT = "tbs/packet02.py"
MODULES = ["tests.test_selected_fact_set", "tests.test_vnext_harness"]
PRODUCT = ["tests.test_packet02", "tests.test_packet_conformance"]

MUTANTS = [
    ("M1 text_problem accepts Cf format characters", SFS,
     'if unicodedata.category(ch) == "Cf":', "if False:"),
    ("M2 LINE_BREAKS lacks U+2028", SFS, "0x2028, 0x2029))", "0x2029))"),
    ("M3 [[ ]] not reserved", SFS, 'if "[[" in value or "]]" in value:', "if False:"),
    ("M4 key may contain , or :", SFS, 'if key and ("," in key or ":" in key):', "if False:"),
    ("M5 key may be 'fact N'", SFS, "if key and _KEYLESS_NAME.fullmatch(key):", "if False:"),
    ("M6 occurs ignores token boundaries", SFS, "if before_ok and after_ok:", "if True:"),
    ("M7 current-key rule on raw keys", SFS, 'current.setdefault(key_form(f["key"]), []).append(f["id"])',
     'current.setdefault(f["key"], []).append(f["id"])'),
    ("M8 a missing fact counts as grounded", SFS, 'memo[n] = f["role"] != "missing" and bool(', "memo[n] = bool("),
    ("M9 identity skips D's JSON byte check", SFS, '"D": ([] if packet_json == packet02.to_json(doc) else',
     '"D": ([] if True else'),
    ("M10 identity skips C's byte check", SFS, '"C": [] if prose == render_prose(sfs) else', '"C": [] if True else'),
    ("M11 identity skips the intent comparison", SFS, 'if intent != sfs["intent"]:', "if False:"),
    ("M12 parse_packet ignores kind", SFS, 'or c["kind"] != ("constraint" if role == "constraint" else "term")):',
     "or False):"),
    ("M13 parse_prose accepts roles out of order", SFS,
     "if role in seen or (seen and ROLE_ORDER.index(role) < ROLE_ORDER.index(seen[-1])):", "if role in seen:"),
    ("M14 intent compared after NFC", HAR, 'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):',
     'if __import__("unicodedata").normalize("NFC", written) != __import__("unicodedata").normalize("NFC", intent):'),
    ("M15 task id not compared", HAR, 'if sfs.get("task_id") != task_id:', "if False:"),
    ("M16 verify ignores the registered hash", HAR,
     'if expected_hash is not None and record.get("hash") != expected_hash:', "if False:"),
    ("M17 verify compares with == (not type-strict)", HAR, "if not _same(record.get(k), again[k]):",
     "if record.get(k) != again[k]:"),
    ("M18 special files accepted", HAR, "if not p.is_file():", "if False:"),
    ("M19 unreadable directories skipped", HAR, "for here, dirs, files in os.walk(root, onerror=fail):",
     "for here, dirs, files in os.walk(root):"),
    ("M20 changed files not reported", HAR,
     'probs += [f"changed: {p}" for p in sorted(set(now) & set(then)) if now[p] != then[p]]', "probs += []"),
    ("M21 duplicate JSON keys accepted", HAR, "return json.loads(text, object_pairs_hook=_no_duplicate_keys)",
     "return json.loads(text)"),
    ("M22 odd k without the reversed rows", HAR, "return rows + [row[::-1] for row in rows] if k % 2 else rows",
     "return rows"),
    ("M23 assemble returns arms when identity fails", HAR, 'if check["outcome"] != "PASS":', "if False:"),
    ("M24 spans matched case-insensitively", SFS, 'elif s["span"] not in doc:',
     'elif s["span"].lower() not in doc.lower():'),
    ("M25 manifest hash not compared with the registered one", HAR,
     'if expected_hash is not None and manifest.get("hash") != expected_hash:', "if False:"),
    ("M26 manifest entries' sort order not checked", HAR, "if paths != sorted(paths):", "if False:"),
    # renderer mutants in the product's packet02 (arm D's markdown, which identity does not read back)
    ("R1 markdown omits the role attribute", PKT, 'for k, v in c["attributes"].items():',
     'for k, v in [(k, v) for k, v in c["attributes"].items() if k != "role"]:'),
    ("R2 markdown omits the certainty attribute", PKT, 'for k, v in c["attributes"].items():',
     'for k, v in [(k, v) for k, v in c["attributes"].items() if k != "certainty"]:'),
    ("R3 markdown omits open questions", PKT, "lines.append(f\"- [{q['concept']}] {q['question']}\")", "pass"),
    ("R4 markdown drops a definition's last character", PKT, 'lines.append(text(c["definition"]))',
     'lines.append(text(c["definition"])[:-1])'),
]


def run(mods, timeout=240):
    t = time.time()
    try:
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", *mods], cwd=MUT, capture_output=True,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", time.time() - t
    last = [l for l in p.stderr.strip().splitlines() if l.startswith(("OK", "FAILED", "Ran "))]
    return ("OK" if p.returncode == 0 else "FAILED"), " ".join(last[-2:]), time.time() - t


def main():
    if MUT.exists():
        shutil.rmtree(MUT)
    shutil.copytree(TREE, MUT, symlinks=True)
    status, line, secs = run(MODULES)
    print(f"baseline modules: {status} ({line}) {secs:.1f}s", flush=True)
    status, line, secs = run(PRODUCT)
    print(f"baseline product packet tests: {status} ({line}) {secs:.1f}s", flush=True)
    for name, rel, old, new in MUTANTS:
        path = MUT / rel
        pristine = (TREE / rel).read_text(encoding="utf-8")
        n = pristine.count(old)
        if n != 1:
            print(f"{name}: SKIPPED, pattern occurs {n} times", flush=True)
            continue
        path.write_text(pristine.replace(old, new), encoding="utf-8")
        try:
            status, line, secs = run(MODULES)
            verdict = "caught" if status != "OK" else "NOT CAUGHT"
            msg = f"{name}: modules {status} ({line}) -> {verdict}"
            if rel == PKT:
                pst, pline, _ = run(PRODUCT)
                msg += f"; product packet tests {pst} ({pline})"
            print(msg, flush=True)
        finally:
            path.write_text(pristine, encoding="utf-8")
    same = all((MUT / r).read_text() == (TREE / r).read_text() for r in (SFS, HAR, PKT))
    print("mutant tree restored to the clean files:", same, flush=True)


main()
