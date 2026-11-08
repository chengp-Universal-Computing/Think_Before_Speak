# Round 2: re-check of topic g03-p01 on commit 3cdbf34

Reviewer: the same independent Reviewer context, 2026-11-08, 09:03Z to 09:57Z.
- Commit: 3cdbf34f4dab48ce928b96257902cd3ddac5aad5 (branch dev/tbs-remediation-c05-1). It includes 000e7a4's frozen gating.
- Work directory: W2 = /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/c051rev-g03-r2 (probes in W2/probes, outputs in W2).
- Round-1 copies: W = .../c051rev-g03.

## 1. Verdict

**FAIL.**

Status of the 14 round-1 findings:
- **Fixed (12):** F1, F2, F3, F4, F5, F7, F8, F9, F10, F11, F13 and F14.
- **Partial:** F6.
- **F12:** fixed for its seven survivors; M3c and M3d remain, near-equivalent.

The new code does what it was aimed at, each point checked by a command:
- an orphaned agent is waited for, and another run's watchdog is left alone;
- a corrupt status no longer crashes the runner;
- a session's outcome survives a kill;
- agent commits are gated;
- ledger rows are committed at stops;
- every committed session or checkpoint tree is a tree that passed its gates. This held across 360 random sequences with 320 kills inside the new integration steps.

The real SIGKILL exercise gave 14 of 14 PASS.

But three new defects are medium:
- **N1.** After an ordinary runner crash, a background process the session left behind stops the run: "stopped_agent_unidentified".
- **N2.** The runner's own records commit, made at a stop while a session is in flight, is later taken for agent commits. The result is a false push hold, which clearing push_hold does not release. It occurred in 5 of 360 random scenarios.
- **N3.** A file whose name git quotes (any non-ASCII character, a double quote or a tab) is never staged, gated or committed, and nothing reports it. A session whose only work is such a file is committed as "verified progress" holding only ledger rows.

Plus seven lows, and eight mutants that show missing tests.

## 2. Provenance

- **Copies.**
  - `git archive 3cdbf34` into W2/tree.
  - `git clone -q --no-hardlinks` into W2/clone, then checkout of 3cdbf34f4dab48ce928b96257902cd3ddac5aad5. `rev-parse HEAD` printed that sha.
  - `diff -r -q -x .git W2/tree W2/clone` printed nothing (exit 0).
- **Comparisons.** The round-1 copies of 7f431a2 and 35a144b.
- **Saved review.** research/review/c05_1/g03-p01/REVIEW.md contains my round-1 text.
- **Environment.**
  - TBS_RUNNER_CHILD unset; `ps` works here.
  - Other contexts were running full test suites on this Mac at the same time, so timings are under load.
  - The real repository was only read. Its HEAD moved to 7c73d7a during the review, with untracked files that are not mine.

## 3. Checks

| Id | What was checked | Command or file | Observed result | Outcome |
|---|---|---|---|---|
| B1 | Topic modules in a clone | unittest -v: the EXP-0051 and EXP-0038 drills, runner_v2, runner, recovery, failed_sessions, frozen_gating, agent, gitops, supervisor | Ran 114 tests in 293.0 s, OK, none skipped | PASS |
| B2 | Recovery tests inside the gate sandbox | gates.isolation.workspace(tree).run, test_c05_1_recovery and test_c05_1_frozen_gating | `ps` is denied inside; Ran 35 tests, OK, 0 skipped | PASS |
| R1 | Reattach cases | reattach_probe.py | pid saved, pid not saved, saved pid reused: each waited 5.0 s, group gone. Watchdog dead: waited 25.0 s, agent gone (both variants). Status missing or corrupt with a saved pid: waited 10.0 s, no exception. Another run's watchdog: no wait, not killed | PASS |
| R2 | Dead watchdog, end to end | watchdog_dead_run.py | Reattach event; session 2 started 10.75 s after resume, after the first group ended; session 1's commit holds early.txt and late.txt | PASS |
| R3 | Corrupt status, full run | corrupt_status_full_run | No exception (round 1: JSONDecodeError twice, then the restart limit); stops at usage_unknown, in-flight record cleared | PASS |
| S1 | Accounting sequences | sequences.py | S1 to S4, S7, S9, S10 as in round 1, all within the wall, no overlaps. S5: the outage now starts after the gates (332 s). S6: the backoff is kept. S8: 330 s of gating still counted as paused after a kill during the gates | PASS; F6 PARTIAL |
| S2 | Same-process zombie | same_process_reattach.py | 11.2 s in total (round 1: 97.3 s); no PermissionError | PASS |
| P1 | Failed sessions, titles, branch | failed_session_probe.py, unremovable_title.py, agent_commit_push.py, branch_order.py | Agent commits are gated (2 gate runs) and held when they fail. usage_unknown ends with 1 commit and nothing left. E7: 8 committed, reports 4 + 4. An unremovable title names no session. A refused run stays on main | PASS |
| Z1 | Random sequences | fuzz_runner2.py: 300 seeds, then 70 more (10 of the first 300 rerun) | See the fuzzer results below this table | FAIL (N2); low (N4) |
| M1 | Mutants | mutants2.py (53; fail-fast) | 41 killed. Survivors: M3c, M3d, N4, N6, N7, N11, N15, N17, N17b, N17c, N21, N23 | N8 |
| K1 | Real SIGKILL exercise | `python3 -B -m research.experiments.exp_0051_sigkill` in the clone | 14 of 14 PASS (09:34:30Z to 09:38:31Z); code hashes equal the clone's; the resumed runner identified the group "(watchdog)" and waited; 17 sessions for 17 invocations; exit 4, then 0; active 206.7 s, paused 0, wall 234.0 s | PASS |

**Z1 fuzzer results.**
- Scope: 360 distinct seeds, 1,399 runner lives, 805 kills. 320 kills were inside the new steps: reset 71, stage 64, write_tree 37, export 57, commit_tree 50, read_tree 41.
- No violation of:
  - committed tree equals a gated, passing tree;
  - ungated runner commits hold only runner files;
  - active + paused within the wall (smallest margin 0.0), and no overlapping pause records;
  - no lost or duplicated session, work file or commit;
  - report counts (including EXP-0051's regex);
  - no backoff lost before a later session;
  - no extra cycle or tag.
- Violations:
  - 5 false push holds (seeds 4, 59, 297, 307, 315);
  - 1 session ended 600 s after the window end (seed 157).
- Notes:
  - 57 gate export directories were left behind after kills.
  - In 10 of the first 300 scenarios an exception escaped `run()`. My harness then treated it as a crash and a restart.

**Status of the round-1 findings.**
- **F1 FIXED** (R1, R2). See N1 for a new false stop.
- **F2 FIXED** (R1, R3). The residual in N7 is inherent.
- **F3 FIXED** for a saved pid. LEFT: no saved pid and no usable status (N7).
- **F4 FIXED** (R1).
- **F5 FIXED** (S6; fuzzer). But its `after_done` mark is untested (N8, mutant N7).
- **F6 PARTIAL.**
  - A kill during the gates still counts the gating up to the kill (S8: 330 s; fuzzer: 7,350 s of session gating).
  - A checkpoint inside a backoff or usage pause is still counted as paused (fuzzer: 12,425 s).
  - The new heartbeats have no tests (mutants N17, N17b, N17c).
- **F7 FIXED.** See N2.
- **F8 FIXED.** See N2, and mutant N15 (the restart-limit delivery is untested).
- **F9 FIXED.**
- **F10 FIXED** (B2).
- **F11 FIXED.** Mutant N21 is untested. The session is still labelled "interrupted by a runner restart" though no restart happened (cosmetic).
- **F12 FIXED.** M2, M4b, M7, M9, M9b, M10 and M12 are now killed; M3c and M3d LEFT, near-equivalent.
- **F13 FIXED.**
- **F14 FIXED** (the dated README).

## 4. New findings

**N1 (medium). A background process left in a session's group stops the run after an ordinary crash.**
- Cause: `_find_agent_group` (runner.py:1179-1193) identifies a leaderless group only through the status's child_pid. When the watchdog exited normally and the agent too, any leftover member (a background job) makes the group "unidentified": status stopped_agent_unidentified, RunnerError. Normally `run_session` kills such leftovers, but not while the runner is down.
- Reproduction: `round2_rules.py straggler`. The watchdog status says state "exited", exit_code 0, watchdog not alive, group alive. Output: "RunnerError: process group 69516 is still alive without its watchdog and could not be identified as this session's agent".
- Fix: when the status shows the watchdog ended, the remaining members are this session's leftovers. A member whose os.getsid equals the recorded watchdog pid can only descend from that watchdog. Kill the group, as `run_session` would, then collect. Stop only when no member can be tied to the session.

**N2 (medium). False push hold after the runner's own records commit, and the hold cannot be released by clearing it.**
- Cause:
  - `_deliver` (runner.py:697) calls `_commit_runner_records` at stopped_error and at the restart limit, also with a session in flight.
  - `integ["agent_commits"]` (runner.py:1363) is "HEAD differs from head_before", so that commit counts as agent commits.
  - If the session's gates then fail, the block at :1448-1454 holds the push.
  - After a person clears push_hold, recovery runs the same block and holds again.
- Reproduction:
  - `round2_rules.py false_hold`. Run 1 ends "stopped_error"; the commits since the session start are "Cycle 1 runner records: usage ledger rows (stopped_error); no session work". Run 2 raises "RunnerError: session 1's agent made commits ... that failed the gates ['unit_tests']".
  - `hold_release`: run 3, after clearing push_hold, raises the same hold.
  - Fuzzer: seeds 4, 59, 297, 307, 315. Seed 315 had no kill at all, only three gate-start failures in a row.
- Fix:
  - Do not count the runner's own commits: move head_before forward after `_commit_runner_records`, or skip that commit while a session is in flight.
  - Record a hold's release (or provide a command that also settles the in-flight record), and document how a person resolves a hold.

**N3 (medium). A file whose name git quotes is never staged, gated or committed, and nothing reports it.**
- Cause: `changed_files` (gitops.py:67-74) keeps git's C-quoted form, for example `work/caf\303\251.txt`. `stage` (gitops.py:113-127) takes that string for a missing path, writes an index removal, and reports no problem. Round 1's `git add` failed loudly on the same input ("pathspec ... did not match").
- Reproduction:
  - On the new gitops, `stage` problems printed []. The staged tree held only the plain names. Files with an é, a double quote or a tab were left untracked.
  - `quoted_name_run.py`: six sessions, each committed as "verified progress" holding only the ledger rows. work/résumé.md stayed untracked to the end, with no refusal event. The original F3 symptom returns by this route.
- Fix: read `git status --porcelain -z` (NUL-separated, unquoted). In `stage`, report a path that neither exists nor is in the index.

**N4 (low). A session's budget comes from a stale clock, so it can run past the window end.**
- Cause: `_loop` reads `now` once per pass. Closing earlier cycles (a checkpoint with gating) and pushes run before the budget is sized (runner.py:643-648). Pre-existing, but now more frequent: rows left by failed_no_work sessions make the checkpoint gate.
- Reproduction: `stale_budget.py`: session 3 started 833 s before the end, was given 1,433 s, and ended 600 s after the window end. Fuzzer seed 157 shows the same.
- Fix: read the clock again right before sizing the budget.

**N5 (low). An exception in `run()`'s first recovery escapes.**
- Cause: runner.py:505 is not guarded. In 10 of 300 fuzzer scenarios a gate-start failure ended `run()` with a traceback; launchd does not restart such an exit. Pre-existing.
- Fix: guard it as the loop does.

**N6 (low). Gate export directories are left behind after kills.**
- Cause: they are created at runner.py:1212 and removed only after the gates.
- Reproduction: the fuzzer counted 57. In real runs each is a full tree copy under the trusted directory.
- Fix: remove stale exports at start.

**N7 (low). Fail-open identification.**
- If `ps` cannot read a live watchdog's command line, the watchdog is taken for a reused pid and not waited for. `ps_unreadable.py` printed (None, "", None), waited 0.0, group alive.
- With no saved pid and a missing or corrupt status, a live agent group cannot be found at all (R1's no-pid variants).
- Fix: treat an unreadable command as unidentified (stop), and scan `ps -A` for a watchdog.py naming this session's status file.

**N8 (low). Missing tests: 8 survivors.**
- N7: `after_done` never set. A kill during the gates then counts a failure twice: 2 session_failed events and a "session_failure x2" backoff (the real code: x1).
- N15: no delivery at the restart limit.
- N17, N17b, N17c: no heartbeat around the gates or pushes.
- N21: `kill_group` raising EPERM again.
- N23: the gates see the working tree instead of the export. No repository test pins that the gates see exactly the committed tree, though my fuzzer's check would.
- N4: the orphan waited without its grace.
- Near-equivalent: M3c, M3d, N6 and N11.

**N9 (observation).** An orphan past its deadline gets SIGTERM, then SIGKILL, without the SIGINT that the watchdog sends so the CLI can print its result. The effect on usage is UNKNOWN; no model calls were made here.

The non-ASCII path identity check was tested and showed no defect.

## 5. Commands run (exit codes)

1. Fresh copies, rev-parse, diff: 0. Baseline unittest, 10 modules: 0.
2. The quoted-path checks on the new and the round-1 gitops: 0. round2_rules.py: 0.
3. reattach_probe.py: 0. I stopped my own first run (pid 76586) while it waited on real-time final-push backoffs in a repository without a remote, then reran that case with short retries: 0. pid_matches_another_watchdog: 0.
4. watchdog_dead_run.py: 0.
5. failed_session_probe.py, unremovable_title.py, agent_commit_push.py and branch_order.py: 0. The two agent-commit cases printed PROBE ERROR because the probe did not expect the new RunnerError.
6. sequences.py: 1 (my wrapper lacked the new optional argument), then S6 to S10: 0.
7. same_process_reattach.py: 0. The gate-sandbox run: 0.
8. fuzz_runner2.py: smoke runs, 3 workers of 100 seeds, and the 70-seed rerun: 0 each. Traces of seeds 4, 59, 157 and 315: 0.
9. stale_budget.py, nonascii identity, ps_unreadable and quoted_name_run.py: 0.
10. mutants2.py, dry run and full run: 0. N7 demonstration: 0.
11. exp_0051_sigkill: 0.
12. Stray-process check and a read-only `git status`: 0.
