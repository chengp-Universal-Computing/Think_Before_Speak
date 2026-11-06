#!/bin/bash
S=/tmp/claude-501/s09rev-fixes/scratch; W=$S/cli; rm -rf $W; mkdir -p $W/ctx $W/outside $W/badctx $W/unread
printf 'x\n' > $W/outside/secret.txt; printf 'Q: Who reviews? A: Dana reviews the fix.\n' > $W/ctx/answers.md
printf 'hello\n' > "$W/badctx/ lead.md"; printf 'ok\n' > $W/unread/a.txt; printf 'no\n' > $W/unread/b.txt; chmod 000 $W/unread/b.txt
for T in $S/base /tmp/claude-501/s09rev-fixes/tree; do echo "===== $T"; cd $T
 H() { python3 -B -m research.benchmarks.vnext_harness "$@"; }
 HASH=$(H manifest $W/ctx | python3 -B -c 'import json,sys; print(json.load(sys.stdin)["hash"])')
 echo "--- manifest ctx --expect HASH (no --verify)"; H manifest $W/ctx --expect "$HASH" > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout $(wc -c < $W/o.txt) bytes; stderr last: $(tail -1 $W/e.txt)"
 ln -sf $W/outside/secret.txt $W/ctx/link.txt
 echo "--- manifest ctx with a symlink (make mode)"; H manifest $W/ctx > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout: $(tr -d '\n' < $W/o.txt | cut -c1-150); stderr last: $(tail -1 $W/e.txt | cut -c1-120)"
 rm $W/ctx/link.txt
 echo "--- manifest unread (a mode-000 file, make mode)"; H manifest $W/unread > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout: $(tr -d '\n' < $W/o.txt | cut -c1-150); stderr last: $(tail -1 $W/e.txt | cut -c1-120)"
 echo "--- manifest ctx --verify '' (empty path)"; H manifest $W/ctx --verify '' > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout: $(tr -d '\n' < $W/o.txt | cut -c1-120); stderr last: $(tail -1 $W/e.txt | cut -c1-100)"
 python3 -B -c "import json,sys; sys.path.insert(0,'.'); from tests.test_selected_fact_set import example; json.dump(example(), open('$W/sfs.json','w'))"
 echo "--- check SFS --context badctx (file ' lead.md')"; H check $W/sfs.json --context $W/badctx > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout: $(tr -d '\n' < $W/o.txt | cut -c1-170)"
 echo "--- arms --context badctx"; H arms $W/sfs.json --task t01 --intent 'Ship the fix.' --context $W/badctx > $W/o.txt 2> $W/e.txt; echo "exit $?; stdout: $(tr -d '\n' < $W/o.txt | cut -c1-200)"
done
chmod 600 $W/unread/b.txt
