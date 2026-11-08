# Independent review: Cycle 05.1, topic g03-p01 (runner recovery, elapsed-time accounting, failed-session reporting)

Reviewer: an independent Reviewer context, 2026-11-08, 07:39Z to 08:37Z.
- Commit under review: 7f431a2ca16a3592e3f88002544116c9503fcd7f (the caller's correction to the brief's efdb2ce). For this topic the two commits are identical: `git diff --stat efdb2ce 7f431a2` touches only gates/isolation.py, its test and the brief.
- Base: 35a144bb.
- Work directory: W = /var/folders/g_/whwgk6b50v16dsdxw_4bqg2r0000gn/T/c051rev-g03. All probes are in W/probes; their outputs are in W.

## 1. Verdict

**FAIL.**

**What holds.** Every repair the change claims works, and each was checked by a command:
- No failed session is titled as progress.
- A failed session that did no work is neither gated nor committed.
- The report counts only working sessions.
- Backoffs start after the gates and survive a crash.
- Paused time is a union disjoint from active time.
- An unsaved watchdog pid is found.
- `run()` switches branch only after the configuration check.

In 400 random kill, stop and outage sequences (1,217 runner lives, 602 kills at ten points, downtimes from 5 s to 30 h, usage-limit resets beyond the window, up to three cycles):
- active plus paused never exceeded the wall (smallest margin 0.0);
- no two pause records overlapped;
- no session, work file or commit was lost or duplicated;
- session numbers stayed unique;
- the window never moved, and no cycle was added.

The four named recovery modules pass in a clone, and the real SIGKILL exercise gave 14 of 14 PASS.

**Why FAIL.**
1. Three of question 3's cases fail, reproduced with real process groups:
   - With the watchdog dead and its agent alive, the resumed runner does not wait. It committed the half-done tree, started session 2 0.98 s later beside the live agent, and committed that agent's late file as "session 2: verified progress" (F1, medium; pre-existing).
   - A corrupt watchdog.json raises out of `run()`, newly so when no pid was saved (F2).
   - A missing watchdog.json means no wait (F3).
   - A status pid that belongs to another watchdog.py is waited for, and that unrelated group is then killed (F4).
2. Two of the repairs under review have no test that fails without them: the outage subtraction (one of F5's two repairs) and the removal of a leftover title before each session. In all, 9 of 24 mutants survive (F12, medium).

Everything else found is low.

## 2. Provenance

- **Brief.** `shasum -a 256 research/review/c05_1/BRIEF_COMMON.md` printed e4bf9f06b881cf2c81ff5ade4e6dd5eea1b428cc9c5790ed97de16b625a86ea8, as given.
- **Clean copy and clone.**
  - Copy: `git archive 7f431a2`, piped to `tar -x -C W/tree`.
  - Clone: `git clone -q --no-hardlinks /Users/user/Think_Before_Speak W/clone`, then `git -C W/clone checkout -q 7f431a2ca16a3592e3f88002544116c9503fcd7f`.
  - `git -C W/clone rev-parse HEAD` printed 7f431a2ca16a3592e3f88002544116c9503fcd7f.
  - `diff -r -q -x .git W/tree W/clone` printed nothing (exit 0).
  - In the copy, the git blob ids of these 10 files equal `git rev-parse 7f431a2:PATH`: runner.py (aeb116cc), agent.py, watchdog.py, state.py, gitops.py, agent_files.py, both new test modules, exp_0051_runner_drill.py and exp_0051_sigkill.py.
- **Base copy for comparisons.** `git archive 35a144b` into W/base. Its runner.py blob is f64f603b, equal to `git rev-parse 35a144b:orchestrator/runner.py`.
- **Environment.**
  - TBS_RUNNER_CHILD is unset in this shell (CLAUDECODE=1).
  - `ps` and `os.killpg` work, so this shell is not sandboxed and all real-process checks ran. The three Reattach tests ran rather than skipping.
  - The SIGKILL exercise's refusal did not apply, so nothing was routed around.
- **Real repository.** Only read. Its HEAD moved during the review to 000e7a4 (another context's commit). It also shows a modified research/experiments/C05_1/reproduce.py and an untracked reports/C05_1_REMEDIATION.md. Neither is mine; my copies stay at 7f431a2.
- **Not started.** No runner on the real repository, no `claude`, no `gates pin`.
- **Developer's evidence.** research/experiments/C05_1/repro_base/recovery.out cites test_c05_1_recovery.py:213 and :243 for the Reattach tests. In the commit those statements are at :221 and :251 (the later `reap` helper), so the recorded base run was of an earlier version of that class (F14). The PausedTime lines (83, 96, 125, 134) match.

## 3. Checks

| Id | What was checked | Command or file | Observed result | Outcome |
|---|---|---|---|---|
| P1 | Brief hash | shasum | as given | PASS |
| P2 | Copy and clone are the commit | rev-parse, diff -r, blob ids | 7f431a2; identical; 10 of 10 blob ids equal | PASS |
| Q1a | Named sequences | probes/sequences.py, W/sequences.out | See the sequence list below this table. Every cycle had active + paused at most the wall, and no pause records overlapped | PASS |
| Q1b | Random sequences | probes/fuzz_runner.py seeds 0 to 399, W/fuzz_summary.out | 400 scenarios: 387 completed, 13 ended at usage_unknown (policy stop). 4,104 sessions, 2,809 pause records. Kills by point: agent 77, after collection 74, before integration 79, gates 70, push 70, candidate 23, between integration and the backoff 52, in a wait 85, checkpoint 35, tag 37. Stops included; downtimes 5, 120, 599, 601, 900 s and 1, 4, 10, 30 h. Checks after every life and at the end, including 771 end-of-run cycle accountings: no violation | PASS |
| Q1c | `_union`, `_minus` | probes/interval_props.py | 20,000 random cases against brute force, 0 failures | PASS |
| Q1d | The original F5 reproduction on the new code | research/review/c05/runner/repro_failed_session_and_pauses.py | B: one pause 2 to 1802 s; wall 5402, active 3602, paused 1800; "active + paused within wall: True". A: 4 failed sessions failed_no_work, 0 "verified progress" commits | PASS |
| Q1e | Precision of paused time (not double counting) | S5, S8, fuzzer notes | Runner work after the last heartbeat is counted as paused after a kill; checkpoint gating inside a pause is counted as paused | low, F6 |
| Q2a | Recovery modules in a clone | unittest -v on 9 modules | Ran 88 tests in 182.8 s, OK. Per module: EXP-0051 drill 6, EXP-0038 drill 15, runner_v2 23, runner 12, recovery 9, failed_sessions 9, agent 6, gitops 5, supervisor 3 | PASS |
| Q2b | Recovery properties under random kills | fuzzer end checks | Agent calls equal session records. Numbers unique. Every work file in exactly one commit and on a branch tip. No session marker in two commits. ends_at unchanged. No session at or after the end. No cycle or tag beyond the configuration. Remote equals HEAD after completion | PASS |
| Q2c | Full suite | `unittest discover -s tests -t .` in the clone | Ran 1674 tests in 432.6 s; FAILED (failures=1, skipped=1). The only failure is the expected test_repo_manifest_matches_protected_files | PASS (nothing else fails) |
| Q3a | pid saved, watchdog alive | reattach_probe.py pid_saved | Waited 5.0 s for a 3 s agent; group gone; exit 0 collected | PASS |
| Q3b | pid not saved (F8) | pid_not_saved | Waited 5.0 s; group gone | PASS |
| Q3c | Saved pid reused; status names the live watchdog | pid_reused_status_names_live_watchdog | Waited 5.0 s for the watchdog; unrelated process alive | PASS |
| Q3d | Watchdog gone; its pid reused by an unrelated group leader | pid_reused_status_names_the_reused_pid | No wait (0.0 s); unrelated process alive, not killed | PASS |
| Q3e | Watchdog dead, agent child alive | watchdog_dead_agent_alive; watchdog_dead_run.py | No wait (0.0 s), with or without a saved pid. A second session started beside the live agent | FAIL, F1 |
| Q3f | watchdog.json missing, watchdog alive | status_missing | No wait; group alive afterwards | FAIL, F3 |
| Q3g | watchdog.json corrupt | status_corrupt; corrupt_status_full_run | JSONDecodeError, AttributeError or TypeError; `run()` raised twice, then stopped_restart_limit | FAIL, F2 |
| Q3h | Can it wait forever? | runner.py:1027-1031; same_process_reattach.py | Every wait is bounded. An unreaped zombie in the same process is waited for until the hard deadline | PASS (bounded), F11 |
| Q3i | Can it kill an unrelated process? | pid_matches_another_watchdog | Yes: waited 65.2 s, then killed another watchdog's group | FAIL, F4 |
| Q3j | Reattach tests inside the gates | `ps` run through gates.isolation.workspace | PermissionError for `ps`, so the class skips in the unit_tests gate | low, F10 |
| Q4a | Failed session with no work | tests; fuzzer | Never gated (no gate call recorded for one), never committed | PASS |
| Q4b | Titles | fuzzer, every session commit on every ref; tests | No failed session titled as progress; outcome always named; no other session's title; no stale title | PASS |
| Q4c | The report counts working sessions | fuzzer: each completed cycle report against its checkpoint JSON | Equal in every case | PASS |
| Q4d | Does the ledger-only rule drop work? | fuzzer; agent_commit_push.py | Every agent-written file committed once. But an agent's own commit is neither gated nor recorded as work | low, F7 |
| Q4e | Ledger rows at the end of a run | fuzzer; failed_session_probe.py usage_unknown | Completed runs: none left uncommitted. A stop at usage_unknown: left untracked | low, F8 |
| Q4f | pending_backoff after a crash | S5, S6, fuzzer | Starts once after a kill between integration and `_start_backoff`. Never starts after a kill between collection and `_after_session` (20 of 20 fuzzer cases). Never starts twice | low, F5 |
| Q4g | Leftover titles | failed_session_probe.py stale; unremovable_title.py | A title left before the run is removed (the base used it as session 1's title). An unremovable one names the next session | PASS; low, F9 |
| Q4h | Branch switched only after the configuration check | branch_order.py on tree and base | Tree stays on main after the refused run; the base switched to dev/x | PASS |
| Q4i | Report count against EXP-0051 E7 | failed_session_probe.py e7 | 8 committed sessions; reports say 3 and 4 | low, F13 |
| Q5 | Mutants | probes/mutants.py, W/mut/mutants.json | 24 mutants: 15 killed, 9 survive | FAIL, F12 |
| Q6 | Real SIGKILL exercise | exp_0051_sigkill in the clone | 14 of 14 PASS on 7f431a2; code hashes equal the clone's | PASS |

**Q1a sequence results** (from W/sequences.out):
- S1, stop during a 30-minute backoff, relaunch 25 min later: 3602 active + 1800 paused = 5402, the wall.
- S2, the same with relaunch at 60 min: 3602 + 3600 of 7202. The outage is split at the pause's end.
- S3, usage limit with the reset 5 h past the window, kill, 30 h downtime: 2 + 7198 of 7200; the usage pause ends at the window end.
- S4, kill at the agent stage, relaunch after 599 or 601 s: within the wall. A stand-in agent saves no heartbeat, so its time counts as outage. A real agent saves one every 60 s.
- S7, three cycles, a usage pause across a boundary, kill, 10 h downtime: each cycle at most 14400.
- S10: the failure pause starts after 330 s of gating.

**Q6 details.**
- Run: 08:13:17Z to 08:17:18Z, while other jobs loaded the machine.
- P1 got -9 with session 1 in flight and its pid saved.
- Recovery events: "session 1's agent group 9945 is still running; waiting for it".
- 17 sessions for 17 invocations; session 1 committed once.
- P2 exited 4 with delivery pending after 3 final attempts; P3 exited 0 and delivered.
- Active 206.8 s, paused 0, wall 234.0 s; usage complete (17 invocations).
- The exercise covers only the pid-saved path.

**Mutants.**
- Killed (15): M1-full, M1-union, M1-minus (the union variants); M3 (the backoff before the gates); M3b (no crash-path start); M4 (no watchdog.json fallback); M5 (no ledger-only skip); M6, M6b, M6c, M11 (outcome titles); M7b (title read at commit time; caught only by the candidate-message assertion); M7+M7b; M8 (the report count); M14.
- Survived (9): M2, M7, M4b, M12, M9, M9b, M10, M3c, M3d. See F12.

## 4. Findings

**F1 (medium). A resumed runner does not wait for an agent whose watchdog died. That agent then runs beside a second agent, and its work is credited to the next session.**
- Cause:
  - `_is_our_watchdog` (orchestrator/runner.py:1042-1050) proves identity only through the leader's command line: `ps -o command= -p pid` must contain watchdog.py.
  - When the leader is gone, `ps` prints nothing. `_reattach` (runner.py:1014-1023) then drops the pid and returns at once, although the process group (pgid = the watchdog's pid) is alive.
  - This happens with or without a saved pid. It is not introduced by the change: the base behaves the same (W/reattach_probe_base.out).
- Reproduction:
  - `CODE_ROOT=W/tree python3 -B probes/reattach_probe.py watchdog_dead_agent_alive`, after SIGKILL to the watchdog only. Printed: group_alive true before; waited_s 0.0; reattach_event false; agent_child_alive_after true.
  - probes/watchdog_dead_run.py printed reattach_event false, resume_to_session2_start_s 0.98 and first_agent_group_alive_at_start true. Commits:
    - e0089c8 "Cycle 1 session 1 interrupted by a runner restart: its changes passed the gates" (work/early.txt);
    - cc2dd31 "Cycle 1 session 2: verified progress", holding work/late.txt (written by session 1's agent after the resume) and work/s2.txt.
- Likelihood: the watchdog must die alone while the runner is down. While the runner lives, `run_session` kills the group when the watchdog exits.
- Fix: when the leader is gone but the group is alive, identify the group from watchdog.json:
  - its child_pid is alive;
  - `ps -o pgid= -p child_pid` equals the saved pgid;
  - the command starts with command0.

  If so, wait until the recorded deadline plus grace, since nothing enforces it any more, then kill the group. If identity cannot be settled, stop dispatching with an explicit status rather than start a second agent.

**F2 (low). A corrupt or non-object watchdog.json makes `run()` raise, and the run cannot recover.**
- Cause:
  - `read_json` (orchestrator/state.py:23-28) catches only FileNotFoundError.
  - `_reattach` now also reads watchdog.json when no pid was saved (runner.py:1018), when the saved pid is not ours (:1021) and at :1026, and calls `.get` on the result.
  - A string pid reaches `os.killpg`.
  - The call at runner.py:493 is not inside `_guard`.
- Reproduction:
  - `reattach_probe.py status_corrupt`: JSONDecodeError for truncated JSON (pid saved or not), AttributeError for `[1]`, TypeError for a string pid.
  - On the base, the no-pid truncated and string-pid cases raised nothing. The list case raised in `collect` (agent.py:141-143) on both.
  - `corrupt_status_full_run`: `run()` raised JSONDecodeError twice, then stopped_restart_limit (max_restarts 2), restarts 3, the session still in flight.
  - Under launchd the runner is not restarted at all after such an exit, since KeepAlive restarts only after a signal (orchestrator/supervisor.py:16-17).
- Severity is low because the watchdog writes the file atomically, in a runner-owned folder.
- Fix: read the status with `agent.read_status` and treat a non-dict as empty; accept only an integer pid above 1; make `collect` ignore a non-object status.

**F3 (low). With watchdog.json missing and the watchdog alive, there is no wait.**
- Cause: `_is_our_watchdog` requires the status file's watchdog_pid to equal the pid (runner.py:1046-1048).
- Reproduction: `status_missing` printed waited_s 0.0 and agent_group_alive_after true, for both variants. The base behaves the same.
- Fix: when the status is missing, check the process's own command line for this session's log_dir/watchdog.json.

**F4 (low). The identity check accepts any watchdog.py, so the runner can kill an unrelated watchdog's group.**
- Cause: runner.py:1049-1050. A pid in watchdog.json that now belongs to another run's watchdog passes the check. Examples on the same Mac: tests, the SIGKILL exercise, another repository. `_reattach` then waits to the hard deadline and calls `kill_group` (:1032-1033).
- Reproduction: `reattach_probe.py pid_matches_another_watchdog` printed waited_s 65.2, other_group_alive_after false and other_child_alive_after false. The check predates the change; the new fallback reads add a second route to it.
- Fix: also require the `--status` argument to be this session's log_dir/watchdog.json, or compare the process start time with watchdog.json's started_at.

**F5 (low). A kill between `_collect`'s save and `_after_session`'s save loses the backoff and the failure count.**
- Cause: stage "collected" is saved at runner.py:895-896, and `pending_backoff` and the failure count are saved after it (:943-954). Recovery at "collected" only integrates (:1005-1006). The base has the same order; the window is microseconds wide.
- Reproduction:
  - probes/sequences.py S6 (backoff 1800 s): no session_failure pause, and session 2 started 60 s after the failure.
  - Fuzzer: all 20 missing failure backoffs were in scenarios with a kill at this point. None started twice.
- Fix: decide the backoff in `_collect`, in the same write as stage "collected". Or mark the in-flight record and run `_after_session` in recovery when the mark is missing.

**F6 (low). After a kill, runner work since the last heartbeat counts as paused, and so does a checkpoint run inside a pause.**
- Cause:
  - No heartbeat is saved during gating (runner.py:1214), pushes or checkpoints.
  - The outage starts at the last heartbeat or the last session end (:523-524).
  - At a cycle boundary inside a backoff or usage pause, the checkpoint runs inside the recorded pause (:586-593).
- Reproduction:
  - S8: 330 s of gating, a kill, then 601 s of downtime. Outage pause 3600 to 4531 s (931 s), of which 330 s was gating. The extra gating time can also push a short restart over heartbeat_gap_seconds.
  - Fuzzer: 26,190 s of session gating and 9,750 s of checkpoint gating fell inside outage pauses. Another 13,530 s of checkpoint gating fell inside backoff or usage pauses.

  This is not double counting: the totals stay within the wall.
- Fix: call `_beat(force=True)` around gates, pushes and checkpoints, and optionally subtract recorded integration intervals from pauses.

**F7 (low). The ledger-only shortcut does not gate an agent's own commits.**
- Cause: runner.py:1199-1208 looks only at uncommitted files. After an agent commit (event at :849-850 says "they are kept and gated"), only ledger rows are dirty. The session is recorded as no_changes, or failed_no_work with "changed nothing; not gated or committed".
- Reproduction:
  - probes/agent_commit_push.py on the tree: session 1 failed_no_work; 1 gate run (session 2's); the agent's commit reached the remote with session 2's push.
  - failed_session_probe.py commits_ok and commits_fail: 0 gate runs on the tree, 2 on the base.
- Severity is low because the Cycle 05 sandbox and disallowedTools forbid agent commits. Also, in the base a failing gate did not keep the commit off the remote either.
- Fix: when HEAD differs from head_before, skip the shortcut and gate, and on failure keep those commits off the dev branch. Correct the event text.

**F8 (low). A stop without a checkpoint leaves the ledger rows of failed_no_work sessions uncommitted.**
- Cause: the rows are to "go with the next commit" (runner.py:1200-1201), but these exits return without a commit: usage_unknown (:611-614), stopped_error and the restart limit.
- Reproduction:
  - failed_session_probe.py usage_unknown (policy stop, as in config.cycle05.json). Tree: usage_unknown, 0 commits; git status shows `?? orchestrator/token_ledger/ledger.jsonl` and `?? orchestrator/token_ledger/usage-run-ed6a07d5.jsonl`. Base: 1 commit.
  - Fuzzer: 5 of the 13 usage_unknown ends.
- Fix: commit only the runner's ledger files under a runner title that claims no session work, or name the outstanding rows in `status`.

**F9 (low). A leftover title that cannot be removed still names the next session, and the event says it was removed.**
- Cause: runner.py:829 writes the event whatever `_agent_remove` returned, and `_collect` (:879-884) takes any title file present.
- Reproduction: probes/unremovable_title.py (session 1 makes orchestrator/state read-only).
  - Both commits are titled "Session 1: my own title".
  - Events: "Permission denied" twice, then "session 2: removed a commit_message.txt left by an earlier session".
- Fix: write the event only on success, and use no agent title for a session whose leftover could not be removed.

**F10 (low). The F6, F8 and pid-reuse tests skip inside the trusted gates.**
- Cause: tests/test_c05_1_recovery.py:170-177 skip the class when `ps` fails. The gate sandbox denies `ps`. gates.py OK_RE accepts "OK (skipped=N)", and skips count toward min_tests.
- Reproduction: `ps` run through `gates.isolation.workspace(tree).run` raised "PermissionError: [Errno 1] Operation not permitted: 'ps'".
- Fix: a small seam (for example `Runner._process_command(pid)`) that the tests replace, so they run sandboxed. No gate change is needed.

**F11 (low). In same-process recovery, the runner waits for a finished agent until the hard deadline, then raises.**
- Cause: after an error past the spawn, the watchdog is this process's unreaped zombie. `group_alive` stays true (EPERM, agent.py:168-175), and the loop (runner.py:1029-1031) runs to deadline + 3 x grace + 60. `kill_group` raises PermissionError (agent.py:178-187 catches only ProcessLookupError). The session is then recorded as interrupted by a restart that did not happen. Pre-existing.
- Reproduction: probes/same_process_reattach.py (an OSError injected into `_on_wait`, an 8 s agent).
  - The reattach started at 6.2 s; PermissionError at 96.2 s; the session interrupted true, ok true.
  - With the Cycle 05 configuration the wait could reach about 94 minutes after the spawn.
- Fix: `os.waitpid(pid, os.WNOHANG)` in the loop, and catch PermissionError.

**F12 (medium). Two repairs under review, and five supporting branches, have no test that fails without them: 9 of 24 mutants survive.**
- **M2, outage subtraction removed.** The totals stay right through the union, but the records overlap.
  - The report shows "Pauses: 2" (30 and 25 minutes over the same time) beside "paused: 0.50 h".
  - The checkpoint JSON's pause records sum to 3,300 s, against paused_seconds 1,800, active 5,400 and a 7,200 s wall.
  - Any consumer that sums the records, such as exp_0051_sigkill.py:243, would count that time twice.
- **M7, no leftover-title removal before a session.** A title left before the run then names session 1: "STALE: implemented everything and verified it [session failed (exit 1)]".
- **M4b, no lookup of the live watchdog.** The reuse test checks only that the unrelated process is neither waited for nor killed.
- **M12, the unsaved-pid wait ignores watchdog.json's deadline.** A resumed runner would kill a live agent 150 s after resuming, but the F8 test's agent lives only 3 s.
- **M9, the branch switched before the configuration check.** Only my probe checks this.
- **M9b, `run()` never switches branch.** The EXP-0051 drill still calls `ensure_branch` itself, although `main()` no longer does, so the drill no longer mirrors `main()`.
- **M10, no clamp of the pause to the window end.**
- **M3c and M3d.** Near-equivalent: `_loop` starts a pending backoff on its next pass.
- Fix: tests that each fail on one survivor:
  - pause records pairwise disjoint after the F5 sequence;
  - a title file planted before session 1;
  - the reuse test asserts a wait for its live watchdog;
  - a no-pid reattach of an agent that outlives 150 s;
  - a refused `main(... run)` leaves the branch;
  - a drill restart without `ensure_branch`;
  - a usage pause clamped to ends_at.

**F13 (low, documentation). The report's first number no longer counts every committed session (EXP-0051 E7).**
- Cause: runner.py:1399 counts only ok sessions. The prefix is kept, so the drill's regex still parses, but the number now means something else.
- Reproduction: failed_session_probe.py e7 (the drill's session point, policy charge) printed committed 8, reported 3 and 4. The drill test does not assert E7 there.
- Fix: a dated note on E7, or both numbers on the line.

**F14 (low, record).** repro_base/recovery.out was made with an earlier version of the Reattach tests (line numbers 213 and 243, against 221 and 251 in the commit).
- Fix: a dated note, or a rerun of the base against the committed test file.

## 5. Commands run (exit codes)

1. `shasum -a 256` on the brief; `date -u`: 0.
2. Read-only in the real repository: `git archive 7f431a2` piped to tar; `git clone -q --no-hardlinks`; checkout of 7f431a2 in the clone; `git rev-parse` of HEAD, 7f431a2, 35a144b and efdb2ce: 0.
3. `diff -r -q -x .git W/tree W/clone`: 0.
4. `git diff --stat 35a144b 7f431a2`; the runner.py diff; `git diff --stat efdb2ce 7f431a2`; `git log -1 --format=%B efdb2ce`; 10 blob-id comparisons: 0.
5. `ps -o pid=,command= -p $$` and a `killpg(pgrp, 0)` probe: 0.
6. Baseline, in the clone: `env -u TBS_RUNNER_CHILD python3 -B -m unittest -v` on the 9 modules: 0 (Ran 88, OK).
7. `git archive 35a144b` into W/base, plus its runner.py blob check: 0.
8. fuzz_runner.py: two smoke runs, then 4 workers of 100 seeds: 0 each. fuzz_summary.py: 0.
9. reattach_probe.py on the tree (9 cases) and on the base (3 cases): 0.
10. watchdog_dead_run.py: 0, twice. The first run used policy stop and ended at usage_unknown.
11. failed_session_probe.py on tree and base, and its usage_unknown rerun with `-uall`: 0.
12. unremovable_title.py: 0. agent_commit_push.py on tree and base: 0.
13. The original repro_failed_session_and_pauses.py on the tree: 0.
14. sequences.py: 1 on the first run (my missing init), then 0.
15. interval_props.py: 0. branch_order.py on tree and base: 0 (the refused runs return 2 as intended).
16. Inline zombie check: 0. same_process_reattach.py: 0, twice (the first run did not reach the injection).
17. Gate-sandbox `ps` probe through gates.isolation: 0.
18. mutants.py, 24 mutants with 3 workers: 0. The M2 and M7 copies with sequences.py, the report pause list and the stale probe: 0.
19. `python3 -B -m research.experiments.exp_0051_sigkill --json W/sigkill.json` in the clone: 0 (14 PASS).
20. Full suite in the clone, `env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .`: 1 (the known gate manifest failure only).
21. Reads of the original reviews, the orchestrator, gate and test sources; the stray-process check `ps -A`; `git status` of the real repository (read only): 0.
