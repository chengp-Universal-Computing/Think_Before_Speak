# Review brief: usage ledger v2 and the historical reconciliation (topic `ledger`)

Read `research/review/c05/BRIEF_COMMON.md` first; it is binding. Topic name for paths: `ledger`.
Acceptance gate G02 (taskbook `docs/directives/v3.1-cycle05.md` §3 and §13). **Final reply due by 07:35Z.**

## Under review (at bf3ad7f)

- `orchestrator/usage_ledger.py`, `orchestrator/usage_sources.py`, and how `orchestrator/runner.py`
  uses them (budget, fail-closed stop).
- `tests/test_usage_ledger.py`, and the ledger and budget tests in `tests/test_runner_v2.py`.
- `research/experiments/EXP-0050-usage-ledger-v2.md`, `research/experiments/exp_0050_reconcile.py`,
  `research/experiments/EXP-0050/` (`reconciliation.json`, `usage-run-976d7098.reconstructed.jsonl`).
- `reports/TOKEN_LEDGER_AUDIT.md`: every factual claim.
- The live run (read the real repository's files; the runner appends to them):
  `orchestrator/token_ledger/usage-run-28617b6b.jsonl`, `orchestrator/state/runner/run_state.json`,
  `orchestrator/state/runner/sessions/session_0001.json` and `session_0002.json`.

## Checks

- **L1 Categories.** Input, output, cache creation, cache read, provider-reported total and estimated
  cost are kept separate; cache fields are not double counted when a provider total includes them.
- **L2 Properties.** Stable invocation ids, parent/child links, resume ids, deduplication, crash-safe
  persistence, idempotent replay, partial records, explicit UNKNOWN. For each: the code (`path:line`)
  and a test.
- **L3 The ten required test cases** (new session, resumed session, multiple subagents, nested or
  parallel calls, retry after timeout, duplicate event delivery, crash during write, missing final
  response, interrupted benchmark, cache token reporting): each exists and really tests what it is
  named for (read it, run it).
- **L4 Negative controls.** At least three mutants of the ledger code in a separate copy (for example
  dedup removed, a cache field double counted, UNKNOWN treated as 0) each make the tests fail.
- **L5 Fail-closed budget.** When usage is unknown or partial, the runner does not claim enough budget
  remains. Find the code path and its test; mutate it.
- **L6 EXP-0050 reproduces.** Re-run the reconciliation as its record documents (in your copy; if it
  needs the 48-hour run's transcripts, read them where they are but record only counts and hashes)
  and compare with `reconciliation.json` and the report's numbers. Is the reconstructed total
  supported by more than its agreement with an expected total (taskbook §3, P0 acceptance)?
- **L7 The live run.** Do the ledger records of sessions 1 and 2 (they failed authentication in about
  2 s) and the runner's "Tokens used so far in this run: 0 (a lower bound: 1 open item(s))" follow
  from the code? Is session 3's in-flight (open) record handled as the code says?
- **L8 Report claims.** List each numeric or factual claim in `reports/TOKEN_LEDGER_AUDIT.md` and say
  which you reproduced, which you could not, and which are wrong.
