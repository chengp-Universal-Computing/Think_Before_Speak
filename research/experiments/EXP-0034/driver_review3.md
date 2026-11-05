# EXP-0034 driver part 2, version 3: third-pass review (session 43)

Brief: `research/experiments/EXP-0034/driver_review3_brief.md`. Fake call/elicitor factories only (`Fakes`,
`raising`, `Kill` from the tests, local fakes). Scripts: `orchestrator/state/s43_dr3_{main,tests,cut}.py`,
outputs in the matching `.txt`. No model call. Nothing under `cross_context_v2/`, `EXP-0034/runs/` or
`orchestrator/state/cc_v2/` was opened. Tasks: `cross_context_v1/dev.json` (D01, D02) and copies renamed.
Every fake call costs USD 0.01 unless stated.

## E1 to E7

- **E1: fixed** (residual race only). Input: `Spend(15, 14.80)`, first 8 haiku jobs, every first reply sonnet
  at USD 0.05 behind an 8-way barrier, reruns haiku; `ModelCheck(make_call, spend).run(jobs)`. Observed: 10
  calls, the 2 reruns started at recorded totals 14.85 and 14.95 (each after its own reply was added; the
  other first replies released by the same barrier were not yet added), final 15.30. No call started with
  the recorded total at or above 15. The regression test `E1RerunsSeeEveryReturnedCall` passes.
- **E2: fixed.** Input: `E2E3RecoverIsIdempotent.test_e2` (dev chunk killed at `D02.1.G0.haiku.r0`, second
  run killed right after `save_spend(..., "dev/haiku:interrupted-<tag>")`, third normal): one filed copy,
  spend.json = 0.01 x calls. Passes.
- **E3: fixed.** Input: same, second run killed just before the `:interrupted-` save: one filed copy, spend
  right. Passes.
- **E4: fixed.** Input: `E4ReplayIsIdempotent` (D02 sender "no list here", then workspace; kill after
  attempt 0; second run killed after the replay entry): 3 calls, spend 0.03, accepted. Passes.
- **E5: fixed** for the record: `asks_made` 12, `input_tokens_all` 60 with asks that error and report
  sonnet (`E5ElicitTotals`).
- **E6: partly.** Input: `E6CutJournalLine` (D02 sender "no list here", "[]", workspace; attempt 1's line
  cut): no new call, rows attempts [0, 1], not accepted: at most two attempts now holds. The cut call's
  dollars are still in no row and no spend entry (`_cut_line_row` sets `cost_usd` 0.0), as E6 reported.
- **E7: the rule matches the code** (the elicit journal is filed by `recover` and `run_elicitors` asks
  every message again), but `recover`'s label test undercounts a second kill of the elicit phase: F2.

## New findings

### F1 (high, bounded by the tasks in flight): `run_material`: an interrupted task's dollars are added only when its own thread reaches it, after other tasks' calls have started

- Where: `run_material.one`, the replay block (`spend.add(usd)` for `unsaved` rows), run per task inside
  the `ThreadPoolExecutor`.
- Input: 9 tasks X00..X08 (copies of D01/D02); `spend = runs.Spend(15, 14.85)`; X08 has a journal left by
  an earlier run: one attempt-0 sender row, text "no list here", `cost_usd` 0.20, not `spend_saved`.
  The fake replies with the author's workspace at USD 0.01.
- Call: `drv.run_material("sender", tasks, out, make_call, spend, meta)`.
- Observed: X00..X07 each made a call, starting at recorded totals 14.85 to 14.92, while the returned
  calls (with the interrupted run's 0.20) already stood at USD 15.05. X08 then added its 0.20 and was
  stopped (`cost_cap`). Final total 15.13. Eight calls started past the cap.
- Required: plan section 6 (no call once the recorded total, every returned call included, reaches
  USD 15); review D2's rule that an interrupted run's dollars are counted before the phase runs again
  (`run_chunk` does this through `recover` before any call). With 8 workers, a task after the eighth
  is replayed only once a worker is free (in the input above, after all eight first calls). Among
  the first eight, the order of the replay's add and the other threads' calls is a race.

### F2 (high when spend is near the cap, otherwise medium): `recover`: after a kill that saved the chunk's own entry, a later kill's journal is never counted

- Where: `recover`, `saved = _spend_saved(out, label)`; the same in the elicit phase.
- Input: D01, D02 with material done. Run A: `run_phase("dev")` with `save_spend` patched to raise `Kill`
  right after saving `dev/haiku` (record not yet written). Run B: `run_phase("dev")` with
  `raising(f, "D02.1.G0.haiku.r0", Kill())`. Run C: normal.
- Observed: 51 calls made (USD 0.51); spend.json total 0.40 (`dev/haiku` 0.12 twice, `dev/sonnet` 0.12,
  material 0.04). Run B's 11 calls are filed as `dev/interrupted/haiku-e86bc7c5927a.json` with
  `spend_already_saved: true`, but no entry holds their USD 0.11. Run B's recovery of run A's journal
  (12 rows, correctly not counted) left `dev/haiku` in spend.json, and run C's recovery reads that same
  entry as covering run B's journal.
- Required: each call's dollars once (Amendment 4; the call-cost audit). The undercount lowers the total
  the cap reads after a resume, so later calls can start once the real total has reached USD 15.
  The elicit phase (`recover(jpath, out, spend, "elicit:<set>")`) and the gold chunks use the same test.

### F3 (low: the window is one truncating write): `run_material`: a kill inside the replay's journal rewrite empties the journal, so the task starts again from attempt 0

- Where: `run_material.one`, `jpath.write_text(...)` (opens with truncation, not an atomic replace),
  after `save_spend(..., "<kind>:<id>:interrupted-<tag>", ...)`.
- Input: D02's sender replies "no list here", "[]", then the author's workspace. Run 1:
  `raising(f, "D02.sender", Kill(), after=1)` (attempt 0 journaled). Run 2: `Path.write_text` patched so
  that for a `.calls.jsonl` path it truncates the file, then raises `Kill` (a kill after the open).
  Run 3: normal. Script `s43_dr3_cut.py`.
- Call: `run_phase("senders", tasks, out, ...)` three times.
- Observed: D02's sender made 3 calls. The record has attempts [0, 1] with "[]" and the workspace,
  `accepted` true, `replayed_calls` 0. An uninterrupted run uses "no list here" and "[]" and has no
  arm-3S material for D02. The first call's USD 0.01 is in spend.json (`sender:D02:interrupted-3931d9eed852`)
  but in no row of any file: spend.json 0.04 against 3 rows (USD 0.03) for the call-cost audit.
- Required: plan section 3 / item 4, at most one retry per task (two attempts); the call-cost audit's
  one row per call. Writing to a temporary file and `os.replace` would close the window.

## Checked, no finding

- The 13 regression tests for D1, D2, E1 to E6 pass (`s43_dr3_tests.txt`).
- `ModelCheck.run` hands `run_jobs` a `_Recorded` spend, and `ModelCheck` is built only in `run_chunk`. In a
  normal run each call's dollars are added once (in `_one`). The row's `cost_usd` sums the first call and
  the rerun. `run_chunk`'s `added` starts after `recover`, so recovered dollars are not counted again.
- A normal run's call order, rerun rule and retry rule are as in version 2. Only the moment each dollar is
  added changes.
- `asks_made` and `calls_made` are not read by any module under `research/experiments/` yet.
