# Round 2 re-check, topic g02 (Cycle 05.1): commit 3cdbf34

Reviewer: the same independent Reviewer context as round 1, 2026-11-08, from 09:03Z to 09:29Z.

- Commit under review: 3cdbf34f4dab48ce928b96257902cd3ddac5aad5 (branch dev/tbs-remediation-c05-1).
- The Developer's answer to my round-1 review is ab50ca0. That is the only commit that changes the ledger logic (`orchestrator/usage_ledger.py`, `orchestrator/usage_sources.py`) and `tests/test_c05_1_ledger.py`.
- The runner also changes in 94ecaf0, 000e7a4 and 3cdbf34.

## 1. Verdict

**PASS** (low findings remain).

Under the configured stop policy, none of my ledgers makes `budget_decision` dispatch while an invocation is open, partial, conflicting or corrupt, and none drops known usage while the totals read complete:

- **N1 and N2 are fixed.** A10, A11, A12, A16, A18 and A22 are now incomplete.
- **Other findings:** N3, N4, N5, N6, N8 and N9 are fixed; N7 is left for the founder.
- **Mutants:** 24 of 26 KILLED, including every round-1 repair and every new rule.
- **Real data:** both committed ledgers total identically, and the real Cycle 05 results are unchanged.
- **Runner records:** the "runner records" commit at a stop changes nothing the ledger counts.

All open findings are low:

- **N12:** N2's charge-policy sub-case remains. It is not reachable as configured.
- **N10, N11:** two test gaps. Each surviving mutant would reopen a fail-open path.
- **N13:** robustness and two residual signals in the empty-`modelUsage` rule.

B3 and B10 are now conflicts, which is conservative and by design (P2 shows why).

Full suite on the 3cdbf34 clone: 1729 tests in 552 s, one failure, which is the known and expected `test_repo_manifest_matches_protected_files` (changed: gates/gates.py, gates/isolation.py); skipped 1. Nothing else fails.

## 2. Provenance

- Copies:
  - `git archive 3cdbf34 | tar -x -C $TMPDIR/c051rev-g02/r2/tree`
  - `git clone -q --no-hardlinks /Users/user/Think_Before_Speak $TMPDIR/c051rev-g02/r2/clone`, then `git -C r2/clone checkout -q 3cdbf34`.
- `$TMPDIR` is /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/.
- Check: `git -C r2/clone rev-parse HEAD` printed 3cdbf34f4dab48ce928b96257902cd3ddac5aad5. The sha256 (first 16 hex) is identical in clone, tree and `git show 3cdbf34:FILE`:

  | File | sha256 (first 16 hex) |
  |---|---|
  | orchestrator/usage_ledger.py | c6db083fd89a5869 |
  | orchestrator/usage_sources.py | 7676f00b9073abfa |
  | orchestrator/runner.py | 8b170c3ecbc1f19e |
  | orchestrator/gitops.py | f26a2defb8edf3b1 |
  | orchestrator/agent.py | abe3160c7da1345a |
  | tests/test_c05_1_ledger.py | 44f690bc966e7891 |
  | tests/test_usage_ledger.py | 73a9157ddaa04b15 |
  | tests/test_runner_v2.py | 6dfe6bb141870982 |

  `tests/test_usage_ledger.py` and `tests/test_runner_v2.py` hash the same as at 7f431a2, so no earlier test was weakened.
- `git diff --name-only C~1 C`, per commit from 126483a to 3cdbf34, over the G02 files: the ledger files change only in ab50ca0.
- `research/review/c05_1/g02/REVIEW.md` at 3cdbf34 is byte-identical to my round-1 report (`diff` printed nothing, exit 0).
- Read in place, read-only, numbers only: `orchestrator/state/runner/agent/s00NN/stdout.jsonl` for Cycle 05 sessions 1 to 12.
- I wrote nothing to /Users/user/Think_Before_Speak.

## 3. Status of N1 to N9

| Id | Status | Evidence |
|---|---|---|
| N1 cyclic `resume_of` | FIXED | `usage_ledger.py:387-392`: `_is_linear` refuses a chain whose first member resumes a member. A16, A17, A18, A19 and A22 are incomplete with the order conflict. Tests `test_a16_a_two_run_cycle_is_not_a_line` and `test_a18_...`. Mutant N_cycle_check_off KILLED (by test_a16; A18 is also caught by the bound rule). The check is complete: with one `resume_of` per invocation, a chain that passes both checks is a path whose head's parent lies outside the lineage, so no member can be on a cycle |
| N2 undersized cumulative report | PARTIAL | FIXED under the stop policy, which is the configured one. `_lineage_bound_problem` (`:395-415`, called at `:338`): A10, A11 and A12 are incomplete, and P4 shows the check is field-wise. Mutants N_bound_off, N_bound_rep_unchecked, N_bound_no_run_sum, N_bound_no_reset, N_bound_skips_partials and N_scope_mix_off are all KILLED. N_bound_totals_only SURVIVED (N10). The charge-policy sub-case (A12b) remains (N12) |
| N3 roots half untested | FIXED | `test_b11_...` and `test_b12_...`. Mutant G1c is now KILLED (it SURVIVED in round 1) |
| N4 missing duration untested | FIXED | `test_a_missing_duration_is_not_a_zero`. Mutant G4b is now KILLED |
| N5 id conflict could not be cleared | FIXED | `:280-281`. C2 is now complete 990 after a superseding event. The resolution is scoped to the dropped event's own invocation; see the scoping rows below the table. Mutant N_supersede_never KILLED; N_supersede_any_invocation SURVIVED (N11) |
| N6 order-dependent id rule | FIXED | `:272` registers a content duplicate's id. Test `test_an_id_first_seen_on_a_content_duplicate_is_still_checked`. Mutant N_dup_register_off KILLED |
| N7 usage-limit refusal with API time stops the run | LEFT FOR THE FOUNDER | Unchanged at the runner: `limit_api` is recorded as `partial` 0 and the run stops (`usage_unknown`); `limit_zero` is recorded as `final` 0 and the run backs off |
| N8 one signal only | FIXED (as proposed) | `usage_sources.py:105-120`. At the runner, `zero_but_usage` is now a `partial` 520 with the note "signals: usage, cost", and the run stops. Each signal's mutant is KILLED (N_sig_duration_off, N_sig_usage_off, N_sig_cost_off, N_sig_earlier_off). The real Cycle 05 results are unchanged: s0001 and s0002 are complete zeros, and s0003 to s0012 are complete with totals equal to the committed finals (12 of 12). Residuals in N13 |
| N9 stale texts | FIXED | Docstring `usage_ledger.py:29-35`; comment `:313`; `runner.py:966` source and `:976-977` reason. At the runner, an `api_time` partial now reads source `cli_result.usage`, with the reason "no complete usage report (no modelUsage, or an empty one that cannot be a zero)" |

Supersede scoping for N5, from `scripts/probe_r2_rules.py`:

| Case | Result |
|---|---|
| P3b: another invocation supersedes the id | the conflict stays |
| P3c: the dropped event's own invocation supersedes it | resolved, with its new report counted: total 1001, complete |
| P3d: resolved by a `started` event | the invocation is open, so the totals are incomplete |

## 4. Checks

| Id | What was checked | Command or file | Observed | Outcome |
|---|---|---|---|---|
| R1 | Topic modules at 3cdbf34 | r2/clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_ledger tests.test_usage_ledger tests.test_runner_v2` | Ran 79 tests in 48.4 s, OK | PASS |
| R2 | Item 3: all 47 ledgers | `probe_lineage.py r2/tree` | 43 MATCH, 3 DIFF (A12b, B3, B10). Against 7f431a2: A10, A11, A12, A16, A18, A22 and C2 went from DIFF to MATCH; B3 and B10 went from MATCH to DIFF; nothing else changed | PASS (see R3 and N12) |
| R3 | Item 4: does the bound rule make a legitimate ledger incomplete? | same probe; `probe_r2_rules.py` (P2) | The designed case and all round-1 MATCH cases from A1 to B10 still match, with the same totals: A1, A2, A2b, A3 to A9, A13 to A15, A17, A19 to A21, B1, B2, B4 to B9. B3 and B10 are now conflicts: a `self` lineage report covering a `self_and_children` run. The ledger cannot tell whether that run's subagents all have their own events. P2 (s1 `self_and_children` 700, 200 of it subagents with no events; s2 lineage `self` 1000) was complete 1000 at 7f431a2, silently dropping 200; at 3cdbf34 it is a conflict | PASS (conservative by design) |
| R4 | Item 4: committed ledgers | `python3 -B -m orchestrator.usage_ledger totals FILE`, from base and from r2/tree | `usage-run-28617b6b.jsonl`: identical bytes (abc7ec301c8398c5) and identical output, 545,531,900, complete. The EXP-0050 reconstruction: identical (e0e27b5f44b8e685), 2,743,426,123, complete. Exit 0 on all four runs | PASS |
| R5 | Item 3: mutants | `scripts/mutants_r2.py` (26 mutants, three modules) | 24 KILLED, 2 SURVIVED: N_bound_totals_only and N_supersede_any_invocation | PASS for the repairs; test gaps N10, N11 |
| R6 | Item 5: the "runner records" commit at a stop | `scripts/probe_runner_records.py` (real subprocess agent that prints nothing, so the run stops `usage_unknown`; `_commit_runner_records` wrapped to take snapshots) | See R6 below the table | PASS |
| R7 | Item 5: code | `runner.py:678-692` (`_commit_runner_records`, called first in `_deliver`); `gitops.py:212-219` (`commit_paths`: a mixed `git reset -q` of the index, then stage and commit) | No write to the ledger file, no event appended. It runs after the stop decision in every caller. A `GitError` is recorded as `runner_records_failed` | PASS |
| R8 | Recovery paths in 3cdbf34 | `runner.py:1055-1108` | No new usage-event kind. An unidentified agent raises `RunnerError` (never caught by `_guard`) and leaves the `started` line open. Every other path goes through `collect` and `_usage_event` as before | PASS |
| R9 | Q5 again (real path) | `probe_runner_started.py` on r2/tree | The `started` line was on disk while each agent ran (True, True); the prompts showed `0` and then `100`. Mutants G5, G5b and G5c KILLED | PASS |
| K13b | Full suite | r2/clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .` | Ran 1729 tests in 551.732s, FAILED (failures=1, skipped=1), exit 1. The one failure is the known `test_repo_manifest_matches_protected_files` | PASS (only the known failure) |

R6, the "runner records" commit, in two cases:

- Without and with a torn last line, the working-tree ledger had the same sha256 and the same totals before and after the commit (ffa844bb20be0c18; 73558017d3abbc93 with the torn line, still reported as corrupt).
- The commit is titled `Cycle 1 runner records: usage ledger rows (usage_unknown); no session work`. It holds only `orchestrator/token_ledger/ledger.jsonl` and `usage-run-*.jsonl`, and its usage-ledger blob equals the working-tree file.
- A second runner started on the same repository stopped with `usage_unknown`. It dispatched no session (still 1), and its totals were unchanged (s0001 still unknown).

## 5. Findings (round 2)

**N10 (low). The field-wise bound has no test.**

- Mutant N_bound_totals_only (compare totals instead of each field) survives the three modules.
- Its effect on P4 (per-run 100 in and 50 out; then lineage 200 in and 10 out): `total=210 complete=True ... stop.may_dispatch=True`. At 3cdbf34 the same ledger is a conflict, because output tokens are short by 40.
- Fix: add P4 as a test.

**N11 (low). Supersede scoping has no test.**

- Mutant N_supersede_any_invocation (any invocation's superseding event resolves an id conflict) survives.
- Its effect on P3b: s1 and s2 share event id X, so s2's 990 is dropped, and s1 then supersedes X. The mutant printed `total=11 complete=True ... stop.may_dispatch=True`. At 3cdbf34 the conflict stays.
- Fix: add P3b as a test.

**N12 (low). N2's charge-policy sub-case: after a bound conflict, `used_known` still drops what the covered runs report.**

- Cause: `usage_ledger.py:338-341` records the conflict and then still runs `covered.update(before)`.
- Reproduction (`scripts/probe_r2_rules.py`, charge 10 per open item, budget 800):
  - P1a: s1 is a `partial` 1000 and s2 a lineage `final` 500. Printed `used_known=500 charged=510 may_dispatch=True`.
  - P1b (A12b): printed `used_known=50 charged=70 may_dispatch=True`.
  - Control, s1 alone: `used_known=1000 charged=1010 may_dispatch=False`.
- Not reachable as configured: `config.cycle05.json` has `usage_policy` stop with charge 0, and `config.json` uses the default, stop.
- Fix: on a bound problem, do not cover `before` (as the non-linear case already does), so the known figure over-counts instead.

**N13 (low). Two residuals in the empty-`modelUsage` rule.**

- (a) A non-numeric legacy usage value now raises.
  - Cause: `usage_sources.py:112` calls `int(legacy.get(k) or 0)`.
  - Reproduction: P5b printed `raised ValueError: invalid literal for int() with base 10: 'x'`. At the runner (fake CLI `malformed_usage`): `runner_error events: 3`, `status=stopped_error`, s0001 left unknown.
  - This is fail-closed, but the session's usage is never recorded and recovery repeats the crash. `agent.collect` already filters such values (`agent.py:149`). At 7f431a2 the same input was a complete zero.
  - Fix: use the same numeric filter, and count a non-numeric value as a sign that a call may have been made.
- (b) Earlier results' legacy usage and cost are not signals.
  - Reproduction: P5a (an earlier result with legacy usage 500 and cost 0.5; the last result {} with everything zero) gives `complete=True total=0`.
  - The input is contradictory, since cost and API time are cumulative.
  - Fix: also require every earlier result's legacy usage and cost to be zero.

## 6. Commands run (exit codes)

| Command | Exit |
|---|---|
| `git cat-file -t 3cdbf34...`; `git archive 3cdbf34`, piped to `tar -x`; `git clone -q --no-hardlinks`; `git -C r2/clone checkout -q 3cdbf34`; `rev-parse`; `git log --oneline 7f431a2..3cdbf34` | 0 |
| `shasum -a 256` of 8 files (clone, tree, `git show`); `git diff --name-only` per commit; `git diff 7f431a2 3cdbf34` (ledger, sources, runner) | 0 |
| `diff` of the saved REVIEW.md against my report | 0 (identical) |
| r2/clone: three topic modules | 0 (79 OK) |
| `probe_lineage.py r2/tree` | 0 (43 MATCH, 3 DIFF) |
| `mutants_r2.py --check`; `mutants_r2.py` | 0; 0 (24 KILLED, 2 SURVIVED) |
| totals of 2 ledgers, from base and r2/tree | 0 (x4), identical |
| real results through `usage_from_results` (read-only) | 0 |
| `probe_r2_rules.py` on 7f431a2 and 3cdbf34; the same on two mutant copies | 0 |
| `probe_runner_empty_mu_r2.py` (7 modes) on r2/tree | 0 |
| `probe_runner_records.py` (first run: a path error in my probe, exit 1; fixed and rerun) | 1, then 0 |
| `probe_runner_started.py` on r2/tree | 0 |
| r2/clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .` | 1 (1729 run; the 1 known failure; 1 skipped) |

Round-2 scripts are in `$TMPDIR/c051rev-g02/r2/scripts/` and outputs in `$TMPDIR/c051rev-g02/r2/out/`.
