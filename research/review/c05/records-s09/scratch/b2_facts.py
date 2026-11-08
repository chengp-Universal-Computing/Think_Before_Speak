import hashlib, os, re
T = "/tmp/claude-501/s10rev-records/tree"
def sha(p):
    return hashlib.sha256(open(os.path.join(T, p), "rb").read()).hexdigest()
def rd(p):
    return open(os.path.join(T, p), encoding="utf-8").read()

print("== evidence lists vs files")
for lst, base in [("research/experiments/C05/session09/evidence_records-s08.txt", "research/review/c05/records-s08"),
                  ("research/experiments/C05/session09/evidence_vnext-infra-fixes.txt", "research/review/c05/vnext-infra-fixes")]:
    bad = 0; n = 0
    for line in open(os.path.join(T, lst), encoding="utf-8"):
        if not line.strip():
            continue
        h, name = line.split(None, 1); name = name.strip()
        n += 1
        p = os.path.join(base, name)
        if not os.path.exists(os.path.join(T, p)):
            print("  MISSING", p); bad += 1; continue
        if sha(p) != h:
            print("  DIFFERENT", p, sha(p)[:12], "vs", h[:12]); bad += 1
    files = []
    for root, ds, fs in os.walk(os.path.join(T, base)):
        for f in fs:
            files.append(os.path.relpath(os.path.join(root, f), os.path.join(T, base)))
    print(f"  {lst}: entries={n} bad={bad} files_in_dir={len(files)}")
    listed = set(l.split(None,1)[1].strip() for l in open(os.path.join(T, lst), encoding='utf-8') if l.strip())
    print("   not listed:", sorted(set(files) - listed))

print("== final code hashes (README 5b, 14:09:56Z) and 5 (13:54:40Z)")
for p in ["research/benchmarks/selected_fact_set.py", "research/benchmarks/vnext_harness.py",
          "tests/test_selected_fact_set.py", "tests/test_vnext_harness.py",
          "research/experiments/C05/session09/mutate_check.py"]:
    print("  ", sha(p), p)

print("== reply lengths and escapes")
for p in ["research/review/c05/records-s08/REVIEW.md", "research/review/c05/vnext-infra-fixes/REVIEW.md",
          "research/review/c05/vnext-infra-fixes/REVIEW_FIXES2.md"]:
    s = rd(p)
    print(f"  {p}: chars={len(s)} chars_no_final_nl={len(s.rstrip(chr(10)))} &lt;={s.count('&lt;')} &gt;={s.count('&gt;')} &amp;={s.count('&amp;')} <br>={s.count('<br>')}")

print("== fixes3.diff lines:", rd("research/review/c05/vnext-infra-fixes/fixes3.diff").count("\n"))

print("== gate and mutation outputs")
D = "research/experiments/C05/session09/"
for f in sorted(os.listdir(os.path.join(T, D))):
    if f.endswith((".txt", ".out")) and f not in ("brief_hashes.txt",):
        s = rd(D + f)
        hits = [l for l in s.splitlines() if re.search(r"Ran \d+ tests|survivors|f1=|GATES_EXIT|EXIT|baseline|restored|SNIPPET|started|finished|date|Z\b|MATCH|DIFFER|SAME|stale|shadow|checked", l)]
        print(" --", f, "lines", s.count("\n"))
        for l in hits[:14]:
            print("     ", l[:200])
