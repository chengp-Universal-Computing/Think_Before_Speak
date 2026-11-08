# Independent review, topic g02 (Cycle 05.1): usage ledger, lineage-span accounting and missing-event handling

Reviewer: an independent Reviewer subagent, 2026-11-08, from 07:38Z to 08:11Z (`date -u` printed 2026-11-08T08:00:40Z mid-review). Commit under review: 7f431a2ca16a3592e3f88002544116c9503fcd7f. The brief names efdb2ce, but the G02 files are identical in both: `git diff --stat efdb2ce 7f431a2 -- orchestrator/usage_ledger.py orchestrator/usage_sources.py orchestrator/runner.py tests/test_c05_1_ledger.py` prints nothing. Base: 35a144bb1aaab0ef4ebf0d31982ef349c6ee803d.

## 1. Verdict

**FAIL** (narrow, fixable).

The five reported defects are repaired as they were reproduced, and every named repair is guarded by a test that fails when the repair is reverted (mutants G1, G2, G3, G4 and G5 were all KILLED). R1, R1b and R2 (F4), R3 (F3), F1, F2 and both F5 paths now behave as the earlier review asked. The designed case, a resume that reports its cumulative total, still counts once. Both committed usage ledgers total byte-identically at the base and at the commit.

Fail-closed still breaks for two ledger shapes, so the topic's fail-closed claim does not hold:

- **N1:** a cyclic `resume_of` passes the new single-linear-chain rule. A lineage report then hides an open resume or a partial again, with complete true and `may_dispatch` true. This is the F4 failure itself.
- **N2:** a lineage report is never checked against the runs it covers. A smaller cumulative report then hides a covered run's larger final or partial lower bound, again with complete true and `may_dispatch` true.

Impact today is nil. No code outside tests and review scripts writes `usage_span` or `resume_of`, and neither committed ledger has a lineage-span report. Both fixes are small: candidate fixes in a scratch copy make all six affected cases incomplete and keep 64 of 64 topic tests passing.

Full suite on the clone: 1674 tests in 727 s, one failure, which is the known and expected `tests.test_gates.GateTests.test_repo_manifest_matches_protected_files` (changed: gates/gates.py, gates/isolation.py); skipped 1. Nothing else fails.

## 2. Provenance

- `$TMPDIR` is /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/; all work is under `$TMPDIR/c051rev-g02/`.
- Brief: `shasum -a 256 research/review/c05_1/BRIEF_COMMON.md` printed e4bf9f06b881cf2c81ff5ade4e6dd5eea1b428cc9c5790ed97de16b625a86ea8, as given.
- Copies:
  - `git archive 7f431a2 | tar -x -C $TMPDIR/c051rev-g02/tree`
  - `git archive 35a144b | tar -x -C $TMPDIR/c051rev-g02/base`
  - `git clone -q --no-hardlinks /Users/user/Think_Before_Speak $TMPDIR/c051rev-g02/clone`, then `git -C clone checkout -q 7f431a2`.
- Check: `git -C clone rev-parse HEAD` printed 7f431a2ca16a3592e3f88002544116c9503fcd7f. The sha256 (first 16 hex) of the six files I rely on is identical in clone, tree and `git show 7f431a2:FILE`:

  | File | sha256 (first 16 hex) |
  |---|---|
  | orchestrator/usage_ledger.py | 8d8dc4122f8ce50a |
  | orchestrator/usage_sources.py | d4df96fe07a4aa28 |
  | orchestrator/runner.py | 779a03955eb41e9d |
  | tests/test_c05_1_ledger.py | 47e32d5c3fb82764 |
  | tests/test_usage_ledger.py | 73a9157ddaa04b15 |
  | tests/test_runner_v2.py | 6dfe6bb141870982 |

- `tests/test_usage_ledger.py`, `tests/test_runner_v2.py`, `tests/helpers.py` and `orchestrator/agent.py` are unchanged between 35a144b and 7f431a2, so no earlier assertion was weakened.
- Read in place, read-only: `orchestrator/state/runner/sessions/session_00NN.json` and `orchestrator/state/runner/agent/s00NN/stdout.jsonl` for Cycle 05 sessions 1 to 12. I printed only keys, numbers and one boolean (whether the result text has authentication words), never content.
- Mutants: one copy of the clone (with git history) per mutant, under `$TMPDIR/c051rev-g02/mut/`. Candidate fixes were made only in `$TMPDIR/c051rev-g02/fixcheck` and `fixcheck_clone`.
- I wrote nothing to /Users/user/Think_Before_Speak: no git writes, no runner, no `claude`, no network.
- Note for the caller: during the review the real repository moved to 126483ac72711a0ff842c606913e5dcb2a1a9b7c. That commit is a reproduction driver, negative controls, SIGKILL evidence and a pin proposal draft, and it touches no G02 file. The repository also shows uncommitted files from another context: `research/experiments/C05_1/reproduce.stdout` modified, and `reports/C05_1_REMEDIATION.md` and `research/experiments/C05_1/reproduce/` untracked, with mtimes 07:51Z.
  - They are not mine. They do not exist in my 7f431a2 copies, and the only tests that name the real path (`tests/test_usage_ledger.py:318`, `tests/test_session_usage.py:25`) only compute a path string.
  - The G08 and P02 reviewers' suites were running at the same time, in their own `$TMPDIR` directories.

## 3. Checks

| Id | What was checked | Command or file | Observed | Outcome |
|---|---|---|---|---|
| K1 | The new tests reproduce the defects at the base | base copy plus `tests/test_c05_1_ledger.py`; `python3 -B -m unittest -v tests.test_c05_1_ledger` | 12 run, 7 FAIL: R1, R1b, R2, the unordered-lineage conflict, F3, F1 and F2. The two F5 tests and the intended-case test pass at the base, as expected for missing tests. Same result as the committed record `research/experiments/C05_1/repro_base/ledger.out` | PASS |
| K2 | The topic modules at the commit | clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_ledger tests.test_usage_ledger tests.test_runner_v2` | Ran 64 tests in 39.2 s, OK, exit 0 | PASS |
| K3 | The earlier review's reproductions at the commit | `research/review/c05/ledger/repro_reduce.py` and `repro_f1.py`, copied with the tree path changed | R1: complete False, unknown s0002, may_dispatch False. R1b: 660, partial s0002. R2: 155, complete. R3: 1 conflict, may_dispatch False. F1, 41 s of API time: complete False. Live sessions 1 and 2: still complete zeros | PASS |
| K4 | Q1: adversarial ledgers, compared with hand totals | `scripts/probe_lineage.py`, 47 ledgers written through UsageLedger (46 with a hand total, 1 control) | Commit: 38 MATCH, 8 DIFF (base: 28 MATCH, 18 DIFF). Repaired: A3, A4, A14, A15, A17, A19, B4, B5, B9, D4, D7. Still fail-open under the stop policy: A16 and A18 (cycle hides an open and a partial run) and A12 (a partial hidden). A10, A11 and A22 are under-counted with complete True. A12b under-counts used_known under the charge policy. C2 is a permanent conflict | FAIL (N1, N2) |
| K5 | Q2: the designed case counts once; nothing counted twice | same probe; `test_resumed_session_reports_its_lineage_once` | Exact once: A1, A2 (reversed file order), A2b, A5 (growing 110, 330, 600 gives 600), A7 (equal), A9, B1, B2, B3, B10. Double counts appear only together with a conflict, so the totals are incomplete and the over-count is conservative: A6 930, A8 500, A20 660. Wrongly dropped: A10, A11, A12, A16, A18, A22 | PASS for the designed case; FAIL for drops (N1, N2) |
| K6 | Q3: committed ledgers, base against commit | `python3 -B -m orchestrator.usage_ledger totals FILE`, from base and from tree | `usage-run-28617b6b.jsonl`: 545,531,900 tokens, 12 invocations, complete, exit 0 on both, identical output. `EXP-0050/usage-run-976d7098.reconstructed.jsonl`: 2,743,426,123 tokens, 201 invocations, complete, identical. Neither has a lineage-span report, a `resume_of` or a lineage with two invocations, so real data never exercises the repaired code | PASS (no difference) |
| K7 | Q4: empty `modelUsage` at the source | `usage_from_results` probes | Duration 0 (or 0.0) gives a complete zero. Duration 41000, missing, or the string "0" give incomplete. Contradictory inputs are accepted as zero (N8) | PASS for the rule as specified |
| K8 | Q4 at the runner, real subprocess agent | `scripts/probe_runner_empty_mu.py` | See the Q4 rows below the table | PASS (N7 UNKNOWN) |
| K9 | Q5: `started` before the agent; the prompt excludes only the current session | `scripts/probe_runner_started.py` (real path); `runner.py:832-834` before `:844-848`; tests `test_the_started_event_is_on_disk_while_the_agent_runs`, `test_the_prompt_does_not_count_its_own_session_as_open` | While running, each agent found its own `started` line on disk: True, True. The prompts showed `0` and then `100`, which includes session 1 and excludes the current session. At the base the prompts were `0 (a lower bound: 1 open item(s))` and `100 (a lower bound: 1 open item(s))` | PASS |
| K10 | The wider window before `started` (build_prompt raises) | `scripts/probe_prompt_raises.py` | Commit: the run ends `usage_unknown`, with 0 agent calls and one `unknown` item (no `started` line). The base ends the same way, but with a `started` line. No fail-open | PASS |
| K11 | Q6: mutants | `scripts/mutants.py` | 9 KILLED, 2 SURVIVED (G1c, G4b); table below | PASS for the five named repairs; test gaps N3, N4 |
| K12 | Does the runner's own crash re-collect create an F3 conflict? | `agent.py:135-166` (`collect`); `run_session` ends with `collect(log, ...)`; `_recover_inflight` uses `collect(Path(log), ..., interrupted=True)` | Both parse the same `stdout.jsonl`, so `usage`, `usage_scope`, `source` and cost repeat. `at` and `notes` are not content, so a repeat is a plain duplicate | PASS |
| K13 | Full suite | clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .` | Ran 1674 tests in 726.963s, FAILED (failures=1, skipped=1), exit 1. The one failure is the known `test_repo_manifest_matches_protected_files` (changed: gates/gates.py, gates/isolation.py) | PASS (only the known failure) |
| K14 | Candidate fixes for N1 and N2 (scratch only) | `scripts/apply_fixcheck.py`, then the probe and the three modules | Probe: 44 MATCH, 2 DIFF. A10, A11, A12, A16, A18 and A22 now come out incomplete; A12b is flagged; C2 is separate. Three modules: Ran 64, OK | INFO |

Q4 at the runner (K8), one session per fake CLI result:

| Fake CLI result | Recorded | Run outcome |
|---|---|---|
| Authentication failure, duration 0 | `final` 0 | `paused` at the iteration cap, so the run goes on |
| Empty `modelUsage` with duration 41000 | `partial` 0 | stops: `usage_unknown` |
| Usage-limit refusal, duration 0 | `final` 0; usage_limited True | `paused`: it backs off and goes on |
| Usage-limit refusal, duration 350 | `partial` 0 | stops: `usage_unknown`, not a backoff |
| No `duration_api_ms` | `partial` | stops |
| Duration 0, but `usage` 520 and cost 0.05 | `final` 0 | goes on (N8) |

At the base, all six were `final` 0 and the run went on. In the real data, Cycle 05 sessions 1 and 2 (terminal_reason `api_error`, authentication wording) report `duration_api_ms` 0 and an empty `modelUsage`, so they stay complete zeros. Sessions 3 to 12 have a non-empty `modelUsage`.

Mutant table (K11; three modules, 64 tests each, run in clone copies):

| Mutant | Change | Result |
|---|---|---|
| G1 | coverage of every other lineage member, with roots = all members (full revert of predecessor-only coverage) | KILLED (R1, R1b, R2 tests) |
| G1b | coverage reverted, roots kept | KILLED (same 3) |
| G1c | roots reverted to every member, coverage kept | **SURVIVED** |
| G2 | the linear-chain conflict removed | KILLED (unordered-lineage test) |
| G3 | the id-content conflict removed | KILLED (F3 test) |
| G4 | the duration rule removed | KILLED (F1 test) |
| G4b | a missing `duration_api_ms` counts as no API time | **SURVIVED** |
| G5 | `started` appended before `build_prompt` (the base order) | KILLED (F2 prompt test) |
| G5b | `started` removed | KILLED (started-on-disk test) |
| G5c | `started` appended after the agent returns | KILLED (started-on-disk test) |
| G6 | the earlier "later cumulative report is smaller" check removed | KILLED (`test_a_shrinking_cumulative_lineage_is_a_conflict`) |

Q1 in one sentence: under the configured stop policy, `budget_decision` gave `may_dispatch` True while an invocation was open or partial in A12, A16 and A18, and in A10, A11 and A22 while known usage was dropped.

By design, and not counted as findings:

- A13: an earlier run that never closed is covered by its resume's lineage report.
- B8: an open in-process child is covered by a parent's `self_and_children` report.

Both rest on the declared semantics of the field. No producer exists to test them against the CLI, and `usage_sources.py` says `modelUsage` is cumulative "for the process", which a resume is not.

## 4. Findings

**N1 (medium). A cyclic `resume_of` passes the single-linear-chain rule, so a lineage report hides open and partial runs (F4 again).**

- Cause: `orchestrator/usage_ledger.py:376-378`. `_is_linear` checks only consecutive pairs. `_chain_order` (`:381-393`) cuts a cycle at the first member it visits (`parent in seen` at `:389`), so the chain is a rotation of the cycle and every consecutive pair matches. The claim "a lineage with a lineage-span report but no single linear chain is a conflict" is therefore false for cycles. The result also depends on file order: A17, the same cycle in reverse order, stays incomplete.
- Reproduction (`scripts/probe_lineage.py`):
  - A16: s1 is `final` 110 with `usage_span` lineage and `resume_of` s2; s2 is `started` with `resume_of` s1. The probe printed `got total=110 complete=True open=0 unknown=[] ... stop.may_dispatch=True`.
  - A18: a 3-cycle with s2 open and s3 partial 5000 printed `got total=110 complete=True open=0 ... stop.may_dispatch=True`.
  - A22: s2 is a per-run final 45, and whether it comes before or after s1 is unknown; the probe printed `total=110 complete=True`.
- Fix: also require that the chain's first member does not resume a member of the lineage, i.e. `return meta[chain[0]].get("resume_of") not in set(chain) and all(...)`, and add A16 and A18 as tests. Checked in scratch: A16, A18 and A22 become incomplete, and 64 of 64 tests pass.

**N2 (medium). A lineage report is never checked against the runs it covers, so a smaller cumulative report hides a larger final or partial.**

- Cause: `usage_ledger.py:322-330`. The only consistency check (`:323-326`) compares lineage-span reports with each other. `covered.update(before)` (`:330`) then covers per-run finals and partials of any size.
- Reproduction:
  - A12: s1 is a `partial` lower bound of 1000, and s2 resumes it with a lineage `final` of 500. The probe printed `got total=500 complete=True open=0 ... stop.may_dispatch=True`, so s1's open state and its 1000 vanish.
  - A11: s1 is a per-run final of 1000; the probe printed `total=500 complete=True`.
  - A10: lineage 110, then per-run 45, then lineage 120; the probe printed `total=120 complete=True`, although the covered runs add up to 155.
  - A12b, under the charge policy: `used_known` is 50 while a final of 1000 is known.
- Status: this was already so at the base, and the change leaves it open. The earlier review's F4 fix proposal said "flag a lineage that mixes lineage and invocation spans as a conflict", which would have caught it. The change instead allows mixed spans (its R2 and intended-case tests) without a bound.
- Fix: compute the lower bound the covered runs imply in the representative's scope: the last earlier lineage report, plus the per-run reports after it (or their sum when there is none). Record a conflict when the representative is smaller in any field. Checked in scratch: A10, A11 and A12 become incomplete, A12b is flagged, and 64 of 64 tests pass.

**N3 (low). The roots half of the F4 repair has no test.**

- Mutant G1c (`roots.extend(invs)`) survives all three modules.
- Its effect, shown by `scripts/probe_g1c.py`, with s1 a lineage `self_and_children` 1000 and s2 a later per-run `self` report of 400:
  - B11: s2 has an in-process child c2 of 100. The commit printed `total=1500 complete=True`; G1c printed `total=1400 complete=True`.
  - B12: c2 is still open. The commit printed `complete=False unknown=['c2']`; G1c printed `complete=True may_dispatch=True`.
- The commit's code is right; only the test is missing.
- Fix: add B11 and B12 as tests.

**N4 (low). A missing `duration_api_ms` is untested.**

- The commit treats a missing duration as API time unknown, which gives `partial` and a stop. That is conservative, but mutant G4b (treat it as zero) survives.
- Fix: a test with `modelUsage` {} and no `duration_api_ms`.

**N5 (low). An F3 conflict can never be cleared, and its reason text says otherwise.**

- Cause: `usage_ledger.py:258-264` appends the conflict during deduplication, independently of `supersedes` (`:282-283`). `reconcile` (`runner.py:1476-1496`) handles only unknown and partial items. The reason reads "the first is kept until a superseding event resolves it".
- Reproduction, C2: two contents under `s1/final`, then a superseding final. The probe printed `got total=990 complete=False open=1 ... conflicts=['event id s1/final was recorded twice with different content; ...']`. At the base, the same ledger was complete.
- Consequence: fail-closed holds, but such a run stays at `usage_unknown` until someone edits an append-only ledger. The runner's own crash re-collect cannot cause it (K12).
- Fix: either drop the conflict once a live event of that invocation supersedes the repeated id, or reword the reason and document how an operator resolves it.

**N6 (low). The F3 rule depends on order.**

- Cause: an id first seen on a content duplicate is never registered (`usage_ledger.py:265-267`).
- Reproduction (`out/probe_f3_gap.txt`):
  - Ledger: partial A; partial B, the same content as A; then final B with 990.
  - Printed `total 990 complete True conflicts []`.
  - Control, with B registered first: `complete False conflicts 1`.
- Nothing is lost, but "one event id with two contents is a conflict" is not applied uniformly.
- Fix: `seen_ids.setdefault(ev["event_id"], content)` in the content-duplicate branch.

**N7 (low; impact UNKNOWN). A usage-limit refusal that reports API time now stops the run instead of backing off.**

- Reproduction (K8): the `limit_api` result printed `outcome=usage_unknown sessions=1 usage_limited=[True]`, with a `partial` 0. `limit_zero` printed `outcome=paused`.
- Unknown: whether real refusals report a non-zero `duration_api_ms`. No usage-limit result object is in the repository; the two real API-error results (authentication) report 0.
- `reconcile` can only add another `partial`, so such a stop needs the operator.
- Fix: none, if refusals report 0. Otherwise the founder decides whether a usage-limited result with an empty `modelUsage` and no transcript tokens may be a complete zero.

**N8 (low). The empty-`modelUsage` rule looks at `duration_api_ms` only.**

- Cause: `usage_sources.py:105` reads only the last result.
- Reproduction (`out/probe_sources_extra.txt`):
  - An earlier result had a real `modelUsage` of 1000, and the last has {} with duration 0. Printed `complete=True total=0`.
  - Duration 0, but the legacy `usage` shows 520 and the cost is 0.05. Printed `complete=True total=0`.
- These inputs are contradictory, since both fields are documented as cumulative.
- Fix: treat {} as zero only when `usage`, `total_cost_usd` and every earlier result's `modelUsage` are zero too.

**N9 (low). Stale or misleading text.**

- `usage_ledger.py:305`: "a lineage-span report covers every invocation of its lineage".
- The docstring at `:31-32`: "results of one lineage are never summed". This contradicts R2: 110 + 45 = 155.
- `runner.py:927` writes the reason "no complete result (no modelUsage)", and `:917` the source `cli_result.modelUsage`, for the empty-`modelUsage` case. There the `modelUsage` was present, and the bound comes from the legacy `usage` field.
- Fix: update the texts.

## 5. Commands run (exit codes)

| Command | Exit |
|---|---|
| `shasum -a 256 research/review/c05_1/BRIEF_COMMON.md` | 0 |
| `git archive 7f431a2 / 35a144b`, piped to `tar -x` (tree, base); `git clone -q --no-hardlinks`; `git -C clone checkout -q 7f431a2`; `git -C clone rev-parse HEAD` | 0 |
| `git diff --stat` and `git diff 35a144b 7f431a2` (G02 files); `git diff --stat efdb2ce 7f431a2`; `git log`; `git show --stat 126483a` (real repo, read-only) | 0 |
| `shasum -a 256` of 6 files in clone, tree and `git show 7f431a2:FILE` | 0 |
| clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_ledger tests.test_usage_ledger tests.test_runner_v2` | 0 (64 OK) |
| base plus new test: `python3 -B -m unittest -v tests.test_c05_1_ledger` | 1 (7 of 12 FAIL, expected) |
| `repro_reduce.py`, `repro_f1.py` (copies pointed at my tree) | 0, 0 |
| `probe_lineage.py` on tree, on base, on fixcheck | 0, 0, 0 |
| grep for producers of `usage_span`, `resume_of`, `supersedes` outside tests | 0 (none) |
| read-only summaries of the Cycle 05 session records and result objects (keys and numbers only) | 0 |
| `probe_runner_empty_mu.py` on tree and base | 0, 0 |
| `python3 -B -m orchestrator.usage_ledger totals` on 2 ledgers, from base and tree | 0 (x4), identical output |
| `probe_runner_started.py` and `probe_prompt_raises.py` on tree and base | 0 (x4) |
| F3-gap probe; `usage_sources` extra probe; `probe_g1c.py` on tree and G1c | 0 |
| `mutants.py` (11 mutants, 3 modules each) | 0 (9 KILLED, 2 SURVIVED) |
| `apply_fixcheck.py`; three modules on `fixcheck_clone` | 0; 0 (64 OK) |
| clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .` | 1 (1674 run; the 1 known failure; 1 skipped) |
| one shell separator line rejected by zsh (an equals-sign word), no effect | 1 |

Scripts are in `$TMPDIR/c051rev-g02/scripts/` and outputs in `$TMPDIR/c051rev-g02/out/`.
