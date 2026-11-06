# EXP-0050: usage ledger v2 and the 48-hour run's usage, reconstructed

**Cycle 05, P0 (token accounting).** Written by the attended Cycle 05 preflight session,
2026-11-06. Deterministic; no model calls (the source check in §2 used the two short sessions of
EXP-0051's sandbox probe). The audit report built on this record: `reports/TOKEN_LEDGER_AUDIT.md`.

## 1. Code and tests

- `orchestrator/usage_ledger.py` (the ledger, its reducer and `budget_decision`),
  `orchestrator/usage_sources.py` (CLI results, stream output, transcripts), and the runner's use of
  them (`orchestrator/runner.py`, `_usage_event`).
- `tests/test_usage_ledger.py`: 29 tests, one or more per case the taskbook lists (new session,
  resumed session, multiple subagents, nested and parallel calls, retry after a timeout, duplicate
  delivery, crash during a write including a real SIGKILL, missing final response, interrupted
  benchmark, cache token reporting), plus fail-closed budget decisions and source parsing.

```console
$ python3 -m unittest tests.test_usage_ledger        # 2026-11-06, about 05:05Z
Ran 29 tests in 0.386s
OK
```

## 2. The source of truth, checked with this CLI

From `research/experiments/EXP-0051/sandbox_probe.json` (two real sessions, CLI 2.1.319,
2026-11-06T05:07:48Z to 05:08:32Z; see EXP-0051):

- boundary session (sonnet, one Agent-tool subagent): result `modelUsage` 196,410 tokens, equal to
  its transcripts (2 files: main and subagent); result `usage` 152,124 (no subagent);
- SIGINT session (haiku, stopped by SIGINT 20 s in): the CLI still printed one result, whose
  `modelUsage` (56,901) equalled its transcript.

## 3. The historical reconstruction

```console
$ python3 -m research.experiments.exp_0050_reconcile --out research/experiments/EXP-0050   # 05:49:05Z
sessions 1 to 67: ledger 1,631,887,489, reconstructed 2,743,426,123, missed 1,111,538,634 (40.5%); agree 66, conflict [38], unknown [], cut-off calls 1
  cycle 1 (sessions 1 to 24): ledger 277,018,043, reconstructed 319,487,693, missed 13.3%, USD 215.5
  cycle 2 (sessions 25 to 40): ledger 269,916,810, reconstructed 648,075,917, missed 58.4%, USD 321.38
  cycle 3 (sessions 41 to 54): ledger 521,599,441, reconstructed 1,137,499,442, missed 54.1%, USD 455.69
  cycle 4 (sessions 55 to 67): ledger 563,353,195, reconstructed 638,363,071, missed 11.8%, USD 281.11
v2 ledger reduce: 2,743,426,123 tokens over 201 invocations, complete True
experiment calls: {'calls': 2605, 'input_tokens': 10725988, 'output_tokens': 7081278, 'cost_usd': 35.78032283}
outside the runner: [('3438583c', 0), ('eff12c87', 21840), ('afa35d5c', 21850)]

$ python3 -m orchestrator.usage_ledger totals research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl
(total_tokens 2743426123, complete true, invocations 201; input 25,394, output 23,645,480,
 cache writes 40,549,337, cache reads 2,679,205,912; cost_usd_estimate 1273.68)
```

Files (derived numbers and sha256 only, no transcript text):

- `EXP-0050/reconciliation.json`: per session the ledger row, the cost state, the transcripts'
  per-call sum, each transcript file's message count, cut-off calls and sha256, and the
  reconstructed figure; per-cycle totals; experiment calls; the non-runner transcripts;
- `EXP-0050/usage-run-976d7098.reconstructed.jsonl`: 201 `tbs.usage-event/2` events (67 sessions with
  their own usage, `usage_scope: self`, and 134 subagent events inside them).

The earlier audit, `orchestrator/token_ledger/cost_state_audit.json` (sessions 1 to 64), is left as
it was. A rebuild with the same tool for sessions 1 to 64 reproduced every entry of it exactly
(checked at about 04:55Z); sessions 65 to 67 are new.

## 4. Session 38

| Source | Tokens |
|---|---|
| ledger row | 15,640,729 |
| cost state | 31,733,229 |
| transcripts (main + 1 subagent) | 32,076,566 |

The difference, 343,337, is exactly the subagent transcript's last message (05:13:21Z, input 2,
output 8, cache read 340,048, cache write 3,279, `stop_reason` null), the call in flight when the
CLI's background limit stopped the subagent. The runner's record of the session
(`orchestrator/state/sessions/session_0038.json`, git-ignored, `stderr_tail`) reads: "Background tasks
still running 10m after the last turn (subagent "Fact-check Cycle 2 summary and ADR-0005"); stopping
them." The cost state never added the call. Reconstructed figure: 32,076,566.

## 5. Not reconstructed

- Experiment calls: their rows are the only source (no transcripts: `--no-session-persistence`); the
  input counts include the cache and cannot be split.
- Sessions outside this machine's transcript store: none known.
