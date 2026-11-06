# Token ledger audit (Cycle 05, P0)

**Outcome.** The 48-hour run's ledger held **1,631,887,489** tokens for runner sessions 1 to 67;
the evidence on this machine reconstructs **2,743,426,123**, so the ledger missed **1,111,538,634
tokens (40.5%)**. The cause is in the runner, not the CLI: it kept only the `usage` field of each
session's last result, which excludes subagents and earlier result segments. A new usage ledger
(`orchestrator/usage_ledger.py`) takes the CLI's cumulative `modelUsage`, records every
invocation including the ones that never return, and makes the runner stop dispatching when usage
is unknown (fail-closed). The historical gap is reconstructed for all 67 sessions; no session is
left unknown. **Implemented and tested; independent review pending** (scheduled for the Cycle 05
runner sessions, `reports/INDEPENDENT_REVIEW_C05.md`).

Record with every command and output: `research/experiments/EXP-0050-usage-ledger-v2.md`.

## 1. Model-calling paths and their source of truth

| Path | How it calls a model | Source of truth used now | Before Cycle 05 |
|---|---|---|---|
| Runner sessions | `claude -p` process per session (`orchestrator/agent.py`) | the last result's cumulative `modelUsage` (`--output-format stream-json`); else the session's transcripts as a lower bound; else UNKNOWN | the last result's `usage` only |
| Sessions re-invoked by background notifications ("resumed" segments of one process) | the same process prints several results | the last result's `modelUsage` is cumulative over all segments | earlier segments lost (19 sessions, 790,579,165 tokens) |
| Resumed Claude sessions (`--resume`) | a new process on an existing session | events carry `lineage_id` and `usage_span: lineage`; a lineage's cumulative reports are never summed (the SDK documents resumed results as the session's whole total) | not handled; the runner never resumed |
| Subagents (Agent tool), including every Reviewer and fact-checker of the run | in-process | included in the parent's `modelUsage` (`usage_scope: self_and_children`); breakdown events can be added with `in_parent_count` and are not added twice | never counted (320,959,469 tokens) |
| Evaluator calls (the gates) | none: deterministic | n/a | n/a |
| Benchmark calls (EXP drivers, `tbs/model_elicitor.py`) | separate `claude -p` processes, `--no-session-persistence` | their committed per-call rows (`research/experiments/call_costs.py`); the ledger API takes them as `benchmark_call` events with `in_parent_count: false` | outside the ledger by design; summed separately |
| Retries | driver retries live inside their rows (EXP-0044: 7) | each attempt is its own invocation (`attempt`), so a retry never hides the failed attempt's use | not recorded |
| Cancelled or interrupted calls | a call cut off mid-stream | counted from its transcript line (input was processed), flagged | lost from the cost state (session 38: 343,337 tokens) |

**Empirical check of the source, with this CLI (2.1.319).** A real session with one subagent
(`research/experiments/exp_0051_sandbox_probe.py`) reported `modelUsage` of 196,410 tokens, equal
to its two transcripts' per-call sum, while its `usage` field said 152,124 (the subagent left out).
A session stopped by SIGINT still printed a result whose `modelUsage` (56,901) equalled its
transcript. CLI 2.1.317 (the 48-hour run) also wrote `cost-state` events; 2.1.319 does not, so that
cross-check is not available for new sessions.

## 2. Categories

Every record keeps the four fields apart: `input_tokens` (fresh input), `output_tokens`,
`cache_creation_input_tokens`, `cache_read_input_tokens`. In the Anthropic API the input count
excludes cache reads and writes, so their sum is the total with nothing counted twice. The EXP
drivers recorded input with the cache included and did not keep the cache fields; those rows are
reported as recorded (input plus output) and are normalized only where the fields exist
(`normalize_usage(input_includes_cache=True)`). Dollar figures are the CLI's list-price estimates
(`total_cost_usd`), **not a bill**: subscription use is not billed per token, and no billing data
was available.

Sessions 1 to 67, reconstructed: input 25,394; output 23,645,480; cache writes 40,549,337; cache
reads 2,679,205,912 (97.7% of all tokens); estimated USD 1,273.68.

## 3. Reported against reconstructed

| Cycle | Sessions | Ledger (reported) | Reconstructed | Missed by the ledger | Estimated USD |
|---|---|---|---|---|---|
| 1 | 1 to 24 | 277,018,043 | 319,487,693 | 13.3% | 215.50 |
| 2 | 25 to 40 | 269,916,810 | 648,075,917 | 58.4% | 321.38 |
| 3 | 41 to 54 | 521,599,441 | 1,137,499,442 | 54.1% | 455.69 |
| 4 | 55 to 67 | 563,353,195 | 638,363,071 | 11.8% | 281.11 |
| 1 to 4 | 1 to 67 | 1,631,887,489 | 2,743,426,123 | 40.5% | 1,273.68 |

- **How each figure was reconstructed.** For 66 of 67 sessions two independent aggregation paths
  agree exactly: the transcripts' per-call sum (main plus subagents, one entry per message id) and
  the CLI's cumulative cost state. That agreement, not a match with any expected total, is the
  acceptance basis.
- **Session 38 is the one conflict.** Its transcripts hold 343,337 tokens more than its cost state:
  one call (05:13:21Z, 340,048 cache-read tokens, 8 output tokens, no `stop_reason`) that its
  fact-checker subagent had in flight when the CLI's 10-minute background limit stopped it. The
  cost state never added it, so the run's dollar figure for that session is low by that call. The
  reconstruction uses the larger figure and flags it.
- **Against the final report.** Cycles 1 and 3 match its Costs table exactly. Cycle 2 is higher by
  343,337 (session 38 above; the report used the cost state). Sessions 55 to 64 match its Cycle 4
  table (511,527,025); sessions 65 to 67, which no audit had covered, add 126,836,046 (52,169,108,
  40,371,173 and 34,295,765; their ledger rows held only the main transcripts).
- **Unknown or unrecoverable.** No runner session. Not covered by any ledger, and reported apart:
  the run's experiment calls (2,605 rows, 10,725,988 input tokens including cache plus 7,081,278
  output, USD 35.78 estimated, and 7 smoke calls); two small Claude Code sessions just before and
  during the run that were not runner sessions (21,840 and 21,850 tokens; their purpose is not
  recorded); and any interactive setup session whose transcript is not on this machine (none is
  known). The attended Cycle 05 preflight session's own use is recorded in the cycle report from its
  transcript (this CLI writes no cost state, so that figure has one source only).

## 4. Root causes

1. `orchestrator/agent.py` (v1) parsed only the last result object and kept its `usage`, which the
   CLI documents as excluding subagents and which covers only the last segment: 790,579,165
   tokens from earlier segments and 320,959,469 from subagents were lost.
2. Nothing was written before a session started, so a session that never returned would have had no
   record at all, and the ledger had no way to say "unknown" (none happened in the run: 0 timeouts,
   0 failures).
3. A call cut off mid-stream is in the transcript but not in the cost state (session 38).
4. The budget check read the incomplete ledger: at session 65's start it read 1,523,467,310 tokens
   against 2,616,590,077 reconstructed for sessions 1 to 64 (2,616,246,740 by the cost state). The
   ceiling was never near, so no decision was affected.
5. Benchmark calls ran in separate processes without transcripts; their committed rows are the only
   record, with the cache fields folded into input.

## 5. Corrective actions (implemented)

- `orchestrator/usage_ledger.py`: `tbs.usage-event/2`, one checksummed line per event, appended
  with one `write` under `flock`, `O_APPEND` and `fsync`; a torn last line is reported, never
  silently dropped, and the next append starts a new line. Stable invocation ids, parent/child
  (`parent_id`, `in_parent_count`), resume lineage (`lineage_id`, `resume_of`, `usage_span`),
  retries (`attempt`), deduplication by event id and by content, idempotent replay, `started`,
  `final`, `partial` and `unknown` phases, conflicts kept visible until superseded.
- `budget_decision`: with complete totals, compare with the budget; with any open item, refuse to
  dispatch (the runner's `usage_policy: stop`, the Cycle 05 setting), unless an operator configures
  an explicit charge per open item.
- `orchestrator/runner.py` writes `started` before the agent starts, `final` from `modelUsage`,
  `partial` from the CLI's `usage` and the transcripts when the result is incomplete, `unknown`
  otherwise; the CLI's session id is assigned up front (`--session-id`), so the transcript is
  findable even if the process dies silently.
- `python3 -m orchestrator reconcile` closes open items from transcripts as lower bounds; it never
  writes an estimate.

## 6. Verification

| Test (all in `tests/test_usage_ledger.py` unless noted) | Result |
|---|---|
| new session (started, then final) | pass |
| resumed session: cumulative lineage reports counted once; per-run reports summed; a shrinking cumulative report is a conflict | pass |
| multiple subagents inside the parent's count, or added when the parent counts only itself | pass |
| nested subagents, and a separate benchmark process not inside the parent's count | pass |
| parallel appends from 4 threads and 3 processes: 175 invocations, nothing lost | pass |
| retry after a timeout: the timed-out attempt stays unknown, the retry counts | pass |
| duplicate delivery (same id three times, same content with a new id) | pass |
| crash during a write: a torn line is reported and the next append is not glued to it; a real SIGKILL mid-stream leaves at most one torn line and every earlier line intact | pass |
| tampered line fails its checksum | pass |
| missing final response; interrupted benchmark (5 started, 3 returned) | pass |
| cache tokens kept apart and added once; driver rows normalized; impossible rows refused | pass |
| `modelUsage` summed over models; stream results (last cumulative report wins, torn last line ignored) | pass |
| fail-closed budget: unknown usage never dispatches; only an explicit charge continues | pass |
| runner level (`tests/test_runner_v2.py` `FailClosedUsage`): a real watchdog-run agent whose result lacks `modelUsage` stops the run after one session (`usage_unknown`); a complete one lets it continue | pass |
| historical reconstruction (EXP-0050) reduced by the ledger's own code: 2,743,426,123 tokens, 201 invocations, complete | pass |

Full suite after these changes: 1,444 tests OK (skipped=1) at commit `cba8a18`.

## 7. Remaining limitations

- A killed session's transcripts are only a lower bound: a call cut off before its first line leaves
  no trace. The runner therefore keeps such a session open and stops dispatching; recovery depends
  on the agent's own log (it keeps writing it after a runner crash, which the real SIGKILL exercise
  confirmed) or on an operator's decision.
- The sources are the CLI's own accounting. No provider-side usage or billing record was available
  to check them against, so "provider-reported" here means "as the CLI logged the API's usage".
- The cost-state cross-check exists only for CLI 2.1.317 sessions.
- The benchmark rows' cache fields cannot be separated after the fact.

**Reviewer decision:** PENDING (independent review in the Cycle 05 runner sessions).
**Commit and push:** ledger code and tests in `cba8a18`, verified on `origin/dev/tbs-stabilization-cycle-05`;
EXP-0050 data and this report in the following commit.

---

## Addendum, 2026-11-06: independent review (added by runner session 3; the text above is unchanged)

**Reviewer decision (taskbook §14, field 9): FAIL.** A fresh Reviewer on a clean copy of `bf3ad7f`
(`research/review/c05/ledger/REVIEW.md`; summary `reports/INDEPENDENT_REVIEW_C05.md`). EXP-0050
reproduces byte for byte (L6 PASS), the ten required test cases exist and pass (L3 PASS), and 12 of
14 mutants are caught (L4 PASS). The FAIL rests on one high finding:

- **F4 (high).** A usage report that covers a whole lineage (`usage_span: lineage`) hides every other
  invocation of that lineage, including a resume still open and a resume's own later report
  (`orchestrator/usage_ledger.py:314-315`): the totals then say complete and dispatch is allowed.
  Session 3 reproduced it on its own copy (`research/experiments/C05/session03/verify_ledger_F4.out`)
  and found no caller that writes `usage_span="lineage"`, so this run and EXP-0050 are unaffected.
  Until it is fixed, the lineage form that §1 (line 21) and §5 (line 100) describe is not
  fail-closed, and §6's "resumed session ... pass" row (line 118) holds only for the cases its test
  covers. The ledger code is write-protected for this run: fix PENDING the founder
  (`research/proposals/runner_patches/README.md`).
- Also open: F5 (medium: the runner's `started` event and its no-result `unknown` path have no
  test), F1, F2, F3, F6, F7 (low); see the review.

**Correction to §1, lines 29 to 31 (ledger Reviewer finding F8; the sandbox Reviewer's F5 is a
mismatch of the same kind in `reports/RUNNER_RECOVERY_AUDIT.md` and the EXP-0051 record).**
The figures 196,410 (`modelUsage`), 152,124 (`usage`) and 56,901 (the SIGINT session) are not in the
file the text cites. The only committed `research/experiments/EXP-0051/sandbox_probe.json`, a later
run (06:13:46Z to 06:14:42Z), records 178,785, 133,206 and 58,201
(`research/experiments/C05/session03/record_figures_check.out`, printed by session 3). The equalities
the text draws hold in that run (`model_usage_equals_transcripts: True`; SIGINT `modelUsage` 58,201
equal to its transcripts' 58,201).

**Commit and push (field 10):** this report was committed in `a302fe6`, an ancestor of `bf3ad7f`,
which the runner verified on `origin/dev/tbs-stabilization-cycle-05` at 06:39:35Z
(`orchestrator/state/runner/runner.log`). This addendum is committed and pushed by the runner at the
end of session 3.
