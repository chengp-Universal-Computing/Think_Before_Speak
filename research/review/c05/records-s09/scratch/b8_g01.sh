#!/bin/sh
# Reviewer (records-s09): G01 refs at ba8c39c, read-only git; and the fixes2-state hashes by reverse-applying fixes3.diff on a scratch copy.
R=/Users/user/Think_Before_Speak
S=/tmp/claude-501/s10rev-records/scratch
T=/tmp/claude-501/s10rev-records/tree
echo "== preflight refs (lines naming refs)"
grep -n -E "refs/(tags|heads)/" "$T/research/experiments/C05/preflight_git.txt" | head -20
echo "== current values"
for r in refs/heads/dev/tbs-autonomous-research refs/tags/tbs-cycle-01 refs/tags/tbs-cycle-02 refs/tags/tbs-cycle-03 refs/tags/tbs-cycle-04 'refs/tags/tbs-cycle-01^{}' 'refs/tags/tbs-cycle-02^{}' 'refs/tags/tbs-cycle-03^{}' 'refs/tags/tbs-cycle-04^{}' origin/main; do
  printf '%s %s\n' "$r" "$(git -C "$R" rev-parse "$r" 2>&1 | head -1)"
done
git -C "$R" merge-base --is-ancestor dde1634 ba8c39c; echo "dde1634_ancestor_of_ba8c39c_exit=$?"
git -C "$R" merge-base --is-ancestor ec49e32 ba8c39c; echo "ec49e32_ancestor_of_ba8c39c_exit=$?"
echo "== name-status ec49e32..ba8c39c, non-added"
git -C "$R" diff --name-status ec49e32 ba8c39c | grep -v '^A'
echo "== of those, which existed at dde1634"
git -C "$R" diff --name-status ec49e32 ba8c39c | grep -v '^A' | awk '{print $2}' | while read f; do
  if git -C "$R" cat-file -e "dde1634:$f" 2>/dev/null; then echo "EXISTED_AT_dde1634 $f"; fi
done
echo "== deletions over the whole range dde1634..ba8c39c"
git -C "$R" diff --name-status dde1634 ba8c39c | awk '$1 ~ /^D/' | wc -l
echo "== reverse-apply fixes3.diff on a copy of the 5 files"
rm -rf "$S/fx2state"; mkdir -p "$S/fx2state"
for f in research/benchmarks/selected_fact_set.py research/benchmarks/vnext_harness.py tests/test_selected_fact_set.py tests/test_vnext_harness.py research/experiments/C05/session09/mutate_check.py; do
  mkdir -p "$S/fx2state/$(dirname $f)"; cp "$T/$f" "$S/fx2state/$f"
done
cd "$S/fx2state" && git apply -R --check "$T/research/review/c05/vnext-infra-fixes/fixes3.diff" && git apply -R "$T/research/review/c05/vnext-infra-fixes/fixes3.diff"; echo "reverse_apply_exit=$?"
cd "$S/fx2state" && shasum -a 256 research/benchmarks/selected_fact_set.py research/benchmarks/vnext_harness.py tests/test_selected_fact_set.py tests/test_vnext_harness.py research/experiments/C05/session09/mutate_check.py
echo "== ec49e32 vs 1087174 hashes of the four files"
for f in research/benchmarks/selected_fact_set.py research/benchmarks/vnext_harness.py tests/test_selected_fact_set.py tests/test_vnext_harness.py; do
  a=$(git -C "$R" show "ec49e32:$f" | shasum -a 256 | cut -c1-16); b=$(git -C "$R" show "1087174:$f" | shasum -a 256 | cut -c1-16); echo "$f ec49e32=$a 1087174=$b"
done
