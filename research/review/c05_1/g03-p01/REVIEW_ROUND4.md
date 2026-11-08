# Round 4 (very narrow): g03-p01 on commit 4f007d1

Reviewer: the same independent Reviewer context, 2026-11-08, 10:50Z to 11:00Z.
- Commit: 4f007d19c2353945190c3c9ecf4b395532d4126d. It holds 6d63047.
- Work directory: W4 = /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/c051rev-g03-r4.

## 1. Verdict for G03 and P01 as a whole

**PASS.** Both round-3 low findings are fixed, and each fix has a test that fails without it.
- **L1, agent commits before a records commit.** Such commits are now gated and held, and the branch is not pushed while they are ungated.
- **L2, the fresh clock.** It is now pinned by a test.
- **No legitimate push is blocked.** Checked on:
  - a stop with a session in flight whose agent made no commits;
  - sessions' own passing commits, checkpoints and the final delivery;
  - 50 random kill, stop and outage scenarios.
- **Other evidence.** The topic's modules pass (139 tests). Nothing from earlier rounds regressed in these checks. What remains is F6's documented accounting imprecision (some gating time counts as paused, never double, always within the wall) and a cosmetic label.

## 2. Provenance

- `git archive 4f007d1` into W4/tree.
- `git clone`, then checkout of 4f007d19c2353945190c3c9ecf4b395532d4126d. `rev-parse HEAD` printed that sha.
- `diff -r -q -x .git` showed no difference.
- Runner changes since 99f5ae1: the parent check in `_commit_runner_records` (runner.py:699-703), `_ungated_session_commits` and the deferral in `_push` (runner.py:1575-1594), and the title's control characters.

## 3. Checks

| Id | What | Command | Observed | Outcome |
|---|---|---|---|---|
| H1 | True hold and release (case A) | hold_probe.py | Hold raised once; `release_hold` sets "stopped"; the run goes on without holding again | PASS |
| H2 | L1 (case B: agent commits, then three gate crashes) | hold_probe.py | After stopped_error, agent_commit_on_remote false. On resume the commit is gated (gate run 4), fails, and the push is held. It is never on the remote (99f5ae1: pushed at the stop, then not detected) | PASS |
| H3 | No false deferral at a stop | inline probe: a stop with the session in flight, no agent commits, then a run to the end | After stopped_error: remote equals HEAD (tip "Cycle 1 runner records ..."), 0 push_deferred, nothing pending. At the end: completed, delivery verified, remote equals HEAD; the session commits and the checkpoint are on the remote; 0 deferrals | PASS |
| S1 | L2 (stale clock) | stale_budget.py | Budget 833 s; the session ends exactly at the window end | PASS |
| M1 | Mutants | mutants4.py | All three killed. R5 (no fresh clock) by test_a_stale_clock_never_sizes_a_session_past_the_window_end. L1a (head_before moved unconditionally) and L1b (push deferral removed) by test_agent_commits_before_a_records_commit_stay_gated_and_unpushed | PASS |
| Z1 | Fuzzer, 50 seeds, delivery at completion | fuzz_runner4.py, seeds 500 to 549 | 49 completed, 1 usage_unknown; 230 lives, 152 kills at 16 points. No violation, including two new checks: no push_deferred anywhere (the stand-in agent never commits), and at every completed end nothing pending, delivery verified and remote equals HEAD. Smallest margin 0.0 | PASS |
| B1 | Topic modules | unittest, the 10 modules | Ran 139 tests in 306.0 s, OK | PASS |

## 4. Findings

None new.

## 5. Commands run (exit codes)

1. Copies, rev-parse and diff: 0.
2. hold_probe.py and stale_budget.py: 0. The inline no-false-deferral probe: 0.
3. mutants4.py, dry run and full run: 0.
4. fuzz_runner4.py, two workers: 0.
5. Baseline: 0. Stray-process check: 0.
