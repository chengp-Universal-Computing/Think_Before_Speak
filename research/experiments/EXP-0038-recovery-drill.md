# EXP-0038: the in-process recovery drill (ADR-0005 §8)

- Status: **run, reviewed and widened** (runner session 45, Cycle 3 implementation, 2026-11-04). No
  model calls by the drill, and no runner code changed.
  - A fresh Reviewer (11:34Z to 11:41Z; brief `research/experiments/EXP-0038/review_brief.md`)
    reproduced R1 and R2. It found 9 issues (2 high, 3 medium, 4 low), including two more runner
    defects. They are in `research/experiments/EXP-0038/review.md`, with the Developer's response.
  - The drill's second version adds a fifth kill point and 30 minutes of downtime, and reports
    pauses, accounting, checkpoint commits and branches.
  - The Reviewer's independence was partial: the brief withheld this record, but the drill's test
    names (R1, R2) were part of the code under review.
  - **Correction after the second review (runner session 48; `EXP-0038/review.md`, Second
    review).** R3 below comes from the drill, not from the runner as the owner launches it.
    - The drill resumes by calling `Runner.run()` directly. The real restart,
      `python -m orchestrator run`, first calls `runner.git.ensure_branch(cfg["branch"])`
      (`orchestrator/runner.py` lines 617 to 619).
    - With that call added, the candidate resume ends on the dev branch with all 8 work files on
      the remote dev branch (the Reviewer's E8, high).
    - **What remains of R3 under the real restart:** the killed session's failed-gates verdict is
      never recorded. A kill after the candidate commit leaves that work only on a local candidate
      branch, unrecorded and never pushed.
    - **The second review adds one runner defect, E9 (medium):** a push that fails at the end of
      the run is never retried. A second `run()` returns "completed" at once with `pending_push`
      still true, although the runner logs "will retry".
    - D2's stated reason not to drill an orphaned agent was also wrong (E4): a non-model child
      started by the real `run_session` outlives a runner that dies mid-session.
    - `test_r3_...` therefore pins a drill artifact. The drill is not changed in session 48.
  - **Update, runner session 49: version 3 of the drill** (`EXP-0038/review.md`, Response to the
    second review, continued). Each run now starts as `python -m orchestrator run` does:
    `ensure_branch`, then `run()` (E8). Every point, the candidate point included, now ends on
    the dev branch with all 8 work files on the remote dev branch. The candidate point shows what
    remains of R3 under the real restart: the killed session's failed-gates verdict is never
    recorded (7 state sessions for 8 agent calls), and its session number is used again in the
    ledger (`[2]`, as in R1). The test now pins that. The resume's lock is checked as the
    resumed runner saw it (E2). The kill after the candidate commit is still not drilled.
  - **Update, runner session 50:** where each kill happens is now recorded (the calls it
    interrupts, and the gate verdicts written by then). A test pins the gates kill inside the
    gate call, before the verdict file (E10), so 12 tests now. The result dicts gain
    `kill_frames` and `gate_files_at_kill`; nothing else in them changed.
  - **Update, runner session 51:** two more runner defects from the second review are pinned as
    observed, and E3 is pinned as gone under the real restart. There are 15 tests now, and the
    runner code is unchanged.
    - **E3:** at every point, the candidate point included, both tags' targets and both work
      commits are in the remote dev branch's history, and each checkpoint's pushed claim is true.
      E3 was version 2's, without `ensure_branch`.
    - **E7, the push point.** The killed session's record never gets `integrated`, so the cycle
      report reads `Sessions: 4 (3 committed after passing gates)`, though that session's commit is
      on the remote dev branch.
    - **E6, the checkpoint_tag point.** Cycle 1's `work_commit`, in both `cycle_01.json` and the
      state, names the first checkpoint commit, not session 4's work commit.
    - The result dicts gain `state_integrated`, `report_sessions_lines`, `work_commit_subjects`,
      `commit_subjects`, `tags_on_remote_dev` and `work_commits_on_remote_dev`; nothing else in
      them changed.
- Plan: `research/decisions/ADR-0005-cycle3-plan.md` §8 and its Review, item 4 (session 39).
- Code: `research/experiments/exp_0038_recovery_drill.py` (version 2 when this line was written;
  version 3 since session 49). Tests: `tests/test_exp_0038_recovery_drill.py` (11 tests then, 15
  since session 51, about 26 s).
- **The first version's account is kept below** (four points, 10 minutes of downtime), followed by
  the second version's run.

## Question

The runner checkpoints, tags, pauses and resumes. `tests/test_runner.py` covers a 48-hour run,
resuming after a clean interruption, long downtime, usage limits, crashing sessions, failing gates,
the token budget and the stop flag. **What happens when the runner process itself is killed at a
given point, and restarted from its state file?** ADR-0005 §8 names four points: during a session,
during gating, between commit and push, and during the cycle checkpoint.

## Method

`python3 -m research.experiments.exp_0038_recovery_drill [--point P] [--json FILE]`:

- **The setup.** Each drill builds a temporary git repository on `dev/tbs-autonomous-research`,
  cloned from a temporary bare remote. It runs `orchestrator.runner.Runner` in-process, as
  `tests/test_runner.py` does:
  - a fake clock;
  - a stand-in agent: 60 fake minutes, one file per call, 1,000 input and 100 output tokens;
  - stand-in gates that pass;
  - 2 cycles of 4 hours.
  The in-process runner does not see `TBS_RUNNER_CHILD` or `ANTHROPIC_API_KEY`, which are popped
  from a patched environment exactly as in `tests/test_runner.py`. Nothing calls a model.
- **The kill.** At the kill point, a hook raises `Kill`, a `BaseException` that no `except
  Exception` in the runner catches. The hook first saves the state file's bytes as they are on disk
  at that moment.
- **What a kill leaves.** A real SIGKILL runs no `finally` block and releases no lock, but
  `Runner.run` saves state in a `finally` and releases its lock in a `with`. So after `Kill` the
  drill:
  - writes the saved state bytes back;
  - writes a lock file naming the pid of a process that has exited;
  - advances the clock by 10 minutes.
- **The resume.** A new `Runner` on the same repository then runs to the end of the window.
- **The four kill points:**
  - `session`: the agent's 2nd call has written its file and used its time, but the runner never
    gets the result;
  - `gates`: the 2nd gating, after that session's file and ledger row were written;
  - `push`: the 2nd push of the dev branch, after the session's commit;
  - `checkpoint_tag`: cycle 1's checkpoint, after `git tag -a tbs-cycle-01`, before the tag is
    pushed.
- **What is checked after the resume:**
  - the outcome, and whether the dead process's lock was taken over;
  - the state's sessions against the ledger rows;
  - the remote branch against HEAD, and whether HEAD at the kill is in the final history;
  - uncommitted files, and whether every file any agent call wrote is committed;
  - both checkpoints, the runner blocks in the reports, and each tag locally, on the remote and in
    the state;
  - pauses and event kinds.
  The hook also records whether HEAD was on the remote at the kill, which shows each kill point is
  where it says.

A subprocess kill of `python3 -m orchestrator run` is not part of this drill. The runner refuses to
start inside a session, and clearing that guard would route around it. That drill stays the
owner's (ADR-0005, Review, item 4).

**Version 2 (after the review).**
- **Downtime.** 1,800 s, above the runner's 600 s heartbeat gap (D4).
- **A fifth kill point, `candidate`** (D1). The 2nd gating fails, and the kill comes inside
  `Git.commit_all` on the candidate branch. A real kill would leave git on that branch, because
  `commit_to_candidate`'s `finally` would not run. So after the kill the drill also checks out the
  branch git was on at the kill.
- **Signals.** The SIGINT and SIGTERM handlers that `Runner.run` installs are restored after each
  drill (D9).
- **New observations:**
  - the stale lock's pid and whether it is alive (D8);
  - the branch at the kill and at the end;
  - local dev against HEAD, and remote dev against local dev;
  - the work files on the remote dev branch;
  - the pause intervals and each cycle's accounting from its checkpoint file (D3);
  - the checkpoint commits per cycle, and whether each tag points at the state's checkpoint
    commit (D5).

## Commands and outputs (real)

- `python3 -m research.experiments.exp_0038_recovery_drill --point session` (11:17:43Z to 11:17:47Z)
  gave outcome `completed`.
- `python3 -m research.experiments.exp_0038_recovery_drill --json orchestrator/state/s45_drill_all.json`
  (to 11:18:16Z) ran all four points. Summary:

| Kill point | Killed at | Resume | State sessions | Ledger rows (session numbers) | Remote = HEAD | tbs-cycle-01 local / remote / in state | Pauses |
|---|---|---|---|---|---|---|---|
| session | 7,200 s | completed | 1 to 7 | 1 to 7 (8 agent calls) | yes | yes / yes / yes | runner_not_running |
| gates | 7,200 s | completed | 1 to 7 | 1, 2, **2**, 3 to 7 | yes | yes / yes / yes | runner_not_running |
| push | 7,200 s | completed | 1 to 8 | 1 to 8 | yes | yes / yes / yes | runner_not_running |
| checkpoint_tag | 14,400 s | completed | 1 to 8 | 1 to 8 | yes | yes / **no** / **None** | none |

**What every drill shares.** All four resumed to `completed`, and the dead process's lock was taken
over (no lock left). There were no uncommitted files, both checkpoints were written, and each
report has one runner block. Every file any agent call wrote is committed: 8 of 8, the killed
session's file included, which a later session's commit carried. tbs-cycle-02 is local and on the
remote in all four.

**The kill at other calls** (11:37Z).
- A scratch script, `orchestrator/state/s45_drill_killat.py` (git-ignored), sets the module's
  `KILL_AT` to 3 and then 4 before calling `drill()` for the session, gates and push points. Its
  core is:

  ```
  for kill_at in (3, 4):
      d.KILL_AT = kill_at
      for point in ("session", "gates", "push"):
          r = d.drill(point)
  ```
- It printed the same pattern at both calls. Every resume completed, remote = HEAD, and 8 work
  files were committed.
  - The gates point duplicates the killed call's session number: `dups [3]` at call 3 and
    `dups [4]` at call 4.
  - The session point loses that call's ledger row (7 rows for 8 calls).
  - The push point loses nothing: 8 rows, and HEAD unpushed at the kill.
- So R1 is not specific to the 2nd session.

`python3 -m unittest tests.test_exp_0038_recovery_drill`: 7 tests, OK, 19.2 s (11:18:55Z).
`git status --short` afterwards showed only this session's new files: the drill leaves nothing in
the working tree.

**Version 2,** `python3 -m research.experiments.exp_0038_recovery_drill --json orchestrator/state/s45_drill_v2b.json`
(11:47:06Z to 11:47:31Z). A first run at 11:42:25Z, before the "work files on remote dev"
observation was added, gave the same values in every other column.
- All five resumes printed `completed`.
- In each, a stale lock of a dead process was taken over, and nothing was left uncommitted.

| Kill point | Branch at end | Remote dev = HEAD | Work files on remote dev | Ledger duplicates | Pauses (s after start) | Cycle 1 active + paused (wall 14,400) | Cycle 1 checkpoint commits | tbs-cycle-01 |
|---|---|---|---|---|---|---|---|---|
| session | dev | yes | 8 | none | [0, 9000] | 9,000 + 9,000 | 1 | pushed, at state's checkpoint |
| gates | dev | yes | 8 | [2] | [0, 9000] | 9,000 + 9,000 | 1 | pushed, at state's checkpoint |
| push | dev | yes | 8 | none | [3600, 9000] | 12,600 + 5,400 | 1 | pushed, at state's checkpoint |
| checkpoint_tag | dev | yes | 8 | none | [14400, 16200] | 14,400 + 0 | **2** | **local only, state None, not at state's checkpoint** |
| candidate | **candidate/c01-s0002** | **no** (remote dev = stale local dev) | **1** | [2] | [0, 9000] | 9,000 + 9,000 | 1 | pushed, but on the candidate branch's history |

`python3 -m unittest tests.test_exp_0038_recovery_drill`: 11 tests, OK, 24.6 s (11:43:38Z to
11:44:02Z). `git status --short` showed only this session's files.

## Findings (for the owner: runner changes)

1. **R1: a kill during gating reuses a session number in the ledger.**
   - **Observed:** the ledger ends with session 2 twice.
   - **Why.** `_one_session` increments `session_counter` in memory (`orchestrator/runner.py` line
     373), then writes the session file and appends the ledger row (lines 382 to 390) before gating.
     It saves state only after `integrate` (line 411). A kill in between leaves the ledger row on
     disk while the state file still holds the old counter, so the resumed runner gives the next
     session the same number.
   - **The token total is right**, because both rows were real calls. But anything keyed by
     session number now sees two sessions as one: `TokenLedger.for_cycle`, `exp_0031_ledger_check`
     and the cycle report's session table.
   - **Wider than first stated** (review D7, observed by the Reviewer):
     - the resumed session's `sessions/session_0002.json` overwrites the killed one's;
     - `cycle_01.json` counts 4 sessions in its tokens but lists 3;
     - the killed call's work is committed under the next session's "verified progress" commit.
   - **A fix to consider:** save state right after the counter is incremented, so a number is never
     reused. Or give each ledger row a unique key, such as run id, session and start time.
   - The `candidate` point shows the same duplicate, because it is killed after the ledger append
     too.
2. **R2: a kill between creating and pushing a cycle tag leaves the tag local-only, for good.**
   - **Observed:** `tbs-cycle-01` exists locally, is not on the remote, and the state records
     `tag: None`. The resume completed and pushed every commit.
   - **Why.** On the resume, `checkpoint_cycle(1)` runs again. `Git.create_tag` returns False when
     the tag exists locally or remotely (`orchestrator/gitops.py` lines 145 to 148), so the local
     tag is never pushed. The event text says "tag exists or failed (not overwritten)".
   - **From the code, not drilled:** a tag whose push fails raises `GitError`, which
     `checkpoint_cycle` catches before marking the cycle `checkpointed` (runner lines 527 to 532),
     so a failed tag push is never retried either. Directive rule 4 asks for the tag, pushed.
   - **A fix to consider:** when the tag exists locally but not on the remote, push it. That moves
     no tag, so it is not an overwrite. And retry an unpushed tag the way `pending_push` retries
     the branch.
   - **Wider than first stated** (review D5, observed in version 2):
     - the resume re-runs `checkpoint_cycle(1)` and makes a second "Cycle 1 checkpoint" commit;
     - the local-only tag points at the first checkpoint commit, while the state's
       `checkpoint_commit` is the second;
     - the re-run `cycle_01.json` names the first checkpoint commit as its work commit.
3. **R3 (new, review D1): a kill on the failing-gates path leaves the runner on the candidate
   branch for the rest of the run.**
   - **Observed in version 2.** The resume completes on `candidate/c01-s0002`. Sessions 2 to 7 and
     both checkpoints are committed there, and the remote dev branch keeps only session 1's work
     (`work/call001.txt`).
   - **Why "verified" looks fine.** Every push "verifies" because it pushes the dev ref, which did
     not move (`gitops.py` line 121 reads the branch's sha when HEAD is elsewhere). Both tags are
     pushed, on the candidate branch's history.
   - **Why.** `commit_to_candidate` returns to the dev branch only in a `finally`, which a real kill
     does not run, and `Runner.run` never checks the branch on resume.
   - **A fix to consider:** on resume, `ensure_branch(cfg["branch"])` before anything else, keeping
     any uncommitted work. The window is short (one add and commit), but the loss is silent.
   - **Version 3 (runner session 49):** the real restart already makes that call
     (`orchestrator/runner.py` lines 617 to 619), and the drill now does too. This observation is
     no longer produced (see the update at the top of this record).
4. **R4 (new, review D2; from the code, not drilled): a kill during a session leaves an orphaned
   agent.**
   - **How.** The agent runs with `start_new_session=True` (`orchestrator/agent.py` line 104), and
     its timeout is enforced only by the runner's `communicate(timeout=...)` (lines 107 to 110).
   - **What follows.** A killed runner leaves `claude -p` running with no time limit. It keeps
     editing the tree, and its tokens never reach the ledger. After the restart, the resumed runner
     starts a second agent in the same tree, because the run lock covers only the runner.
   - **A fix to consider:** record the agent's pid or process group in the state, and on resume
     stop or wait for it before starting a session.
   - The drill's stand-in agent finishes before its kill, so the "session" point models only an
     agent that has already exited.
5. **R5 (new, review D3): the resume pause starts at a stale heartbeat.**
   - **Why.** `last_heartbeat` is set in memory at the top of each loop pass (`runner.py` line
     268), and reaches disk only with later saves. So at a kill, the heartbeat on disk is from the
     start of the previous session's loop pass.
   - **Observed in version 2:** the session, gates and candidate points record the pause
     [0, 9000] after a 30-minute outage, which covers completed session 1, [0, 3600]. The Reviewer
     saw the event text "runner was not running for 2.17h" in version 1, with its 10-minute
     outage.
   - The push point records [3600, 9000], which overlaps session 2, still counted as active.
   - In cycle 1, active plus paused time is 18,000 s against a 14,400 s wall (12,600 + 5,400 at the
     push point).
   - Paused time therefore over-counts after a hard kill: the directive's "interruptions are
     recorded as paused time" holds, but with too long an interruption.
   - **A fix to consider:** save the heartbeat with the state at the top of each loop pass, or
     start the pause at the latest session's end time.
6. **A kill during a session loses that session's ledger row** (with the stand-in agent). There
   are 8 agent calls and 7 rows. Its work is not lost: it was committed with the next session. With
   a real agent, see R4.
7. **A kill between commit and push loses nothing,** but not through the retry that ADR-0005 line
   322 names (review D6). The flag `pending_push` is false on disk at the kill, because only a
   failed push sets it. The commit goes out with the next session's ordinary push.
8. **Downtime up to `heartbeat_gap_seconds` (600 s) counts as active time.**
   - In version 1, the `checkpoint_tag` drill's 10-minute outage was exactly the gap and recorded
     no pause.
   - With version 2's 30 minutes, that point records exactly the outage, [14400, 16200]. Its
     heartbeat was fresh, because a save came moments before the kill.
   - The configured tolerance is not a defect.

## Review

- **The run.** A fresh general-purpose subagent was launched at about 11:34Z. It reported at about
  11:41Z: 112,033 tokens, 33 tool uses, 475 s.
- **What it found.** 9 issues: D1 and D2 high, D3 to D5 medium, D6 to D9 low. The full text and
  the Developer's response, finding by finding, are in `research/experiments/EXP-0038/review.md`.
- **What it confirmed.** All four original kill points are where the drill says, and the drill
  leaves the real repository, ledger, lock, working directory and environment unchanged, apart
  from the signal handlers (D9, now fixed).
- **What it reproduced independently:** R1, R2, the session kill's lost row, the push kill's
  recovery, the pauses and the lock takeover.
- **Its method.** It drilled D1 (the candidate kill) itself, read D2 from the code, and found D8 by
  running the tests on a drill with no downtime and a lock naming pid 0: all 7 passed.
- **The response.** Version 2 answers D1, D3 to D5, D8 and D9 in code and tests, and records D2,
  D6 and D7. Version 2 has had no second review.

## Limits

- **In-process, not a real process kill.** `Kill` stops Python at a chosen line. The drill restores
  the state file and the lock as a SIGKILL would leave them, but it cannot model a kill in the
  middle of a file write. `atomic_write_json` uses `os.replace`, and the ledger's append is not
  atomic. The subprocess drill is the owner's.
- **Stand-ins.** The agent, the gates and the remote (a local bare repository) are stand-ins. Real
  gates take minutes, so a real kill is more likely during gating than this drill's timing
  suggests.
- **One kill per drill, at one call.** Each drill kills at one call (the 2nd session, gating, push
  or candidate commit, or cycle 1's tag), not at every point. The scratch rerun at calls 3 and 4
  (version 1) showed the same pattern.
- **Not modelled.** A kill inside a git command, a kill in the middle of a file write, and a real
  agent outliving the runner (R4).
- **R1, R2, R3 and R5 are pinned as observed** in the tests. A runner fix flips those assertions,
  which is intended.
