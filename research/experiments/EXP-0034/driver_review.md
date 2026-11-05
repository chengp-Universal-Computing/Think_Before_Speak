# EXP-0034 driver part 2: review findings (session 43 reviewer)

Brief: `research/experiments/EXP-0034/driver_review_brief.md`. Code: `research/experiments/exp_0034.py`
below `# ==== part 2`. Every input below was run with fake call factories only. The scripts are
`orchestrator/state/s43_dr_{main,mat,audit,elic}.py`, with output in the matching `.txt` files. No
model call was made. No file under `cross_context_v2/`, `EXP-0034/runs/` or `orchestrator/state/cc_v2/`
was opened. The tasks used are `cross_context_v1/dev.json` (D01, D02) and copies of them renamed H80
and H81.

## D1 (high): `ModelCheck.__call__`: the model-check rerun starts after the cap is reached

- Input: `spend = runs.Spend(15.0, 14.99)`; one receiver job with model `claude-haiku-5-5`; a fake call
  that reports `claude-sonnet-5-5` and costs USD 0.05.
- Call: `runs.run_jobs([job], drv.ModelCheck(make_call, spend), spend)` (what `run_chunk` does).
- Observed: 2 calls. `spend.total` was 14.99 when each one started. Final total: 15.09.
- Required: no call starts once the recorded total reaches USD 15 (plan section 6). After the first
  call the total is 15.04, so the rerun must not start. `ModelCheck` tests `self.spend.allow()` before
  the first call's dollars are added, because `run_jobs` adds them only after `ModelCheck` returns.
  `attempts()` (senders and writers) adds each call's dollars before the next check, and makes 1 call
  on the same input. Up to one extra call per job in flight (8) can start past the cap.

## D2 (high): `run_chunk` / `run_jobs`, and `run_material`: an exception loses the completed calls' dollars, and the resumed run repeats the calls

- Input: dev tasks D01 and D02, with senders and writers done; a fake call factory whose call for job
  `D02.1.G0.haiku.r0` raises `OSError(24, "Too many open files")`. `make_claude_receiver` catches only
  `TimeoutExpired`. A Ctrl-C during a chunk loses the chunk the same way, and the part 2 header says
  "an interrupted phase resumes".
- Call: `run_phase("dev", ...)`, then `run_phase("dev", ...)` again with a working factory.
- Observed: the first run raised after the chunk's other 11 jobs had completed (USD 0.11), queued jobs
  included. `spend.json` stayed at 0.04, and no file holds those 11 calls (there is no
  `dev/haiku.json`). The resumed run made all 12 haiku calls again. In the end: 39 calls made, USD 0.39
  spent, `spend.json` total 0.28, rows holding USD 0.28.
- Same in `run_material`: D02's sender replies "no list here" (rejected), and its retry raises. No D02
  record is written. The resumed run gives D02 two fresh attempts, so D02 gets 3 attempts in all,
  against "one retry". 4 calls were made (USD 0.04), and the records' rows hold USD 0.03. `spend.json`
  happened to hold the lost call, because D01's save ran after it; that depends on thread timing.
- Required: every call's dollars are in the spend total and in a row (Amendment 4: "every attempt's
  dollars count"; the call-cost audit). The cap is computed on the recorded total, so the lost dollars
  let real spend pass USD 15. A held-out chunk holds up to 24 calls, and their replies are thrown away
  and drawn again.

## D3 (high): `run_phase`: no order refusal for the elicitors or for the held-out senders and writers

- Input: an empty `out` directory; tasks H80 and H81.
- Call: `run_phase("elicit", H, out, set_name="heldout", make_elicitor=Fake...)`, then
  `run_phase("senders", H, out, make_call=fake)`.
- Observed: the elicitors ran (4 rows, USD 0.08) with no sender, writer, gold or held-out receiver
  record. The held-out senders ran (2 calls) with no dev chunk.
- Required: the full order in Amendment 2, item 13:
  - step 3: dev senders, writers, receivers and the pipeline review;
  - step 6: held-out senders and writers;
  - step 7: gold and verdicts;
  - step 8: held-out receivers;
  - step 9: the elicitors.

  `run_phase`'s docstring says it refuses while items 12, 13 and 21 are not met. It checks only two
  things: gold after the material, and the held-out receivers after the verdicts. Elicitors run early
  spend cap money that should go to the receivers first.

## D4 (medium): `ModelCheck` / `run_chunk` rows: when a job is rerun, its first call is missing from the audit's call and token counts

- Input: dev tasks D01 and D02. The fake reports `claude-sonnet-5-5` and then `claude-haiku-5-5` for job
  `D01.2.G0.haiku.r0`; each call has 100 input tokens and costs USD 0.01. `out` = `<tmp>/EXP-0034/runs`.
- Call: `run_phase` for senders, writers and dev; then `call_costs.tally(<tmp>)` and
  `call_costs.audit(<tmp>)`.
- Observed: 29 calls made, 2,900 input tokens, USD 0.29. That job's row has `cost_usd` 0.02 but
  `input_tokens` 100, and it is one row. The audit is clean and tallies 28 calls, 2,800 input tokens
  and USD 0.29.
- Required: the call-cost audit expects one row per model call (its docstring). The dollars are
  complete. The calls and tokens of every first call that `ModelCheck` reruns are missing from the
  experiment's recorded totals.
  - An elicitor row has the same problem: up to 2 asks of up to 2 calls each, in one row, with only
    the last ask's tokens.
  - EXP-0024's error retries already did this. What is new is the rerun of a successful wrong-model
    call, which carries full tokens.
  - The analysis's token means are not affected; they use the call whose reply is scored.

## D5 (low): `run_phase`: no frozen-task-hash refusal outside `main`

- Input: tasks H80 and H81, with H80's message changed. `task_problems("heldout", path=<that file>)`
  returns "sha256 differs from the frozen file".
- Call: `run_phase("senders", changed, out, make_call=fake)`.
- Observed: 2 calls.
- Required: the part 2 header says "no call while ... a frozen task file differs from its registered
  sha256" (item 21). Only `main` checks `task_problems`; `run_phase` does not.

## D6 (low): `attempts`: an acceptable reply from another model is thrown away when the cap stops its rerun

- Input: `Spend(15.0, 14.99)`; a sender reply that `sender_accept` accepts, reporting `claude-sonnet-5-5`,
  USD 0.05.
- Call: `drv.attempts(call, "p", "claude-opus-5-5", spend, drv.sender_accept, "H80")`.
- Observed: 1 call, `chosen` None, `stopped` "cost_cap". The row has no `parse`, because the reply was
  never checked. The record says `accepted: false`, so `receiver_jobs` marks arm 3S
  `missing_material`, which the analysis scores as every required check failed.
- Required: item 4 applies when both attempts failed. Here the phase did not finish, and plan section 6
  makes no decision on unfinished phases. `ModelCheck` keeps the reply in the same situation.

## D7 (low): `run_elicitors`: replies from another model that fail to parse are not rerun

- Input: a fake elicitor whose haiku `ask` returns `error` "no JSON object with an 'issues' list in the
  reply" and two replies reporting `claude-sonnet-5-5`.
- Call: `drv.run_elicitors([D01], runs.Spend(15.0, 0.0), Elicitor)`.
- Observed: one haiku ask. The row is filed with that error and `model_reported` `claude-sonnet-5-5`.
- Required: item 10 says "a call that reports another model is rerun once". The loop stops on
  `asked.error` before it checks the models. Receivers and senders still get their own error retry; an
  elicitor ask gets none after its two internal attempts.

## D8 (low): `run_elicitors`: the model elicitor's own second call starts past the cap

- Input: `Spend(15.0, 14.99)`; `ModelElicitor(model=..., runner=fake)`, whose CLI output costs USD 0.05
  and does not parse.
- Call: `drv.run_elicitors([D01], spend, make_elicitor)`.
- Observed: 2 calls, both started with `spend.total` at 14.99. Final total: 15.09.
- Required: no call starts once the recorded total reaches USD 15. `ModelElicitor.ask` (default
  `attempts=2`) makes its retry without a cap check, and the driver checks the cap only between asks.
  EXP-0024 had the same. The driver could pass `attempts=1` and do the retry itself.

## Checked, no finding

- Pins refuse before any call.
- Gold refuses until the sender and writer records exist.
- The held-out receivers refuse until every suspect check has a verdict.
- Held-out chunks run haiku's six arms before sonnet's, each in the order 2, 3, 3S, 5, 3L, 1, and a
  written chunk or record is never run again.
- Senders and writers name the model explicitly, get one retry, have a wrong-model reply rerun once,
  and use the first accepted reply.
- The workspace and the digest are rebuilt from the stored reply and checked against their sha256.
- `missing_material` rows are scored on an empty artifact, on both repeats, with no cost, in the form
  the analysis reads.
- Error rows keep the summed dollars. Cost-cap skips carry no cost.
- `Spend` and the `spend.json` writes in `run_material` are locked.
- S, S$ and W$ (`material_costs`) count every call. `models_apart` compares the calls actually used.
