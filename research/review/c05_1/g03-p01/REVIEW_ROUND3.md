# Round 3 (narrow): g03-p01 on commit 99f5ae1

Reviewer: the same independent Reviewer context, 2026-11-08, 10:17Z to 10:43Z.
- Commit: 99f5ae12c3abbbac98af34a52f05cb5354f14219. It holds edc3d38 and b2cc3b8.
- Work directory: W3 = /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/c051rev-g03-r3 (probes in W3/probes).

## 1. Verdict for G03 and P01 as a whole

**PASS.**
- All fourteen round-1 findings are fixed, except F6, which stays partial. That residue is accounting imprecision: some gating time counts as paused, but never double, and active + paused stays within the wall.
- All nine round-2 findings are fixed. The fix for N2 opens one low gap (L1 below).
- Test modules on 99f5ae1: 133 tests, OK.
- A 100-scenario kill, stop and outage fuzzer shows no violation of any property I check, including that every committed tree passed its gates.
- The real SIGKILL exercise gave 14 of 14 PASS.
- 13 of 17 new mutants are killed. Of the 4 survivors, 3 are near-equivalent; the fourth is an untested fix that works in my probe (L2).
- No medium or high defect remains open in my testing.

## 2. Provenance

- **Copies.**
  - `git archive 99f5ae1` into W3/tree.
  - `git clone -q --no-hardlinks`, then checkout of 99f5ae12c3abbbac98af34a52f05cb5354f14219. `rev-parse HEAD` printed that sha.
  - `diff -r -q -x .git` showed no difference.
- **Comparison base.** The round-2 copy of 3cdbf34.
- **Environment.** `ps` works in this shell, and TBS_RUNNER_CHILD is unset.
- **Real repository.** Only read. Its HEAD moved to 7edd0af during the review (another context).

## 3. Status of N1 to N9, with evidence

| Id | Status | Evidence |
|---|---|---|
| N1 | FIXED | `round2_rules.py straggler` (the watchdog exited, a background process stays in its group): `_reattach` returned in 0.3 s, exit 0, the leftovers were ended, and the run did not stop (round 2: RunnerError, stopped_agent_unidentified). The orphan case still waits for the agent (watchdog dead: waited 25.0 s, agent gone). End to end, session 2 started 10.78 s after resume, after the first group ended |
| N2 | FIXED, with gap L1 | `false_hold`: no hold after stopped_error and the runner's records commit (round 2: a false hold). True hold via `hold_probe.py` case A: the hold is raised once, `release_hold` sets the status to "stopped", and the run then goes on without holding again |
| N3 | FIXED | `quoted_name_run.py` and a variant: work/résumé.md, work/quote".txt and work/tab-here.txt are in session 1's commit, and nothing is left untracked |
| N4 | FIXED, untested (L2) | `stale_budget.py`: the budget is 833 s (round 2: 1,433 s), and the session ends exactly at the window end (round 2: 600 s past it) |
| N5 | FIXED | The fuzzer recorded no exception escaping `run()` (round 2: 10 of 300 scenarios). Mutant R6 is killed |
| N6 | FIXED | `Runner._clear_stale` removed two stale export-* directories, and left a symlinked export-link (its target intact) and other entries. It is called at runner.py:1283 when trusted_snapshot is on |
| N7 | FIXED | `ps_unreadable.py`: an unreadable command line raises RunnerError and sets stopped_agent_unidentified (round 2: no wait). With no pid and a missing or corrupt status, the watchdog is found through `ps -A` and waited for (10.1 s, group gone) |
| N8 | FIXED | The new tests kill their mutants: R1, R1b, R2, R2c, R3, R4, R6, R7, R8, R9, R9b, R10, R11. The N7 double count and the N15, N17 and N21 gaps are covered by the tests the commit names; all 133 tests pass |
| N9 | FIXED | Mutant R9 (no SIGINT for an orphan) is killed by `test_an_orphan_gets_sigint_at_its_deadline_and_the_grace_before_it_is_ended` |

**Regression checks.**
- **Fuzzer.** fuzz_runner2.py, seeds 400 to 499: 100 scenarios, 390 runner lives, 236 kills (88 inside the integration steps). Violations: none, smallest margin 0.0.
- **Mutants.** 17, for the member identification, leftovers against orphan, head_before, hold_raised, the fresh clock, the guard, the unreadable stop, the `ps -A` search, the SIGINT, stage and stale exports. 13 killed. Survivors:
  - R5 (no fresh clock);
  - R2b (every leaderless group counts as leftovers);
  - R5b (no window-end check after the fresh clock);
  - R12 (no check by the recorded child).

  R2b, R5b and R12 are near-equivalent: the group is still ended, the next check catches the window end, and the member scan finds the child unless `ps -A` fails.
- **R12 rerun.** R12 first showed as killed, but my harness had left R10's gitops.py change in that worker copy (its restore did not reset gitops.py). I corrected the restore and reran R12 in a fresh copy: SURVIVED.
- **SIGKILL.** `python3 -B -m research.experiments.exp_0051_sigkill`: 14 of 14 PASS (10:27:36Z to 10:31:36Z); code_under_test 99f5ae1, hashes equal the clone's; 17 sessions for 17 invocations; exits -9, 4 and 0; active 206.5 s, paused 0, wall 234.0 s.
- **Reattach probes.** pid saved, reused pid, orphan and another run's watchdog behave as in round 2.

## 4. Remaining findings (all low)

**L1 (low). The N2 fix hides agent commits made before a runner-records commit.**
- Cause: `_commit_runner_records` sets the in-flight head_before to its own commit unconditionally (runner.py:699-701). Agent commits that came before it are no longer seen as agent commits.
- Separately, the stop's `_deliver` already pushes the dev branch while the session is in flight, so such commits leave ungated. That push predates this commit.
- Reproduction: `hold_probe.py` case B (the agent commits, then three gate-start failures):
  - 99f5ae1: the agent's commit is on the remote right after stopped_error; on resume, session 1 is "no_changes", with no gate verdict and no hold.
  - 3cdbf34: the same push, but on resume the commit was gated and held.
- Agents cannot commit under the sandbox, so this is a backstop gap.
- Fix:
  - Move head_before only when the records commit's parent equals it, or exclude only the runner's own shas.
  - Do not push the branch at a stop while the in-flight session's commits are ungated.

**L2 (low). The fresh clock (N4) has no test.** Mutant R5 survives, although `stale_budget.py` shows the fix works.

**L3 (low).** F6's residue (gating counted as paused) stays.

**L4 (cosmetic).** A same-process recovery is still labelled "interrupted by a runner restart".

## 5. Commands run (exit codes)

1. Copies, rev-parse, diff: 0.
2. `round2_rules.py` (straggler, false_hold, hold_release), `stale_budget.py`, `ps_unreadable.py`, `quoted_name_run.py` and its variant, `hold_probe.py` on both commits: 0. On 3cdbf34 the probe first stopped because `release_hold` does not exist there; case B alone: 0.
3. The `_clear_stale` probe; `reattach_probe.py` (4 cases); `watchdog_dead_run.py`: 0.
4. fuzz_runner2.py, 3 workers, seeds 400 to 499: 0.
5. mutants3.py: dry run 0; full run 0; R12 rerun after the restore fix: 0.
6. Baseline, 10 modules: 0 (133 OK).
7. exp_0051_sigkill: 0.
8. Stray-process check and a read-only `git status`: 0.
