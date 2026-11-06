#!/bin/bash
# Reviewer scratch script (vnext-infra), V9: each docstring command line, placeholders filled,
# run as a real process from the clean copy root with -B. Writes only under SCRATCH/cli.
set -u
S=/tmp/claude-501/s08rev-vnext-infra/scratch/cli
rm -rf "$S"; mkdir -p "$S/context"
cd /tmp/claude-501/s08rev-vnext-infra/tree || exit 9
python3 -B -c "
import json,sys; sys.path.insert(0,'.')
from tests.test_selected_fact_set import example, CONTEXT
open('$S/SFS.json','w').write(json.dumps(example(), indent=2))
for k,v in CONTEXT.items(): open('$S/context/'+k,'w').write(v)
open('$S/summary.txt','w').write('Ship on 2026-11-10; do not change the public API.\n')
"
run() {
  echo "\$ $*"
  "$@" > "$S/last.out" 2> "$S/last.err"; c=$?
  echo "  exit $c; stdout $(wc -c < "$S/last.out" | tr -d ' ') bytes; $(grep -m1 -o '"outcome": "[A-Z]*"' "$S/last.out"); stderr: $(tail -1 "$S/last.err" | cut -c1-110)"
}
run python3 -B -m research.benchmarks.vnext_harness check "$S/SFS.json"
run python3 -B -m research.benchmarks.vnext_harness check "$S/SFS.json" --context "$S/context"
run python3 -B -m research.benchmarks.vnext_harness arms "$S/SFS.json" --task t01 --intent "Ship the fix." --context "$S/context"
cp "$S/last.out" "$S/arms_no_summary.json"
run python3 -B -m research.benchmarks.vnext_harness arms "$S/SFS.json" --task t01 --intent "Ship the fix." --context "$S/context" --summary "$S/summary.txt"
cp "$S/last.out" "$S/arms_with_summary.json"
run python3 -B -m research.benchmarks.vnext_harness assign --seed c05-vnext-test --arms A B C D --tasks t01 t02
cp "$S/last.out" "$S/RECORD.json"
H=$(python3 -c "import json;print(json.load(open('$S/RECORD.json'))['hash'])"); echo "  record hash $H"
run python3 -B -m research.benchmarks.vnext_harness assign --verify "$S/RECORD.json" --expect "$H"
run python3 -B -m research.benchmarks.vnext_harness manifest "$S/context"
cp "$S/last.out" "$S/MANIFEST.json"
MH=$(python3 -c "import json;print(json.load(open('$S/MANIFEST.json'))['hash'])"); echo "  manifest hash $MH"
run python3 -B -m research.benchmarks.vnext_harness manifest "$S/context" --verify "$S/MANIFEST.json"
run python3 -B -m research.benchmarks.vnext_harness manifest "$S/context" --verify "$S/MANIFEST.json" --expect "$MH"
echo "-- the assign example with its literal ellipsis left in (a placeholder, so expected to be refused):"
run python3 -B -m research.benchmarks.vnext_harness assign --seed c05-vnext-test --arms A B C D --tasks t01 t02 ...
python3 -c "
import json; a=json.load(open('$S/arms_no_summary.json')); print('arms record keys', sorted(a)); print('identity', a['identity']['outcome'], 'facts', a['identity']['facts'])
print({k:(v['produced'], v.get('chars'), v.get('words'), v.get('model_tokens')) for k,v in a['arms'].items()})
b=json.load(open('$S/arms_with_summary.json')); print('B with summary:', b['arms']['B']['produced'], b['arms']['B']['chars'])"
echo "-- __pycache__ in the clean copy after these runs: $(find /tmp/claude-501/s08rev-vnext-infra/tree -name __pycache__ | wc -l | tr -d ' ')"
