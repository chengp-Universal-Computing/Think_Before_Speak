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

## Addendum, 2026-11-06: taskbook §14's ten fields (added by runner session 7; the text above is unchanged)

Where this report gives each field of taskbook §14 (lines 989 to 998). It gives two only in part
and lacks one; all three are completed below (A4). Session 7 printed every commit and hash given here
(`research/experiments/C05/session07/README.md`; the outputs are in that folder's
`addenda_facts.txt`).
- A fresh fact-check of this addendum's first text
  (`research/review/c05/session07-addenda-check/FINDINGS.md`) found no wrong fact. It asked for the
  completions marked A1, A3 to A7, A12 and A16.
- A check of that revision (`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`) found no
  wrong value. It asked for the changes marked B4 and B7 to B10 (the id lists here are B9's
  answer). Its B5, a sha256 for the session 7 record, is answered by
  `research/experiments/C05/session07/final_hashes.txt`, written last.
- A third check (`research/review/c05/session07-fixcheck2/FINDINGS.md`) found only low points;
  the changes marked C6 and C7 answer it here.

| Field | Where |
|---|---|
| 1. Original failure | §3 (lines 49 to 78), against the taskbook's reported shares (taskbook lines 247 to 258) |
| 2. Root cause | §4 (lines 80 to 93) |
| 3. Relevant source commit | **in part**: §4 names runner v1's code but no commit of it; lines 133 and 147 give the repair's commit, `cba8a18` (A5). Completed below |
| 4. Proposed change | §5 (lines 95 to 111) |
| 5. Verification commands | **in part**: §6 names the tests, but not the commands. Completed below |
| 6. Test inputs and hashes | **missing**. Completed below |
| 7. Observed results | §3 and §6; §1's empirical check of the source (lines 28 to 33), with the session 3 correction of its figures (lines 171 to 178) (A7) |
| 8. Remaining limitations | §7 (lines 135 to 144), and the session 3 addendum (F4, high; F5, medium) |
| 9. Reviewer decision | the session 3 addendum: **FAIL** (lines 154 to 169) |
| 10. GitHub commit and push status | lines 147 and 148, and the session 3 addendum (lines 180 to 183), whose own push was stated before it happened. Checked now (A3): `git log` gives `a302fe6` and `13062db` as this file's commits, and the runner's log has, at line 19, "[2026-11-06T07:45:34Z] pushed: session 3: remote dev/tbs-stabilization-cycle-05 = 13062db947 (verified)" |

**Field 3.**
- **The defect.** It is in runner v1 at `dde1634`, the taskbook's reported final commit. Each file
  is kept unchanged in `orchestrator/controls/runner_c04/`, with the same blob at both places
  (`git rev-parse`):
  - `orchestrator/agent.py` kept only the last result's `usage` (§4, root cause 1):
    `c84528c40e4ddec6d0fe009ef66fbf5758b957e0`.
  - `orchestrator/runner.py` appended a session's ledger row only after the session (control copy
    line 387; root cause 2), and its budget check read that ledger (line 214 reads it, line 292
    compares it with the budget; root cause 4; B10):
    `48334ab430480533f59798e2bfc54e1f05b2d95a` (A5).
  - `orchestrator/ledger.py`, the v1 ledger those lines use:
    `73d50e2a4247bf6e530a06d1d4be0d908583aba3` (A5).
- **The repair commit.** `cba8a18` ("Runner v2 and usage ledger v2: R1-R5, E6, E7, E9 repaired;
  fail-closed accounting; sandboxed agents"). Its review is **FAIL**: F4 is open, and its fix is
  PENDING the founder (the session 3 addendum; A6).
  - `cba8a18` is an ancestor of the remote-tracking ref `origin/dev/tbs-stabilization-cycle-05`
    (`2fa5041`). The runner verified `2fa5041` on the remote at 10:55:08Z
    (`orchestrator/state/runner/runner.log`, line 28).
  - Session 7 has no network, so it ran no `git ls-remote` of its own.

**Field 5.** The commands in `research/experiments/EXP-0050-usage-ledger-v2.md` (lines 18, 36 and 46):

```console
$ python3 -m unittest tests.test_usage_ledger
$ python3 -m research.experiments.exp_0050_reconcile --out research/experiments/EXP-0050
$ python3 -m orchestrator.usage_ledger totals research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl
```

The runner-level test of §6 (`tests/test_runner_v2.py`, `FailClosedUsage`) runs in the full suite,
`python3 -m unittest discover -s tests -t .`.

**Field 6.** sha256 at `2fa5041`, from `git show 2fa5041:<path> | shasum -a 256`.
`git diff --stat HEAD --` over the 22 paths of `addenda_facts.py` (both tables and `pool.json`)
printed nothing, so none of them differs in the working tree (A12, B4, C6; `addenda_facts.txt`).

| File | sha256 |
|---|---|
| `orchestrator/usage_ledger.py` | `cdf5b19835ec38996d290b44382e4ce64379d46b34e81b357dfc741aec93b821` |
| `orchestrator/usage_sources.py` | `96241614dd511b77b23bd1dfef117c3e10f7832770074a909b519b4134528a79` |
| `tests/test_usage_ledger.py` | `73a9157ddaa04b15bfddd3df45904785ee46e2873627bdb50bcf52ca8696b0f8` |
| `tests/test_runner_v2.py` | `6dfe6bb14187098237a16916682d5dc15c720270899e5a67be450c2725e73928` |
| `research/experiments/EXP-0050/reconciliation.json` | `5182948c98973eaf032cf06930aaf38a233b0e42ae76afb5252c2abde626909e` |
| `research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl` | `e0e27b5f44b8e685c68c863b7821e556d224654b4eb84e747e47ddcb2be6b15a` |
| `orchestrator/token_ledger/ledger.jsonl`, the reported side of §3 (last changed in `6b8690e`, an ancestor of `dde1634`) (A1) | `65d8c133adad92dc0794881b2ab9136924c51475c8892d6f81c64d744e4421ca` |
| `orchestrator/token_ledger/cost_state_audit.json` (A1). Not an input of the reconstruction, which does not read it: `exp_0050_reconcile.py` never names it. It is the earlier audit of sessions 1 to 64, which the EXP-0050 record (lines 59 and 60) says a rebuild reproduced (B8) | `5bc0f379e83930627715758925fb7af432aab84ac188a97a350867a40e010cd9` |
| `research/experiments/exp_0050_reconcile.py` (A1) | `da6b69aa60f6bcd0a7aa872aa3ef62152244a7a8e68bef08a66d7eb3012e6470` |
| `research/experiments/session_usage.py`, which it imports (A1) | `2c9bbb6318b81199145bd3f7826c2d0288b7a133b386856f132e3ff04ebfb280` |
| `research/experiments/call_costs.py` (A1; last changed in `b0d4cd6`, at 06:15:54Z, after EXP-0050 ran at 05:49:05Z) | `516ac8dc82e8c1501567e20f2673be65bae636c9117ceaeca6f90496470ed9a5` |
| `research/experiments/call_costs.py` as committed when EXP-0050 ran, at `cba8a18`, unchanged since `1581a0f`; the copy that actually ran is not recorded (B7, C7) | `94b3b9ecf8a099e726211730af52edc56e1157e3574f256f4fb556a7628be742` |

Two of the reconstruction's inputs are not in the repository: the 48-hour run's transcripts and its
session records (`orchestrator/state/sessions/`, which git ignores) (A1). EXP-0050's files record
their derived numbers and sha256 only (EXP-0050 record, lines 51 to 57; A16).
