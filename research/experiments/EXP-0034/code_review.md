# EXP-0034 code review (session 42 Reviewer), 08:29Z to 08:37Z

Evidence: `orchestrator/state/s42_cr_a.py`, `s42_cr_b.py` and `s42_cr_c.py`, each with its `.txt`. All
inputs are synthetic.
Row helper: `row(task, arm, passed_list, tok=1000, usd=0.01, error=None, model="claude-haiku-5-5")`, G0,
with each required check `c0..cN` passed as in `passed_list`.

## C1 (high): a task with no counted checks makes Q1/Q5's per-task condition depend on task-id order
- Where: `exp_0034_analysis.compare` and `success_conditions`, via `min(per)` with NaN.
- Input: H12 arms 3 and 2 both pass c0 (tokens 400 and 1000), plus a task whose arms 3 and 2 both pass c0,
  with `keep = {that task: set(), "H12": {"c0"}}` (gold dropped all its checks, or the task is missing from keep).
- Observed: with that task named H11, `per_task_diff = {H11: nan, H12: 0.0}`, `every_task False`, `yes False`.
  Named H13: `{H12: 0.0, H13: nan}`, `every_task True`, `yes True`.
- Required: the same verdict for the same data. A task with no counted check has no difference and cannot
  breach the 0.20 condition (or, at least, it is handled by a stated rule), not by the sort order of NaN.

## C2 (high, margin only): Q6's USD 0.0001 tie is not tested with at_least/EPS
- Where: `exp_0034_analysis.q6.verdict` (`abs(tbs - nl) < NO_COST_DIFF_USD`).
- Input: rows H11 3S `usd 0.0003`, H11 5 `usd 0.0002`, both pass; `sender_usd = writer_usd = 0`.
- Observed: float difference `9.999999999999996e-05`, `cheaper: "no cost difference"`.
- Required: a difference of USD 0.0001 is not "under USD 0.0001" (item 7), and every threshold goes
  through `at_least` with EPS (item 2): `cheaper: "5"`.

## C3 (high): the parser rejects a reply that holds a valid list when other text has brackets
- Where: `exp_0034_sender.parse_sender_reply` (first `[` to last `]`).
- Input (L = `[{"id": "a", "name": "A", "kind": "term", "definition": "x"}]`):
  `"Here are my notes [draft]:\n" + L`; `L + "\nSee the decision log [2]."`; `` "```json\n" + L + "\n```\nNote [1]" ``.
- Observed: each `ok False`, error "the reply's list is not valid JSON", 0 concepts.
- Required: item 15 rejects a reply only if no concept survives, and the record registers "the outermost
  JSON list in the reply, with a code fence allowed". Concept `a` survives, so accepted. Two such replies
  make the task's arm 3S missing, scored all-failed (item 4).

## C4 (medium): Q5 and Q6 raise instead of reporting when an arm has no receiver call
- Where: `exp_0034_analysis.break_even`, called from `q5` and `q6` with a NaN mean.
- Input: `q5([row("H11","3S",[False],error="missing_material"), row("H11","2",[True])], H, 100.0, 0.01)`;
  and `q6` with arm 5 all `missing_material`.
- Observed: `ValueError: cannot convert float NaN to integer` in both.
- Required: a verdict. Q5 fails its success conditions and M* is "none"/not computable; Q6 is unmatched,
  with the higher-success arm reported.

## C5 (medium, margin only): M* applies EPS to the quotient, not to the cost condition
- Where: `exp_0034_analysis.break_even`.
- Input: `break_even(3000.0000003, 1500.0, 500.0)`.
- Observed: 3, but the cost condition at M = 3 is false (`at_least(1500, 500 + s/3)` is False) and holds at 4.
- Required: the smallest M with R3S + S/M <= 0.5*R2, i.e. ceil(S / (0.5*R2 - R3S)) = 4.
- Also: `break_even(1e-12, 1.0 + 5e-10, 1.0)` gives None (room <= EPS). The registration says "none" only
  when the denominator is <= 0.

## C6 (medium; can flip Q6's cost winner): Q6's receiver dollars drop error rows' dollars and average over rows
- Where: `exp_0034_analysis.q6` (`r3s`, `r5` from `called`).
- Input: arm 5 has H11 rep0 $0.01, H11 rep1 `error "timeout"` $0.05, H12 $0.01 x2. Arm 3S has $0.02 x4, all pass.
  `sender_usd 0`.
- Observed: with `writer_usd 0.015`, `usd_5 0.025` (R5$ = 0.01) and cheaper "3S". With `writer_usd 0.005`,
  `usd_3S 0.02`, `usd_5 0.015` and cheaper "5".
- Required (item 7: "Every attempt's dollars count. Costs are means over all 12 held-out tasks"): the
  errored call's $0.05 counts, so R5$ = 0.08/4 = 0.02. With `writer_usd 0.005`, usd_5 = 0.025 > 0.02, so
  cheaper "3S". A missing task's receiver dollars are also dropped from the denominator instead of
  entering the 12-task mean. Reading note: item 7 may mean only sender and writer attempts. The Developer
  should state which reading holds.

## C7 (medium): missing_material rows are not forced to "every required check failed"
- Where: `exp_0034_analysis.scored`/`compare` (the success comes from the row's own `checks`).
- Input A: `q5([row("H11","3S",[],error="missing_material"), row("H11","2",[True,True]),
  row("H12","3S",[True,True]), row("H12","2",[True,True])], H, 0.0, 0.0)`.
- Observed A: `success_a 1.0`, `per_task_diff {H11: nan, H12: 0.0}` (and C1's NaN problem).
- Input B: the same, with the missing row's checks `[True, False]`.
- Observed B: `success_a 0.75`, `per_task_diff {H11: -0.5, H12: 0.0}`.
- Required (item 4): H11's required checks all fail, so success_a = 2/4 = 0.5 and the H11 difference is
  -1.0. The module's docstring claims this, but nothing enforces it. It is left to part 2, which is not
  written yet.

## C8 (medium): arm 5's acceptance has no concept-id rule
- Where: `exp_0034_prompts.writer_issues`.
- Input: `writer_issues("Use `retention-policy` and cap_v2 as set.", 50)`, with those as the task's concept ids.
- Observed: `[]` (accepted). The function takes no concept ids, and it checks only the `sha256:` prefix.
- Required: plan §3 says "has no concept ids or hashes", and Amendment 2 does not change it. EXP-0024's
  `digest_issues` implements the id rule.

## C9 (low): dev rows are pooled and counted as tasks if passed in
- Where: `exp_0034_analysis.scored`/`q1` (no task filter).
- Input: D11 (3 fails, 2 passes) and H11 (both pass).
- Observed: `tasks 2`, `pooled_diff -0.5`. Required: dev is never pooled, so 1 task and 0.0. Only a
  caller-side filter prevents this.

## C10 (low): an unmatched Q6 with no data names arm 5 the higher-success arm
- Where: `exp_0034_analysis.q6`.
- Input: H11 3S and H11 5 with no required checks.
- Observed: `matched False`, `higher_success "5"`, `pooled_diff nan`. Required: no result.

## C11 (low): registered reports not produced
- `q6` does not mark per-task differences against the 0.20 condition (item 8).
- `q5`/`q6` give no analysis restricted to tasks where both arms exist (item 4).
- `q5` has no dollar result at M = 1 (plan §7: "the result at M = 1").
- `q6` cannot set apart tasks whose sender and writer report different models (item 10).

## C12 (low): the parser accepts a JSON object that wraps a list
- Input: `'{"concepts": [{"id": "a", "name": "A", "kind": "term", "definition": "x"}]}'`.
- Observed: `ok True`, 1 concept. Required (plan §3): accepted only if the reply parses as a JSON list.

## Checked, no finding
- `pin_problems()` returns `[]`. All 9 `PINNED` digests appear verbatim in the record.
- The 1.2 x B cap: for no B <= 3000 does the float `1.2*B` fall below the exact integer.
- The prompt slots: `exp_0024.instructions` gives every material arm the same lines, so 3S in 3L's slot
  and 5 in 4's slot change nothing beyond what is registered.
