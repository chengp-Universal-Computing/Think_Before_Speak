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

