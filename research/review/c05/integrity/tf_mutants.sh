#!/bin/sh
# Reviewer (integrity, session 8): negative controls for token_figures.py (I3).
S=/tmp/claude-501/s08rev-integrity/scratch
T=/tmp/claude-501/s08rev-integrity/tree
mk() {
  D="$S/tf_$1"
  rm -rf "$D"
  mkdir -p "$D/reports" "$D/research/experiments/C05/session04"
  cp "$T/reports/FINAL_RESEARCH_REPORT.md" "$T/reports/TOKEN_LEDGER_AUDIT.md" "$D/reports/"
  cp "$T/research/experiments/C05/session04/token_figures.py" "$D/research/experiments/C05/session04/"
  echo "$D"
}
D=$(mk base)
echo "== base copy"; python3 -I -B "$D/research/experiments/C05/session04/token_figures.py" > "$D.out"; echo "exit=$?"; tail -1 "$D.out"
D=$(mk audit63)
python3 -I -B - "$D/reports/TOKEN_LEDGER_AUDIT.md" <<'EOF'
import sys
p = sys.argv[1]
L = open(p, encoding="utf-8").read().split("\n")
assert "343,337" in L[62]
L[62] = L[62].replace("343,337", "343,338")
open(p, "w", encoding="utf-8").write("\n".join(L))
EOF
echo "== mutant: TOKEN_LEDGER_AUDIT line 63 343,337 -> 343,338"
python3 -I -B "$D/research/experiments/C05/session04/token_figures.py" > "$D.out"; echo "exit=$?"; grep -E "MISS|FIGURES_NOT_FOUND|DONE" "$D.out"
D=$(mk script)
python3 -I -B - "$D/research/experiments/C05/session04/token_figures.py" <<'EOF'
import sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
assert t.count("343337") == 1
open(p, "w", encoding="utf-8").write(t.replace("343337", "343338"))
EOF
echo "== mutant: script constant 343337 -> 343338"
python3 -I -B "$D/research/experiments/C05/session04/token_figures.py" > "$D.out"; echo "exit=$?"; grep -E "MISS|FIGURES_NOT_FOUND|DONE" "$D.out"
D=$(mk swap308)
python3 -I -B - "$D/reports/FINAL_RESEARCH_REPORT.md" <<'EOF'
import sys
p = sys.argv[1]
L = open(p, encoding="utf-8").read().split("\n")
a, b = "2,616,246,740", "1,523,467,310"
assert a in L[307] and b in L[307]
L[307] = L[307].replace(a, "@@").replace(b, a).replace("@@", b)
open(p, "w", encoding="utf-8").write("\n".join(L))
print("swapped line 308:", L[307])
EOF
echo "== mutant: FINAL line 308 complete-count and ledger columns swapped"
python3 -I -B "$D/research/experiments/C05/session04/token_figures.py" > "$D.out"; echo "exit=$?"; grep -E "MISS|FIGURES_NOT_FOUND|DONE|1-64 complete" "$D.out"
