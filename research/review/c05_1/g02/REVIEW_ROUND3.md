# Round 3 re-check, topic g02 (Cycle 05.1): commit 99f5ae1

Reviewer: the same independent Reviewer context, 2026-11-08, from 10:17Z to 10:22Z.

- Commit under review: 99f5ae12c3abbbac98af34a52f05cb5354f14219.
- The answer to round 2 is 7c73d7a. That is the only commit since 3cdbf34 that changes `orchestrator/usage_ledger.py`, `orchestrator/usage_sources.py` or `tests/test_c05_1_ledger.py`.
- The runner changes since 3cdbf34 (5b58bf1, b2cc3b8, edc3d38) touch no usage event and not the budget decision. They add a guarded first recovery, a fresh window-end check, and `head_before` moved past the records commit. An in-flight session's open `started` line still blocks dispatch through the ledger.

## Verdict for G02 as a whole

**PASS.**

Every reproduction is repaired and guarded by a test that kills its revert. This covers the original F1 to F5 and my round 1 and round 2 findings N1 to N6 and N8 to N13. Across three rounds, 42 mutants were run, and every mutant of a protection that is in place now is KILLED.

Under the configured stop policy, none of my 47 adversarial ledgers lets `budget_decision` dispatch while an invocation is open, partial, conflicting or corrupt, or drops known usage while the totals read complete. Under the charge policy, a bound conflict now over-counts instead of under-counting.

The designed case, a resume reporting its cumulative total, counts once. Both committed ledgers and all 12 real Cycle 05 results are unchanged.

What stays open:

- **N7**, a usage-limit refusal that reports API time stops the run instead of backing off, is the founder's decision.
- **Two accepted, conservative limits:** B3 and B10 (a `self` lineage report covering a `self_and_children` run) are conflicts by design, and so are later cumulative reports from other producers.
- **Unproven in production:** no producer writes `usage_span` or `resume_of` yet, so the lineage rules are proven only on constructed ledgers.

## Provenance

- Copies:
  - `git archive 99f5ae1 | tar -x -C $TMPDIR/c051rev-g02/r3/tree`
  - `git clone -q --no-hardlinks /Users/user/Think_Before_Speak $TMPDIR/c051rev-g02/r3/clone`, then `git checkout -q 99f5ae1`.
- `rev-parse HEAD` printed 99f5ae12c3abbbac98af34a52f05cb5354f14219.
- The sha256 (first 16 hex) is identical in clone, tree and `git show 99f5ae1:FILE`:

  | File | sha256 (first 16 hex) |
  |---|---|
  | usage_ledger.py | b9627e40850ef592 |
  | usage_sources.py | 2fc6ba9c1b2ebe7a |
  | runner.py | 22315fef1e455e10 |
  | tests/test_c05_1_ledger.py | 8c5c2bccf7d08d3b |

  `tests/test_usage_ledger.py` (73a9157ddaa04b15) and `tests/test_runner_v2.py` (6dfe6bb141870982) are unchanged since 7f431a2.
- `research/review/c05_1/g02/REVIEW_ROUND2.md` is byte-identical to my round-2 report (`diff` exit 0).
- I wrote nothing to /Users/user/Think_Before_Speak.

## Status of N10 to N13

| Id | Status | Evidence |
|---|---|---|
| N10 field-wise bound untested | FIXED | New test `test_p4_the_bound_is_checked_field_by_field`; mutant N_bound_totals_only KILLED by it. P4 is a conflict (over-count 360) |
| N11 supersede scoping untested | FIXED | New test `test_p3b_another_invocation_cannot_resolve_an_id_conflict`; mutant N_supersede_any_invocation KILLED by it. P3b keeps its conflict; P3c (the dropped event's own invocation) still resolves it, total 1001, complete |
| N12 charge-policy under-count | FIXED | `usage_ledger.py:339-342`: a bound problem records the conflict and `continue`s, covering nothing. P1a, charge 10 and budget 800: `used_known=1500 charged=1520 may_dispatch=False` (was 500 / 510 / True). P1b: `used_known=1050 may_dispatch=False` (was 50 / True). Mutant N12_cover_on_bound_problem KILLED by `test_a_bound_conflict_over_counts_rather_than_under_counts` |
| N13a non-numeric value raised | FIXED | `usage_sources.py:108-114` (`zero_usage`, numeric zeros only). P5b: `complete=False`, no exception. At the runner (fake CLI `malformed_usage`): 0 runner errors; the session is recorded as `unknown` and the run stops `usage_unknown` (was 3 runner errors and `stopped_error`). Mutant N13a_non_numeric_is_zero KILLED |
| N13b earlier usage and cost ignored | FIXED | New signal "earlier usage and cost". P5a: `complete=False` (was complete zero). Mutant N13b_no_earlier_usage_cost KILLED by `test_earlier_results_usage_and_cost_count_as_signals` |

N7 stays LEFT FOR THE FOUNDER. At the runner, `limit_api` is recorded as `partial` 0 and the run stops; `limit_zero` is recorded as `final` 0 and the run backs off.

## Checks

| Id | What | Observed | Outcome |
|---|---|---|---|
| T1 | Three topic modules on r3/clone | Ran 84 tests in 48.8 s, OK | PASS |
| T2 | `probe_lineage.py` (47 ledgers) | 43 MATCH, 3 DIFF (A12b, B3, B10), the same verdicts as 3cdbf34. A12b now over-counts, 1050, which is at least the known 1000. B3 and B10 are the conservative scope-mix conflicts | PASS |
| T3 | `probe_r2_rules.py` | P1a, P1b, P3b, P4, P5a and P5b are as in the table above. P2 (unrecorded subagents) is a conflict | PASS |
| T4 | Mutants (`mutants_r3.py`, three modules) | 5 of 5 KILLED: N_bound_totals_only, N_supersede_any_invocation, N12_cover_on_bound_problem, N13a_non_numeric_is_zero, N13b_no_earlier_usage_cost | PASS |
| T5 | Committed ledgers, base code against 99f5ae1 code | `usage-run-28617b6b.jsonl`: bytes identical (abc7ec301c8398c5), output identical, 545,531,900, complete. EXP-0050 reconstruction: identical (e0e27b5f44b8e685), 2,743,426,123, complete. Exit 0 on all four runs | PASS |
| T6 | Real Cycle 05 results through `usage_from_results` (read-only) | 12 of 12 complete, with totals equal to the committed finals (s0001 and s0002 still complete zeros) | PASS |
| T7 | Runner empty-`modelUsage` modes on r3/tree | `auth` and `limit_zero` are `final` 0 and the run continues. `api_time`, `limit_api`, `no_duration` and `zero_but_usage` (520) are `partial` and the run stops. `malformed_usage` is `unknown` and the run stops, with no runner error | PASS |

The full suite was not re-run in round 3, so its result at 99f5ae1 is UNKNOWN. At 3cdbf34 its only failure was the known manifest test.

## Commands run (exit codes)

| Command | Exit |
|---|---|
| `git cat-file`; `git archive 99f5ae1`, piped to `tar -x`; `git clone`; `git checkout`; `rev-parse`; `git log 3cdbf34..99f5ae1`; `git diff` (ledger, sources, runner); `shasum` of 6 files | 0 |
| three topic modules on r3/clone | 0 (84 OK) |
| `probe_lineage.py r3/tree`; `probe_r2_rules.py r3/tree` | 0; 0 |
| `mutants_r3.py --check`; `mutants_r3.py` | 0; 0 (5 KILLED) |
| totals of 2 ledgers, from base and r3/tree; real-results check (read-only) | 0 (x4), identical; 0 |
| `probe_runner_empty_mu_r2.py` on r3/tree | 0 |
| `diff` of REVIEW_ROUND2.md against my report | 0 (identical) |

Scripts and outputs are in `$TMPDIR/c051rev-g02/r3/` (`$TMPDIR` is /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/).
