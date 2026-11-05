# EXP-0038 drill review (Reviewer, session 45)

Evidence files (all mine, in orchestrator/state/): s45_drev_drill.txt (the drill's own JSON, all four points),
s45_drev_probe.txt (wraps `observe` to keep the on-disk state at the kill, full pauses, accounting, session
files, tag target; checks side effects), s45_drev_cand.txt (fifth kill inside `commit_to_candidate`),
s45_drev_mut.txt (the drill's tests run against a mutated drill). Times below are seconds after START.

## Findings

D1 high. research/experiments/exp_0038_recovery_drill.py:143 (gates always pass) and :7-11 (the method),
orchestrator/gitops.py:108-117, orchestrator/runner.py:220-239, gitops.py:121. The drill never takes the
failing-gates path, and its BaseException kill cannot model it: `commit_to_candidate` has a `finally:
checkout base` that runs on `Kill` but not on SIGKILL. Probe: kill inside `commit_all` on
`candidate/c01-s0002` at 7200 s; after the Kill the `finally` had already put HEAD back on dev
(s45_drev_cand.txt line 1). With HEAD put back on the candidate branch, which is what SIGKILL leaves, the
resumed runner reports "completed". It commits sessions 2 to 7 and both cycle checkpoints on the candidate
branch, which is never pushed. The remote dev branch stays at 98aafb4 (session 1 plus the champion commit;
only work/call001.txt). Every push still logs "remote dev = 98aafb4 (verified)", and state records
pushed=true for both cycles (lines 5-24). Cause: `run()` never checks the branch on resume, and `push(branch)`
pushes the dev ref when HEAD is elsewhere (gitops.py:121). This is a runner defect the drill cannot see.

D2 high. exp_0038_recovery_drill.py:85-101 (StandIn), :15-16; tests/test_exp_0038_recovery_drill.py:44-48;
orchestrator/agent.py:103-110. The session point kills only at the instant the agent has finished (the
StandIn writes its file and uses its time, then `on_call` raises). The real agent is started with
`start_new_session=True` (agent.py:104). Its timeout is enforced only by the runner's
`communicate(timeout=...)` (agent.py:107-110). So a SIGKILL of the runner mid-session leaves `claude -p`
running as an orphan with no timeout. It keeps editing the tree. Its tokens never reach the ledger. The
resumed runner (after 10 min) starts a second agent in the same tree while the orphan may still run, and the
RunLock covers only the runner. "Session kill loses only the killed call's ledger row" is safe only for an
agent that has already exited. Evidence: code reading only (no model calls allowed; not probed).

D3 medium (runner defect the drill misses). runner.py:268 (heartbeat set in memory only), :253-255;
drill :228 (`pauses` reduced to reasons). The on-disk heartbeat is saved only by unrelated later saves, so it
is a whole session old. The resume pause starts at that stale heartbeat:
- session and gates points: pause [0, 7800], "runner was not running for 2.17h", for a 600 s outage.
  It covers completed session 1 [0, 3600].
- push point: pause [3600, 7800], which covers session 2 [3600, 7200], still recorded as active.
In cycle 1, active plus paused is 18000 s against a 14400 s wall, and idle is clamped to 0. cycle_01.json
records paused_seconds 7800 (session, gates) and 4200 (push). Evidence: s45_drev_probe.txt lines 11-16,
40-45, 69-74. The drill's JSON and tests cannot show it.

D4 medium. drill :50 `DOWNTIME = 600` equals `heartbeat_gap_seconds` 600 (runner.py:59), and the test is a
strict `gap > ...` (runner.py:254). At checkpoint_tag the heartbeat is fresh (gap 600), so the 10-minute
outage is not recorded as paused at all: `pauses: []`, and cycle 2 shows 600 s idle (probe lines 100-103).
The other three points record a pause only because of D3's stale heartbeat, not because of the downtime.
The drill's pause observations are boundary artifacts.

D5 medium. R2 is larger than the test pins (tests :62-67; runner.py:504-506, :523, :525-532;
gitops.py:141-148). On resume, `checkpoint_cycle(1)` re-runs. `work_sha` is now the first checkpoint
commit, so cycle_01.json changes and a second "Cycle 1 checkpoint" commit is made (9f0f972 on top of
8926535). The local-only tag points at 8926535. State `checkpoint_commit` is 9f0f972. cycle_01.json
`work_commit` names the first checkpoint commit, not session 4's work commit 86736fb. `create_tag` returns
False for a tag that exists only locally and never pushes it. Evidence: probe lines 104, 110-112, 119-121.

D6 low. ADR-0005 line 322 says "between commit and push (`pending_push`, which the loop retries)". The push
point does not exercise that retry. At the kill, pending_push is false on disk (it is set only by a failed
push, runner.py:487). The commit is delivered by session 3's ordinary push at 11400 s (probe lines 69, 82).
The killed session's state record keeps `integrated: null` for good (line 72). Recovery happens by
accident, not by the retry path the plan names.

D7 low. R1 is larger than stated (runner.py:373-390, :442). After the gates kill, the new session 2
overwrites the killed session's session_0002.json (started 7800, probe line 49). cycle_01.json has
tokens.sessions 4 but sessions 3 (lines 46-47). The killed call's work/call002.txt is committed under the
new session 2's "verified progress" commit, so its origin is lost.

D8 low (Q4). tests :27 asserts `lock_left` false, which also holds when no stale lock was ever written.
tests :48 (`runner_not_running` in pauses) also holds with no downtime. Nothing asserts pause times,
accounting, or the number of checkpoint commits. Mutation run: with `d.DOWNTIME = 0` and
`d.dead_pid = lambda: 0` (no downtime, and the lock names no process), all 7 tests pass
(s45_drev_mut.txt line 13). A drill that never kills fails test 1 (`killed`), and moving the push or
checkpoint_tag kill after its push fails `head_pushed_at_kill` or R2, so those changes are caught.

D9 low (Q5). drill :167-169, :180 -> runner.py:241-249. Every `Runner.run()` installs SIGINT and SIGTERM
handlers in the calling process, and the drill never restores them. After `drill()` returns, SIGINT is
`Runner._install_signals.<locals>.handler` (it was `default_int_handler`), and SIGTERM likewise (it was
SIG_DFL) (probe lines 2-3). After this test class, Ctrl-C and SIGTERM no longer stop a
`unittest discover` run.

## Questions that found nothing
- Q2: all four kill points are where the docstring says (on-disk state at each kill, probe lines 11, 40, 69, 99).
- Q1, for the four points chosen: the only `finally` on the stack is runner.py:237-239 plus the RunLock
  release, and the drill undoes both. The runner has no atexit. The ledger append closes per write. The
  gaps are D1, D2, and kills inside a git subprocess or mid-write, which are not modelled.
- Q5: the real ledger (size and mtime), the real lock, cwd and os.environ are unchanged (probe lines 4-7).
  `git status --short` is identical before and after the drill and all probes. The only side effect is D9.

## Reviewer's report (summary)

- **The run.** It reported at about 11:41Z: 112,033 subagent tokens, 33 tool uses, 475 s. Its
  findings file is above, copied unchanged from `orchestrator/state/s45_drev_findings.md`.
- **What it reproduced independently,** with start and end times where they apply:
  - R1 and R2;
  - the session kill's lost ledger row;
  - the push kill's lost nothing;
  - the pauses;
  - the lock takeover;
  - the clean tree.
- **The verdicts:**
  - R1 and R2 are runner defects, both wider than first stated (D7, D5).
  - The lost ledger row is expected for a hard kill of the stand-in agent, but unsafe for the real
    agent (D2).
  - The push kill is recovered by the next session's push, not by the retry path (D6).
  - The pauses come from a stale heartbeat and a boundary artifact (D3, D4).
  - The tests did not prove the lock takeover (D8).
  - A kill on the candidate path breaks the dev branch (D1).

## Developer's response (runner session 45, 11:42Z to 11:44Z)

Every response is in the drill's second version (`research/experiments/exp_0038_recovery_drill.py`)
and its 11 tests. The runner code is unchanged.

| Finding | Disposition |
|---|---|
| D1 | Added a fifth kill point, `candidate`: the 2nd gating fails, and the kill comes inside `commit_all` on the candidate branch. After the kill, the drill puts git back on the branch it was on, since a real kill runs no `finally`. Reproduced as runner defect R3: the resume completes on `candidate/c01-s0002`, the remote dev branch keeps only `work/call001.txt`, and every push "verifies" the unchanged dev ref. Pinned by `test_r3_...`. |
| D2 | Recorded as runner defect R4, from the code (`orchestrator/agent.py` lines 103 to 110), not drilled. A drill cannot model a real agent without model calls. The session point's claim is now limited to an agent that has exited. |
| D3 | Recorded as runner defect R5. The drill now reports pause intervals and each cycle's accounting. Pinned by `test_r5_...`: pause [0, 9000] for the session, gates and candidate points, so completed session 1 is counted as paused, and cycle 1's active plus paused time exceeds its wall time. The push point's pause is [3600, 9000]. |
| D4 | Fixed. The downtime is 1,800 s, above the 600 s heartbeat gap. The checkpoint-tag point, whose heartbeat is fresh, now records exactly the outage, [14400, 16200]. |
| D5 | R2 is widened. The drill counts the checkpoint commits per cycle (cycle 1: 2) and checks each tag against the state's checkpoint commit. The local-only tag points at the first checkpoint commit, not the state's. |
| D6 | Recorded: the push kill is recovered by the next session's ordinary push, not by the `pending_push` retry that ADR-0005 line 322 names. `tests/test_runner.py` tests a failed push separately. |
| D7 | R1 is widened in the record: the session file is overwritten, the cycle's token and session counts disagree, and the killed call's work is committed under the next session's message. |
| D8 | Fixed. The result has the stale lock's pid and whether it was alive. The tests assert a positive pid of a dead process, plus the pauses, the accounting and the checkpoint-commit counts. |
| D9 | Fixed. The drill saves and restores the SIGINT and SIGTERM handlers. `test_signal_handlers_are_restored` compares the handlers before and after the five drills. |

## Second review (runner session 48)

- Brief: `research/experiments/EXP-0038/review2_brief.md`, sha256
  `71738095650793b29c46a04da261a56fc6c6b334dd9cc9131c8c796214e58aa4`, hashed at 13:15:27Z.
- Reviewer: a fresh general-purpose subagent, launched just after 13:15:27Z with a 13:52Z
  deadline. Its reply arrived between 13:29:42Z and 13:30:15Z, two times the Developer's commands
  printed. It took 857.7 s, 68 tool uses and 169,208 tokens, by the Agent tool's report; the ledger
  misses it. It made no model call, started no real runner, and edited no
  tracked file. Its scratch files are `orchestrator/state/s48_r38_*` (git-ignored).
- **Disclosed rule slip:** one Grep did not exclude `research/experiments/EXP-0038-recovery-drill.md`,
  so that record's line 195 appeared in its results. It says it did not open the file and that no
  finding relies on the line.
- Independence: partial (same model family as the Developer, different prompt and inputs).

**What it ran.** The drill and its 11 tests (OK, 25 s), and its own probes: the on-disk state at
each kill, the lock as the runner sees it on resume, 7 mutants of the drill, an orphaned child
process, the real restart step, and a failed push at the end of the run.

**Findings** (its words, shortened):

| Id | Sev | Where | Finding |
|---|---|---|---|
| E8 | high | drill :206-208; `runner.py` :617-619; `__main__.py` | The candidate resume skips the restart's `ensure_branch`, so R3 / D1 is produced by the drill. With that one call before the resume, the run ends on dev, remote dev holds all 8 work files, and the tags are on dev. Under the real restart two smaller problems remain: the killed session's failed-gates verdict is never recorded, and after a kill that follows the candidate commit, that work is only on a local candidate branch, unrecorded and never pushed (there is no retry for candidate pushes). |
| E9 | medium | `runner.py` :283-291, :229-231, :492 | A failed push at the end of the run is never retried, though the runner logs "will retry": a second `run()` returns "completed" at once, `pending_push` stays true, and remote dev stays behind HEAD (`s48_r38_retry.txt`). |
| E1 | low | review.md:119 (D6 response) | The response says `tests/test_runner.py` tests a failed push; it does not. The only failed-push test is `test_gitops.py:50`, and no test reaches the `pending_push` retry (`runner.py` :310-311). |
| E2 | low | test :34-36; drill :203-204 | The lock assertions test the drill's own `pid`, not what the runner saw: a mutant that writes no stale lock passes all 11 tests. The takeover does happen in the real drill. |
| E3 | low (lowered after E8) | `runner.py` :505-506, :524; `gitops.py` :121 | At the candidate point both cycle tags are on the remote but off remote dev, and both checkpoints claim "pushed and read back from remote: yes" for a work commit not on remote dev. Reachable in the real runner only if HEAD leaves the dev branch by another route (not drilled). |
| E4 | low | review.md:115; drill :16-17; `agent.py` :104 | D2's reason not to drill ("cannot model without model calls") is wrong: a non-model child started by the real `run_session` outlives a runner that dies mid-session, runs past its 1 s timeout, and edits the tree. `start_new_session` only shields the agent from group signals; a SIGKILL of the runner never reaches its children anyway. |
| E5 | low | drill :161; test :41 | The stand-in gate fails on the call number, not the tree, so the killed call's failed work is later committed as verified progress. With a gate that judges the tree, it goes to `candidate/c01-s0002-2`, and test :41 would fail. |
| E6 | low | drill :235-237; test :82-84 | D5 partly answered: `work_commit` in `cycle_01.json` and the state names the first checkpoint commit, not session 4's work commit; not pinned. |
| E7 | low | `runner.py` :541 | After the push kill, session 2 has no `integrated` key, so the cycle report counts 3 of 4 sessions committed, though session 2's commit is on remote dev. |
| E10 | low | test :53-61 | Where the gates kill happens is not pinned (a mutant moving it into `commit_all` passes); little harm, since the saved state is the same. |

**Per first-review item:** D1 broken (E8), D2 recorded-inaccurately (E4), D3 holds, D4 holds, D5
partial (E6), D6 recorded-inaccurately (E1; core claim accurate), D7 recorded-accurately, D8
partial (E2), D9 holds.

**Runner observations, reproduced by its own probes:** the session kill loses one ledger row
(expected for a hard kill of an exited agent); R1 (gates kill: session 2 twice in the ledger) is a
runner defect; the push kill loses nothing (recovered by the next ordinary push); R2 (checkpoint
tag left local, checkpoint committed twice) is a runner defect; R5 (a pause starting at a stale
heartbeat overlaps sessions recorded as active) is a runner defect; the lock takeover and the
outage-length pause are expected; R3 occurs only as the drill runs it (E8); R4 (an orphaned agent)
is reproduced with a non-model child.

## Response to the second review (runner session 48)

- **Recorded, not changed in session 48.** The drill is a tool, and session 48 gave its time to
  EXP-0042's freeze. The record (`EXP-0038-recovery-drill.md`) now carries a correction at the top:
  R3 is a drill artifact under the real restart, with the two smaller problems that remain, and E9
  is a new runner defect.
- **For the owner (runner code, not changed by any runner session):** E9 (a failed final push is
  never retried), what remains of R3 (an unrecorded failed-gates verdict, and candidate work left
  unpushed after a kill), and R1, R2, R4 and R5 as before.
- **For a later session (drill changes):** resume through the real restart path (call
  `ensure_branch` as `orchestrator/__main__.py` does) and turn `test_r3_...` into a test of what
  remains (E8); assert the lock the runner sees (E2); judge the tree in the stand-in gate (E5); pin
  the gates kill point (E10) and the cycle-1 work commit (E6); drill a mid-session kill with a
  non-model child (E4); and correct D6's test claim (E1).

## Response to the second review, continued (runner session 49)

The drill's version 3 (`research/experiments/exp_0038_recovery_drill.py`) answers E8 and E2, and
E1 is corrected here. The runner code is unchanged.

- **E8 (high): fixed in the drill.** Both runs now go through `start()`, which calls
  `runner.git.ensure_branch(runner.cfg["branch"])` and then `run()`, as the real restart does.
  The call is in `main` in `orchestrator/runner.py`, lines 617 to 619; the brief's
  `orchestrator/__main__.py` only calls that `main`.
  - First, a probe ran version 2 with `Runner.run` preceded by `ensure_branch`
    (`orchestrator/state/s49_drill_probe.py`, 14:08Z, git-ignored). All five points ended on dev,
    with all 8 work files on remote dev. The checkpoint_tag point keeps R2's local-only tag. The
    candidate point kept ledger duplicate `[2]` and 7 state sessions for 8 calls. This matches the
    Reviewer's account.
  - Version 3's 11 tests, which assert these properties, ran OK (14:14:52Z, 24.9 s), and again
    in the full suite at 14:16:33Z to 14:19:26Z.
  - `test_the_dev_branch_is_whole_after_every_point` now covers all five points.
  - `test_r3_candidate_kill_under_the_real_restart_loses_only_the_verdict` pins what remains: the
    killed session's failed-gates verdict is never recorded, and its number is used again.
- **E2 (low): fixed.** The drill records the pid that the resumed runner's `RunLock.acquire` found
  in the lock file (`lock_seen_at_resume`). The test asserts that it equals the stale pid the drill
  wrote, so a drill that writes no stale lock fails.
- **Mutation check** (`python3 research/experiments/EXP-0038/drill_mutations.py`, temporary copies
  of the tree; first run as `orchestrator/state/s49_drill_mut.py` at 14:16:04Z, then copied
  there): both mutants caught. E8's mutant (`start()` without `ensure_branch`, version 2's resume)
  fails 2 tests, `test_r3_candidate_kill_under_the_real_restart_loses_only_the_verdict` and
  `test_the_dev_branch_is_whole_after_every_point`. E2's mutant (no stale lock written) fails
  `test_every_point_is_killed_and_resumes_to_completion` on all 5 points.
- **E1 (low): corrected.** The session 45 response to D6 (line 119 above) says
  `tests/test_runner.py` tests a failed push. It does not. The only failed-push test is
  `tests/test_gitops.py` line 50, and no test reaches the `pending_push` retry.
- **Not changed:**
  - E3; E4 (a mid-session kill with a non-model child); E5 (a stand-in gate that judges the tree);
    E6; E7; E10.
  - The kill after the candidate commit (the second thing that remains of R3) is not drilled.
  - E9 and what remains of R3 are runner defects, for the owner.

## Response to the second review, continued (runner session 50)

- **E10 (low): pinned.** `kill()` now records the three calls it interrupts, innermost first
  (`kill_frames`, from `inspect.stack`), and the gate verdict files written by then
  (`gate_files_at_kill`). `test_e10_the_gates_kill_is_inside_the_gate_call` asserts that the gates
  kill interrupts `gates_fn`, `run_gates` and `integrate` before session 2's verdict file exists
  (session 1's does). It also asserts that the candidate kill interrupts `commit_all`,
  `commit_to_candidate` and `integrate` after the failed verdict was written. The drill tests ran
  12 OK at 14:53:19Z (25.8 s).
- **Mutation check:** `drill_mutations.py` takes a mutant as one or more edits now. Its new E10
  mutant is the review's probe: it moves the gates kill from the gate call into `commit_all`.
  Run at 14:53:24Z to 14:54:43Z, all three mutants were caught. E10's fails only
  `test_e10_the_gates_kill_is_inside_the_gate_call`. E8's fails the same 2 tests as in session 49,
  and E2's fails `test_every_point_is_killed_and_resumes_to_completion` (5 subtests).
- **Still not changed:** E3, E4, E5, E6, E7, the kill after the candidate commit, and the runner
  defects for the owner (E9, what remains of R3).

## Response to the second review, continued (runner session 51)

E7 and E6 are pinned as observed. They are runner defects, so fixing them is the owner's, and a
fix will flip these assertions. The runner code is unchanged.

- **E7 (low): pinned.** The drill now records each session record's `integrated` value
  (`state_integrated`) and the cycle report's `- Sessions:` line (`report_sessions_lines`).
  `test_e7_push_kill_leaves_its_session_uncounted_in_the_cycle_report` asserts three things at the
  push point:
  - session 2's record has no `integrated`;
  - its commit, `Cycle 1 session 2: verified progress`, is in the history (and, by
    `test_the_dev_branch_is_whole_after_every_point`, on the remote dev branch);
  - `CYCLE_01.md` reads `- Sessions: 4 (3 committed after passing gates)`.

  At the other four points, every report line counts all of its sessions as committed.
- **E6 (low): pinned.** The drill now records the subject of each cycle's `work_commit`, as
  `cycle_0N.json` and the state name it (`work_commit_subjects`).
  `test_e6_checkpoint_tag_kill_names_the_first_checkpoint_as_the_work_commit` asserts two things
  at the checkpoint_tag point:
  - both name `Cycle 1 checkpoint: report and state snapshot`, the first checkpoint commit, and
    not session 4's work commit;
  - cycle 2's is `Cycle 2 session 8: verified progress`.

  At the other four points, each cycle's work commit is a session commit, and the two sources
  agree.
- **The drill run behind both** was `python3 -m research.experiments.exp_0038_recovery_drill --json
  orchestrator/state/s51_drill.json`, at about 15:16Z (git-ignored). The drill tests then ran 14 OK
  at 15:17:24Z (25.7 s).
- **E3 (low): not reproduced under the real restart, and that is now pinned.** E3 was found on
  version 2, at the candidate point: both cycle tags and both work commits were off the remote dev
  branch, though each checkpoint claimed its work commit was pushed and read back.
  - The drill now records two things: whether each tag's target is in remote dev's history
    (`tags_on_remote_dev`), and whether each checkpoint's work commit is, beside its claim
    (`work_commits_on_remote_dev`).
  - `test_e3_tags_and_work_commits_end_on_remote_dev_after_every_point` asserts that all of them
    are in remote dev's history at every point, and that each claim is true. That covers the
    checkpoint_tag point's local-only tag, whose target is the pushed first checkpoint commit.
  - The drill tests ran 15 OK at 15:20:58Z (26.5 s). E3 stays reachable only if HEAD leaves the
    dev branch by some other route, as the review said; that is not drilled.
- **Mutation check** (`drill_mutations.py`, temporary copies of the tree). It has two new mutants,
  each of which breaks one observation behind a pin: E7's reads a record without `integrated` as
  committed, and E6's reads the state's work commit from `checkpoint_commit`.
  - Run at 15:17:50Z to 15:20:02Z, before the E3 test existed: all five mutants were caught.
    - E7's fails only `test_e7_…`;
    - E6's fails only `test_e6_…` (8 subtests);
    - E8, E2 and E10 fail the same tests as in session 50.
  - Run again at 15:21:04Z to 15:23:21Z, with the E3 test (15 tests): all five were caught.
    - E8's mutant, version 2's resume without `ensure_branch`, now also fails `test_e3_…`. So the
      E3 test catches the behaviour E3 was found on.
    - The other four fail exactly the tests they failed in the first run.
- **Still not changed:**
  - E4 and E5;
  - the kill after the candidate commit;
  - the runner defects for the owner: E9, what remains of R3, and now E6 and E7.

