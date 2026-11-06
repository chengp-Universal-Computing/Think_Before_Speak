# Independent review, topic `ledger` (Cycle 05, gate G02)

Reviewer: independent Reviewer context started by runner session 3 (2026-11-06, 06:51Z to 07:04Z
by `date -u`). Findings are numbered in the order found and never renumbered.

## 1. Verdict

**FAIL.** The ledger is fail-closed as the runner uses it today, the ten test cases exist and run,
12 of 14 mutants are caught, and EXP-0050 reproduces byte for byte. But the ledger's resumed-session
(lineage) logic hides open or later invocations of a lineage. Totals then read complete and
`budget_decision` allows dispatch, and a resume's own usage is dropped (F4, high: P0 acceptance
"resume usage is included" and the fail-closed rule). Two figures in the report are also not in
the evidence file they cite (F8).

## 2. Provenance

- Clean copy: `mkdir -p $TMPDIR/c05rev-ledger/tree && git archive bf3ad7f | tar -x -C $TMPDIR/c05rev-ledger/tree`
  ($TMPDIR = `/tmp/claude-501`), at 06:51Z.
- History: `git clone -q /Users/user/Think_Before_Speak $TMPDIR/c05rev-ledger/clone`. Its
  `git log -1 --format='%H %s'` printed `bf3ad7f43d256820e6b134964c9786dc3f9c591d Cycle 5 session 2: verified progress`.
- Mutants: one fresh copy of the tree per mutant under `$TMPDIR/c05rev-ledger/mut/M*`.
- Live-run files were read in place, read-only: `orchestrator/token_ledger/usage-run-28617b6b.jsonl`
  (5 lines when read; the archive has 4), `orchestrator/state/runner/run_state.json`, `sessions/session_0001.json`, `session_0002.json`.
- Transcripts (`~/.claude/projects/-Users-user-Think-Before-Speak/`) were read in place. Only
  counts, token sums, timestamps and sha256 values were printed or stored.
- Nothing was written outside this folder and `$TMPDIR/c05rev-ledger/`. No git writes in the real
  repository. No `python3 -m orchestrator`, no network, no `claude`.

## 3. Checks

| id | What was checked | Command / file | Observed | Outcome |
|---|---|---|---|---|
| L1 | Categories kept apart; cache not double counted | `orchestrator/usage_ledger.py:73,101-102,111-135,138-146,190`; tests `tests/test_usage_ledger.py:219-235`; mutants M3, M4 | Exactly four additive fields. Extra keys such as a provider `total` are refused (`:115-117`, test `:245`). `total` = in + out + cache write + cache read. Driver rows whose input includes the cache are normalized (`:130-134`). The cost estimate is a separate field and separate total (`:190,335-356`). M3 (cache read counted twice) and M4 (no normalization) are both KILLED. Empirical support that `modelUsage.inputTokens` excludes the cache: the cost state (sum of four modelUsage fields) equals the per-call transcript sum for 66/67 sessions (B1 in `reproduce_exp0050.out`) | **PASS** |
| L2 | Properties with code and test | see list below | Seven of eight properties have correct code and a test. **Resume ids:** the lineage logic (`usage_ledger.py:303-317`) covers every other invocation of a lineage, including open ones and later per-run reports (F4, `repro_reduce.out` R1, R1b, R2) | **FAIL** |
| L3 | The ten required test cases | read `tests/test_usage_ledger.py`; `python3 -m unittest -v tests.test_usage_ledger tests.test_runner_v2` | All ten exist and test the named case at ledger level: new `:40`, resumed `:53,62,67`, subagents `:74,82`, nested/parallel `:88,98` (real threads and processes), retry `:119`, duplicate `:128`, crash `:157,171` (real SIGKILL), missing final `:196`, interrupted benchmark `:203`, cache `:219`. Run: 29/29 ledger tests ok, `FailClosedUsage` 2/2 ok. The one ERROR in that run (`Controls...dde1634`) needs git history; in the clone it printed `Ran 1 test ... OK`. Limits: the resumed-session tests never include an open resume (F4). "Missing final response" is tested only in the reducer, not in the runner (F5) | **PASS** |
| L4 | Negative controls (at least 3 mutants fail the tests) | `mutants.py` -> `mutants.out` | **12 of 14 KILLED**: dedup removed (M1), content dedup removed (M2), cache double counted (M3, M4), UNKNOWN as 0 (M5), partial as final (M6), budget fail-open (M7), torn line not ended (M8), corrupt lines ignored (M9), `usage` instead of `modelUsage` (M10), runner ignores `usage_unknown` (M11), runner writes partial as final (M12). SURVIVED: M13 (the runner writes no `started` event; F5) and M14 (no `fsync`; F6) | **PASS** |
| L5 | Fail-closed budget | `usage_ledger.py:376-394`; `runner.py:101-103,513-525`; tests `test_usage_ledger.py:259-274`, `test_runner_v2.py:258-264`; mutants M5, M7, M11, M12 | Incomplete totals give `may_dispatch False` unless `policy="charge"` with a positive charge. The runner config is `usage_policy: "stop"` with charge 0 (`runner.py:102-103`). On an incomplete total it stops with `usage_unknown` (`:522-525`). All four mutants KILLED. Caveat: `reduce` can call totals complete while a resumed invocation is open (F4). That cannot happen in this runner, because nothing in the tree except tests writes `usage_span`/`resume_of` (grep) | **PASS** (runner as configured; see F4) |
| L6 | EXP-0050 reproduces; support beyond agreement with an expected total | `reproduce_exp0050.py` -> `.out` | The record's own builder, run from the clean copy, wrote a reconstructed jsonl with the **same sha256** (`e0e27b5f44b8e685`). All session, cycle and total figures are identical. The only differences are in the experiment-call tally, which now includes EXP-0051's 5 Cycle 05 calls (F7). An independent recount with my own parser: 67/67 session ids match the state files; 67/67 file lists and every file sha256 match; 67/67 cost states match the record; 67/67 ledger rows match; transcripts equal the cost state for 66 sessions (38 is the conflict). The acceptance basis is the per-session agreement of two aggregation paths (per-call transcript sum and CLI cost state), and it holds independently. Caveat (the report's own §7): both paths are the CLI's accounting; no provider record exists | **PASS** |
| L7 | Live run: sessions 1-2, the "0 (a lower bound: 1 open item(s))" line, session 3's open record | live ledger, session files, `repro_reduce.out` R4, transcripts B6 | In sessions 1 and 2 the result has `modelUsage` = {} (empty), `usage` all 0, `total_cost_usd` 0, `duration_api_ms` 0. `usage_from_results` treats an empty but present `modelUsage` as complete (`usage_sources.py:104-106`), so the runner wrote `final`, 0 tokens (`runner.py:749-752`; ledger lines 2 and 4). Their transcripts each hold 1 assistant message with 0 tokens (B6). The prompt line comes from `runner.py:643`. `_one_session` appends s0003's `started` event (`:688`) before `build_prompt` (`:690`), so the one open item is session 3 itself. R4 reproduces the exact string from ledger lines 1-5. Session 3 has only `started` (line 5), and `reduce` reports it as unknown, "started, never closed" (`usage_ledger.py:293-294`). `totals` printed `complete false`, exit 1. The budget check runs only between sessions (`runner.py:513`); `_collect` closes the session after it ends (`:707,735,746-779`). Not yet observable while it runs | **PASS** |
| L8 | Every claim in `reports/TOKEN_LEDGER_AUDIT.md` | table in §3.1 | 24 claims reproduced, 2 not supported by the cited evidence (F8), 4 not checked (UNKNOWN), none found false | **FAIL** (F8: figures not supported by their cited file) |

### L2 property list (bf3ad7f)

| Property | Code | Test | Outcome |
|---|---|---|---|
| Stable invocation ids | `runner.py:676-689` (number saved before the `started` event; ids `{run_id}/s{n:04d}`, fixed event ids); content-derived ids `usage_ledger.py:194-195` | `test_usage_ledger.py:128,139` | PASS |
| Parent/child | `usage_ledger.py:181-184,318-332` | `:74,82,88` | PASS |
| Resume ids | `usage_ledger.py:296-317,361-373` | `:53,62,67` | **FAIL** (F4) |
| Deduplication | `usage_ledger.py:251-262` | `:128` (M1, M2 killed) | PASS (F3 low) |
| Crash-safe persistence | `usage_ledger.py:404-432,437-456` | `:157,171` (M8, M9 killed) | PASS for a process crash; OS crash untested (F6) |
| Idempotent replay | `usage_ledger.py:194-195,251-262` | `:139` | PASS |
| Partial records | `usage_ledger.py:288-290,350-351`; `runner.py:760-777` | `:212`, `test_runner_v2.py:258` (M6, M12 killed) | PASS |
| Explicit UNKNOWN | `usage_ledger.py:291-294,352-353,390-394`; `runner.py:688-689,778-779` | `:196,119,259` (M5 killed) | PASS in the ledger; the runner's `started`/`unknown` path is untested (F5) |

### 3.1 Claims in `reports/TOKEN_LEDGER_AUDIT.md`

| Line | Claim | Result | Evidence |
|---|---|---|---|
| 3-5, 57 | ledger 1,631,887,489; reconstructed 2,743,426,123; missed 1,111,538,634 (40.5%) | reproduced | A3, B3 |
| 9-10 | all 67 sessions reconstructed, none unknown | reproduced | A3 (`unknown []`) |
| 20 | earlier segments: 19 sessions, 790,579,165 | reproduced | B3 |
| 21 | the runner never resumed | reproduced for bf3ad7f code (no `resume_of` producer); 48-hour run not checked | grep |
| 22 | subagents never counted: 320,959,469 | reproduced | B3 |
| 25 | EXP-0044 retries: 7 | UNKNOWN (not checked) | - |
| 26, 63-67 | session 38: 343,337; call at 05:13:21Z, 340,048 cache read, 8 output, no stop_reason | reproduced | B0, B5 (also input 2, cache write 3,279) |
| 28-31 | probe: modelUsage 196,410 = transcripts; usage 152,124; SIGINT 56,901 | **not supported by the cited file** (F8). The committed probe shows 178,785 / 133,206 / 58,201; the equalities hold there | `claims_extra.out`, git history |
| 32-33 | 2.1.317 wrote cost-state; 2.1.319 does not | first half reproduced (67/67 cost states); second UNKNOWN | B1 |
| 46-47 | input 25,394; output 23,645,480; cache writes 40,549,337; cache reads 2,679,205,912 (97.7%); USD 1,273.68 | reproduced | A4, B3 |
| 53-56 | per-cycle table | reproduced | A3 |
| 59-62 | 66 of 67 agree by two aggregation paths | reproduced independently | B1 |
| 66 | session 38's dollar figure omits that call | consistent: cost-state USD = ledger USD for 38 | B0 |
| 68-71 | cycles 1 and 3 match the final report; cycle 2 +343,337; 55-64 = 511,527,025; 65-67 add 126,836,046 (52,169,108; 40,371,173; 34,295,765); their ledger rows = main transcripts | reproduced | `reports/FINAL_RESEARCH_REPORT.md:264-266,307`; B0, B4 |
| 73-75 | experiment calls 2,605 rows, 10,725,988 in, 7,081,278 out, USD 35.78, 7 smoke | reproduced from the committed record, and from the rerun minus EXP-0051 (5 calls, 401,797 / 5,562 / 0.349) | A1, A5 (F7) |
| 75-76 | non-runner sessions 21,840 and 21,850 | reproduced | A6 |
| 77-78 | preflight session's use recorded in the cycle report | UNKNOWN (not checked) | - |
| 82-84 | root cause 1 numbers | reproduced | B3 |
| 86-87 | 0 timeouts, 0 failures | reproduced: 67 rows `ok False` 0; 67 session files `timed_out` 0, nonzero exit 0 | `claims_extra.out` |
| 89-90 | 1,523,467,310 vs 2,616,590,077 (cost state 2,616,246,740) | reproduced | B4 |
| 97-111 | corrective actions (started before the agent, final/partial/unknown, `--session-id`, reconcile writes lower bounds) | reproduced by reading (`runner.py:669,688-704,746-779,1206-1226`) and the live ledger's `started` lines; the runner-level `started` path has no test (F5) | read |
| 115-131 | tests table | reproduced | `tests_base.out` (29 ok; FailClosedUsage 2 ok) |
| 131 | reconstruction reduced by the ledger: 201 invocations, complete | reproduced | A4 |
| 133 | full suite 1,444 OK (skipped=1) at `cba8a18` | UNKNOWN: my run of the suite at `cba8a18` (in a separate `$TMPDIR` clone) was denied by the permission system | - |
| 147 | `cba8a18` on `origin/dev/tbs-stabilization-cycle-05` | local remote-tracking ref contains it (`git branch -r --contains cba8a18`); the remote itself is UNKNOWN (no network) | command |
| EXP-0050 §3 | a rebuild of `cost_state_audit.json` reproduced sessions 1-64 exactly | reproduced: 64/64 identical entries | `claims_extra.out` |

## 4. Findings

**F1 (low). An empty `modelUsage` is accepted as a complete zero without corroboration.**
`usage_sources.py:104-106` makes a `final` report from any `modelUsage` mapping, including `{}`. For
sessions 1 and 2 that is right: `duration_api_ms` 0, and their transcripts hold 0 tokens (B6).
Nothing checks it, though, so a CLI result that reports `{}` after real calls (an error path)
would be booked as a complete 0. Reproduction: `repro_f1.py` -> `repro_f1.out`. A result with
`modelUsage: {}`, `duration_api_ms` 41000 and 6 turns gives `complete=True`, 0 tokens. Proposed fix: in `usage_from_results`, treat an empty `modelUsage` as complete only when
`duration_api_ms` is 0 (or the transcripts hold no tokens); otherwise return `partial`.

**F2 (low). Every session's prompt shows at least one open item: itself.** `runner.py:688`
appends the session's `started` event before `build_prompt` (`:690`) reads the totals (`:634,643`).
So "a lower bound: N open item(s)" always includes the reader, and the caveat carries no signal
(session 3's "0 (a lower bound: 1 open item(s))" is exactly this; R4). Proposed fix: compute the
prompt figure before appending the `started` event, or exclude the current invocation and say so.

**F3 (low). The same `event_id` with different content is silently dropped as a duplicate.**
`usage_ledger.py:257` dedups on the id alone. Two different `final` reports with one id give
`duplicates=1`, no conflict, and `complete=True` (R3). The runner's ids are fixed per invocation
(`{inv}/final`, `runner.py:752`). A re-collect after a crash between `_usage_event` (`:735`) and
`_save` (`:744`) that sees a different result would be lost without a trace. Proposed fix: when an
id repeats with different content (`CONTENT_KEYS`), record a conflict instead of a duplicate.

**F4 (high). A lineage-span report hides every other invocation of its lineage, including open
resumes and later per-run reports.** `usage_ledger.py:314-315` picks a representative and covers
`i for i in invs if i != rep`, whatever each one's phase or position in the chain. Reproduction
(`repro_reduce.py`, output `repro_reduce.out`):
- R1: s0001 `final` 110 with `usage_span: lineage`, then its resume s0002 only `started`. Result:
  `complete=True`, `open_items=0`, `may_dispatch=True`. Control without the span: s0002 stays
  unknown and `may_dispatch=False`.
- R1b: the resume has a `partial` of 550. It is dropped: total 110, complete.
- R2: the resume has its own per-run `final` of 45. Total 110 instead of 155, complete.

This breaks fail-closed (taskbook §3 "must not claim that sufficient token budget remains") and P0
acceptance ("resume usage is included") for the resume representation that the module docstring
and report §1 define. Impact today is nil: no code at bf3ad7f outside the tests writes
`usage_span` or `resume_of` (grep), so the live run and EXP-0050 are unaffected. The tests'
resumed-session cases never include an open or later invocation. Proposed fix: in `reduce`, cover
only lineage members that precede `rep` in `_chain_order`. Keep later members counted and their
open states open, and flag a lineage that mixes `lineage` and `invocation` spans as a conflict.
Add tests for R1, R1b and R2.

**F5 (medium). The runner's `started` event and its no-result `unknown` path have no test.**
Mutant M13 deletes `runner.py:688-689` (the `started` event written before the agent runs), and
`tests.test_usage_ledger` plus `FailClosedUsage` still pass (`mutants.out`). No test anywhere in
`tests/` reads the runner's open items (grep for `/started`, `.unknown`, `open_items` outside
`test_usage_ledger.py`: only `test_runner_v2.py:262,270`). The fake CLI has two modes, `complete`
and partial (`test_runner_v2.py:234-247`), and no "no result at all" mode, so `runner.py:778-779`
is untested too. These lines are the fix for the report's root cause 2. The live ledger shows they
work today (lines 1, 3, 5), but a regression would go unnoticed. Proposed fix: a runner-level test
whose fake agent prints nothing (and one that checks the totals while the agent runs) asserting
an `unknown` item and `usage_unknown`.

**F6 (low). `fsync` is not covered by any test (M14 survives).** Process crashes are tested (a
real SIGKILL); power loss or an OS crash cannot be tested this way. The report's "crash-safe"
wording covers process crashes. Proposed fix: say "process-crash-safe (tested); `fsync` for OS
crashes (untested)" in the report or module docstring.

**F7 (low). Re-running EXP-0050 at bf3ad7f does not reproduce its experiment-call tally.**
`exp_0050_reconcile.py:101` uses `call_costs.tally()` over every experiment in the tree. The
rerun now includes EXP-0051 (Cycle 05, 5 calls, 401,797 in, 5,562 out, USD 0.349) and prints
2,610 calls instead of the 48-hour run's 2,605 (`reproduce_exp0050.out` A1, A5). The committed
figure is right for the 48-hour run; the script is not pinned to it. Proposed fix: restrict the
tally to run-976d7098's experiments (or record the commit the figures were built at).

**F8 (medium). The report's and EXP-0050's probe figures are not in the evidence file they cite.**
`reports/TOKEN_LEDGER_AUDIT.md:28-31` and `research/experiments/EXP-0050-usage-ledger-v2.md:25-31`
give 196,410 / 152,124 / 56,901 and cite `research/experiments/EXP-0051/sandbox_probe.json`, "two
real sessions ... 05:07:48Z to 05:08:32Z". That file has exactly one version in git (`b0d4cd6`).
It records a later run, 06:13:46Z to 06:14:42Z, with modelUsage 178,785 = transcripts 178,785,
`usage` 133,206, and SIGINT 58,201 = 58,201 (`claims_extra.out`; history checked in the clone).
The qualitative claims hold on the committed probe. The cited numbers cannot be reproduced from
the repository. Proposed fix: add a new dated note (do not edit the records) that cites the
committed probe's figures and says the 05:07Z run's output was not kept.

## 5. Commands run (exit codes)

| Command | Exit |
|---|---|
| `git archive bf3ad7f \| tar -x -C $TMPDIR/c05rev-ledger/tree`; `git clone -q ... clone`; `git log -1` | 0 |
| `python3 -m orchestrator.usage_ledger totals orchestrator/token_ledger/usage-run-28617b6b.jsonl` (real repo, read-only) | 1 (incomplete: s0003 open) |
| inline `python3` summaries of the live ledger, `session_000{1,2}.json` (keys and counts only), `run_state.json` | 0 |
| `cd tree && python3 -m unittest -v tests.test_usage_ledger tests.test_runner_v2` (output copied to `tests_base.out`) | 1 (52 run; 51 ok; 1 ERROR needing git history) |
| `python3 research/review/c05/ledger/repro_f1.py > repro_f1.out` | 0 |
| `cd clone && python3 -m unittest tests.test_runner_v2.Controls` | 0 (`Ran 1 test ... OK`) |
| `python3 research/review/c05/ledger/mutants.py > mutants.out` | 0 (12 KILLED, 2 SURVIVED) |
| `python3 research/review/c05/ledger/repro_reduce.py > repro_reduce.out` | 0 |
| `python3 research/review/c05/ledger/reproduce_exp0050.py > reproduce_exp0050.out` (11.4 s) | 0 |
| `python3 research/review/c05/ledger/claims_extra.py > claims_extra.out` | 0 |
| `git branch -r --contains cba8a18`; `git log` of `sandbox_probe.json` (real repo and clone, read-only) | 0 |
| full suite at `cba8a18` in `$TMPDIR/c05rev-ledger/clone_cba` | not run: denied by the permission system |
| grep for `usage_span=`, `resume_of=`, `/started`, `open_items` in the copy's `*.py` and `tests/` | 0 |
