# EXP-0034 driver part 2, version 2: second-pass review (session 43)

Brief: `research/experiments/EXP-0034/driver_review2_brief.md`. Code: `research/experiments/exp_0034.py`
below `# ==== part 2` (version 2). Every input was run with fake call or elicitor factories only
(`Fakes`, `raising`, `Kill`, `elicitor_class` from the tests, or local fakes). Scripts:
`orchestrator/state/s43_dr2_{main,new,cut,more}.py`; outputs in the matching `.txt`. No model call was
made. No file under `cross_context_v2/`, `EXP-0034/runs/` or `orchestrator/state/cc_v2/` was opened;
for the `set_name` check, `drv.TASKS["heldout"]` was pointed at a temporary copy of
`cross_context_v1/dev.json` with H ids. Tasks: `cross_context_v1/dev.json` (D01, D02) and copies
renamed H80, H81. Every fake call costs USD 0.01 unless stated. "Kill" is the tests' `Kill`
(a `BaseException`); a kill between two statements is simulated by a patched `drv.save_spend`.

## D1 to D8

- **D1: partly.** Single job, `Spend(15, 14.99)`, first reply reports sonnet at USD 0.05: 1 call, total
  15.04 (fixed). With 8 jobs in flight it is not: `Spend(15, 14.80)`, every first reply sonnet at
  USD 0.05: 8 reruns start while `spend.total` reads 14.80 and the returned calls hold USD 15.20; final
  total 15.60. See E1.
- **D2: fixed** for dollars and rows. OSError on `D02.1.G0.haiku.r0`: an error row retried once,
  27 calls, spend.json 0.27. Kill in that job, then resume: 39 calls, spend.json 0.39, audit clean, the
  11 killed calls in `dev/interrupted/haiku-1.json`. Material: D02's sender rejected, its retry raises
  OSError: record with 2 rows, spend 0.02. (A killed chunk still draws its completed calls again, as
  Amendment 2's D2 text registers.) New defects in the recovery paths: E2, E3, E4, E6, E7.
- **D3: fixed.** Empty `out`, H80/H81: `elicit`, `senders`, `writers`, `gold` and `heldout` are each
  refused before any call (0 calls, 0 asks). No refusal was found that blocks a step the registered
  order (item 13) allows.
- **D4: partly** (as Amendment 2's D4 note says). Reviewer's input (D01.2.G0.haiku.r0 reports sonnet,
  then haiku): 29 calls and 2,900 input tokens made; `call_costs.tally` gives 28 calls and 2,800 input
  tokens (USD 0.29, correct). The chunk's `calls_made` 13 and `input_tokens_all` 1,300 are right. The
  elicitor file has no such totals: E5.
- **D5: partly.** `run_phase("senders", changed, out, make_call=fake)` with H80's message changed and dev
  chunk placeholders, `set_name` left at its default "": ran, 2 calls. With `set_name="heldout"`
  (stand-in frozen file): refused, 0 calls. `main` always passes `set_name`; direct calls are unchecked.
- **D6: fixed.** `Spend(15, 14.99)`, acceptable sender reply reporting sonnet at USD 0.05:
  1 row, `chosen` 0, `stopped` "cost_cap", the row has `parse`.
- **D7: fixed.** Haiku asks erroring and reporting sonnet: 3 asks (retry, then item 10's rerun).
- **D8: fixed.** `make_model_elicitor(...).attempts` is 1; failing asks at USD 0.05 from
  `Spend(15, 14.99)`: 1 ask, total 15.04, the opus ask skipped (cost_cap).

## New findings

### E1 (high, bounded by the jobs in flight): `ModelCheck.__call__`: reruns start after the returned calls' dollars pass the cap

- Input: `spend = runs.Spend(15.0, 14.80)`; the first 8 jobs of
  `receiver_jobs(D01..D02, ("claude-haiku-5-5",), ORDER, 2)`; a fake whose first call per job reports
  `claude-sonnet-5-5` at USD 0.05 and whose second reports haiku; barriers make every first call return
  before any rerun, and every rerun start before any rerun returns (as with real call durations).
- Call: `runs.run_jobs(jobs, drv.ModelCheck(make_call, spend), spend)` (what `run_chunk` does).
- Observed: 16 calls. All 8 reruns started with `spend.total` 14.80, when the 8 returned first calls
  had brought spend to USD 15.20. Final total 15.60. (Without the second barrier, 2 reruns started at
  14.80 and 14.90 with USD 15.20 returned; final 15.30.)
- Required: plan section 6, the driver stops starting calls when the recorded total reaches USD 15.
  D1's fix counts a job's own returned reply but not the other jobs' returned first replies, which
  `run_jobs` adds only after each job's rerun returns. `attempts()` and plain `run_jobs` add every
  returned call before the next check; `ModelCheck` is the one place where returned dollars stay
  unrecorded while new calls start. Up to one rerun per job in flight (8).

### E2 (medium): `recover`: a kill after its `save_spend` and before `journal.unlink()` counts the journal twice

- Input: D01, D02 with material done; `run_phase("dev")` killed at `D02.1.G0.haiku.r0` (11 calls
  journaled). Second run killed right after `save_spend(..., "dev/haiku:interrupted-1", 0.11)`. Third
  run normal.
- Call: `run_phase("dev", ...)` three times.
- Observed: 39 calls made (USD 0.39). spend.json total 0.50: `dev/haiku:interrupted-1` and
  `dev/haiku:interrupted-2` each hold 0.11. `dev/interrupted/haiku-1.json` and `haiku-2.json` hold the
  same 11 rows: `call_costs.tally` gives 50 calls and USD 0.50; the audit is clean. `recover` tests
  `_spend_saved(out, label)` for the chunk's own label only, not its `:interrupted-n` entries.
- Required: each call's dollars once (Amendment 4; the call-cost audit). Over-counting does not let
  spend pass the cap; it makes the recorded total and the audit wrong and shrinks the room left.

### E3 (medium): `recover`: a kill after the filed copy and before its `save_spend` files the rows twice

- Input: as E2, but the second run is killed just before `save_spend(..., "dev/haiku:interrupted-1", ...)`.
- Observed: spend.json total 0.39 (right), but `haiku-1.json` and `haiku-2.json` both hold the 11 rows:
  the tally gives 50 calls and USD 0.50 against 39 calls and USD 0.39 made; the audit is clean.
- Required: the call-cost audit's one row per model call.

### E4 (medium): `run_material`: a kill after the replay's `save_spend` and before the journal rewrite counts the replayed calls twice

- Input: D02's sender replies "no list here", then the author's workspace. Run 1 killed after D02's
  attempt 0. Run 2 killed right after `save_spend(..., "sender:D02:interrupted", 0.01)`, before
  `jpath.write_text` marks the entries `spend_saved`. Run 3 normal.
- Call: `run_phase("senders", ...)` three times.
- Observed: 3 calls made (USD 0.03); the record is right (attempt 0 replayed, attempt 1 accepted) and
  the tally gives 3 calls, USD 0.03; spend.json total 0.04, with `sender:D02:interrupted` twice at 0.01.
  `_spend_saved(out, "sender:D02")` does not see the `:interrupted` entry.
- Required: each call's dollars once (Amendment 4; Amendment 2: "Replayed journal entries are now
  marked as saved").

### E5 (medium): `run_phase("elicit")` / `run_elicitors`: the elicitor file undercounts calls and tokens and states no totals

- Input: an elicitor fake whose asks error and report sonnet (3 asks per message and model, 5 input
  tokens each); D01, D02; held-out chunk placeholders.
- Call: `run_phase("elicit", tasks, out, make_elicitor=E)`, then `call_costs.tally`.
- Observed: 12 asks made (60 input tokens); the tally adds 4 calls and 20 input tokens. Unlike the
  chunks (`calls_made`, `input_tokens_all`), `elicit_<set>.json` states no total of calls or tokens;
  only each row's `asks` list holds them.
- Required: Amendment 2's D4 note: the audit's form stays one row per job, so a rerun's extra calls
  are reported from the record's call totals; the elicitor record has none (plan section 6 counts 28
  elicitor calls).

### E6 (low): `attempts` / `run_material`: a journal line cut by a kill gives the task a third call and can change its outcome

- Input: D02's sender replies "no list here", "[]", workspace. Run 1 killed after attempt 0; the journal
  then gets attempt 1's line cut at 50 characters (the "[]" call was made and cost USD 0.01; a kill
  inside `Journal.write`). Run 2 with a fake that replies with the workspace.
- Call: `run_phase("senders", ...)` twice.
- Observed: 1 new call; the record has attempt 0 (replayed) and a new attempt 1, accepted,
  `unreadable_journal_lines` 1. An uninterrupted run would have used "[]" and had no arm-3S material.
  spend.json 0.03 against USD 0.04 made: the cut call's dollars are in no row and no entry.
- Required: plan section 3 / item 4, at most one retry per task; Amendment 4, every attempt's dollars
  count. An unreadable line is a call that was made; it could count toward its attempt.

### E7 (low): `run_phase("elicit")`: a kill re-asks every message, and the completed asks' replies are discarded

- Input: D01, D02; held-out chunk placeholders; an elicitor fake that raises `Kill` on opus's first ask.
- Call: `run_phase("elicit", tasks, out, make_elicitor=E)`, then again without the kill.
- Observed: 7 asks in all (an uninterrupted run makes 4). Haiku's two completed asks were filed under
  `interrupted/elicit_tasks-1.json` and asked again; the haiku rows use the second draws (asks 4 and 5).
  Dollars are right (spend 0.06).
- Required: Amendment 2 registers "runs again in full" for a killed receiver chunk and replay for a
  killed sender or writer; it says nothing for the elicitors, whose Q4 rows then come from a second
  draw. A message can be asked again after every kill.

## Checked, no finding

- Replay in `attempts` (prior ending in attempt 0 error, wrong model, two calls, or attempt 1) follows
  the uninterrupted path; the twice-killed task (review test) gets two attempts, each call once.
- `run_chunk`: a kill after `save_spend("dev/haiku")` and before the record write: 40 calls, spend.json
  0.40, tally 40 calls USD 0.40 (counted once).
- `save_spend`'s total is the sum of its entries.
- Order refusals: none blocks a step the registered order allows (held-out material needs both dev
  chunks; gold the held-out material; held-out receivers the verdicts; elicitors, both sets, all 12
  held-out chunks, which are written even when the cap skips their jobs).
