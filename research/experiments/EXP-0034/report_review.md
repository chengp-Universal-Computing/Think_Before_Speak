# Review of `research/experiments/exp_0034_report.py` (session 44, before any held-out reading)

Reviewer: subagent, 10:00Z to 10:10Z. All inputs are the dev run renamed `H` + id in a
`tempfile.TemporaryDirectory()`, built as `tests/test_exp_0034_report.py` builds it. Scripts and
outputs: `orchestrator/state/s44_rr_probe{1,2,3}.py` / `.txt`. No model call. No held-out file opened.

Checked and found consistent with the registration (no finding): the receiver, arm, `keep`, S, S$,
W$ and `apart` passed to `q1`, `q5` and `q6`; Q1s on all required checks (`keep=None`) and on
opus-confirmed checks; item 4 for a missing arm-3S row (HD11 counted as 7 of 7 kept checks failed in
`by_arm`, `by_task` and the carried split; sizes give `None`/NaN; Q6 `paired_only` leaves HD11 out);
`net_ratio`; `seconds` (rows carry it); arm 5's word count (same `split()` as `writer_issues`);
the output is valid JSON (`allow_nan=False`) and holds no `cost_usd`/`total_cost_usd`, so the
call-cost audit's `EXP-*/*.json` rule finds no costed dict.

## R1 (high): an incomplete held-out chunk counts as complete

- **Where:** `report` / `chunks_missing` (only tests that each chunk file exists).
- **Input:** all verdicts given; in `heldout/haiku_arm3.json`, HD11's job moved from `rows` to
  `skipped` without `cost_usd` (what `run_chunk` writes for a job the cost cap stopped). The
  report never reads `skipped`, so a row simply absent behaves the same.
- **Observed:** `final: True`, verdicts printed, `q1_haiku` on 1 task. With every arm-3 haiku job
  in `skipped`: `final: True`, `q1_haiku.success_a` NaN and `yes: False`, printed as Q1's verdict.
- **Required:** Amendment 2 item 13, "Each question is decided when all its rows exist"; EXP-0024's
  assembly reading 3, which item 2 applies by name: `final` only when no job the cost cap stopped,
  in any phase (`exp_0024_report.py` lines 372 to 376 count `skipped` and gold skipped as pending).
- **Why:** with jobs absent, Q1/Q5/Q6 verdicts (and `decides` once 10 tasks remain) are printed
  as final; the verdict could change when the rows exist.

## R2 (high): the gold gate accepts a partial gold check

- **Where:** `report`, `if info["pending"] or missing or not info["gold_rows"]`.
- **Input A:** `gold/opus.json` absent (only sonnet's gold run), verdicts on the suspects that the
  sonnet rows alone give. **Input B:** both gold files hold HD11's row only; verdicts keep every
  HD12 check (all suspect).
- **Observed:** A: `final: True`, `gold_rows` 2, `q1_sonnet_opus_confirmed.success_a` NaN on 0
  tasks. B: `final: True`, suspect `HD12:k1` to `HD12:k6`.
- **Required:** plan §6 and Amendment 2 item 12: the gold check (arm 2, once per task, opus and
  sonnet) comes before the analysis; `keep` is the checks either run confirms plus the kept ones;
  EXP-0024 counts gold jobs stopped by the cap as pending.
- **Why:** checks the missing run would confirm become verdict calls (a drop changes `keep`, so Q1,
  Q5 or Q6 could change), and Q1s on opus-confirmed checks is wrong. The printed account omits
  `gold_rows_by_label`, which would show the gap.

## R3 (medium): referent outcome shares ignore dropped checks

- **Where:** `by_arm`, `"defined"` (`an24.outcome_shares` on the stored rows; `"gaps"` did not
  differ in this input).
- **Input:** verdict drops `HD11:k1`, the only required check of defined referent `r1`.
- **Observed:** e.g. `haiku 3S` defined `{n: 10, correct: 0.3, flagged: 0.1, omitted: 0.2, wrong: 0.4}`;
  rows rescored without the dropped check (`exp_0024_report.rescore`, `lost_referents` = {r1}) give
  `{n: 9, correct: 0.222, flagged: 0.111, omitted: 0.222, wrong: 0.444}`. All 12 receiver-arm cells differ.
- **Required:** EXP-0024 assembly reading 2 (applied by name, Amendment 2 item 2): "Dropped checks
  leave every score… a defined referent whose every required check was dropped leaves the referent
  outcomes"; plan §7 reports these shares by arm.
- **Why:** a reported number is wrong whenever a check is dropped.

## R4 (low): stored rows are not checked against a fresh scoring

- **Where:** `report` (no `rescore_mismatches`).
- **Input:** one haiku arm-3 row's required checks set to `passed: false`, its `text` unchanged.
- **Observed:** `final: True`; `q1_haiku.success_a` 0.714 → 0.143, `pooled_diff` −0.286 → −0.857.
- **Required:** EXP-0024 assembly readings 2 and 3 (applied by name): a stored row that differs
  from its fresh scoring keeps the result open.
- **Why:** low: the driver scores rows with the same `runs.score`, so this only guards corruption.

## R5 (low): rows of a task not in the task list are pooled

- **Where:** `report` / `an.rows_for` (filters only on the `H` prefix).
- **Input:** one extra row with `task: "H99"` in `heldout/haiku_arm3.json`.
- **Observed:** `final: True`; `by_task` lists `H99`; the row is in `called(...)`, so in token means.
- **Required:** EXP-0024's assembly raises `rows for tasks not in the task file`.
- **Why:** low: needs a malformed chunk.

## R6 (low): reported parts that plan §7 lists are absent and not listed as deferred

- **Where:** `by_task`; `report`'s output keys; the module docstring's "Not in this module".
- **Input:** the dev run as in the tests (any final output).
- **Observed:** a `by_task` cell is only `[passed, counted]` (e.g. `HD11` / `haiku 2`), although the
  docstring promises "every rate by receiver, arm and task with the defined and gap outcome shares,
  tokens, dollars and seconds". No key gives pass rates by artifact format. The docstring defers
  only Q4, item 16 and Amendment 3. (Dev results and arm 3S's concept counts may be covered by
  `dev_summary.json` and `drv.material_report`; not claimed here.)
- **Required:** plan §7 "Reported, not decisive" (every rate by arm, receiver and task; pass rates
  by artifact format); EXP-0024 reading 5 ("again per task").
- **Why:** low: nothing decides on these, but they are neither computed nor named as later work.
