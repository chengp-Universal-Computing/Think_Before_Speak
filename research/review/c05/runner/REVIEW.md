# Independent review: runner v2 recovery and delivery (topic `runner`, Cycle 05)

Reviewer: independent Reviewer context started by runner session 3, 2026-11-06, 06:51Z to 07:40Z.
Brief: `research/review/c05/BRIEF_COMMON.md`, `research/review/c05/runner/BRIEF.md`.

## 1. Verdict

**FAIL.** The eight defects are repaired in code and six of the eight repairs have a test that fails
when they are removed. But a reproduced accounting defect makes paused time wrong after a restart
during a backoff pause (F5, high). The R4 reattach path and the R2 tag retry have no test in the
suite (F6, F7). The live run committed two failed sessions to the official remote as "verified
progress" (F3). The audit's SIGKILL section cites run times and a code provenance that its own
result file contradicts (F1, F2). The real SIGKILL exercise could not be re-run here (U3 UNKNOWN).

## 2. Provenance

- `git archive bf3ad7f | tar -x -C $TMPDIR/c05rev-runner/tree` (exit 0) and
  `git clone -q /Users/user/Think_Before_Speak $TMPDIR/c05rev-runner/clone` (exit 0). The clone's
  `git log -1` printed `bf3ad7f43d256820e6b134964c9786dc3f9c591d Cycle 5 session 2: verified progress`,
  and `git rev-parse bf3ad7f` printed the same sha.
- Orchestrator code drift: `git diff --stat 1837fa6 bf3ad7f -- orchestrator/ ...` shows only
  `orchestrator/supervisor.py` (+2) and the run's ledgers among code files. So the runner code at bf3ad7f
  is 1837fa6's, apart from supervisor.py.
- Mutants: one fresh `git clone` of the clone per mutant under `$TMPDIR/c05rev-runner/mut/<id>`.
- The live run was only read: `orchestrator/state/runner/{runner.log,run_state.json,launch.json,sessions/}`.
  Nothing was written under `orchestrator/state/`, nothing was signalled.
- Environment: `TBS_RUNNER_CHILD=1` and `CLAUDECODE=1` are set in this reviewer's shell.

## 3. Checks

| Id | What was checked | Command or file | Observed result | Outcome |
|---|---|---|---|---|
| U1-src | Source definition of R1, R2, R3 (rest), R4, R5, E6, E7, E9 | `sed -n` on the lines the audit cites | Every quote matches: EXP-0038-recovery-drill.md:193 (R1), :211 (R2), :19-21 (R3 rest), :243-249 (R4), :254 (R5); EXP-0038/review.md:147 (E9), :153 (E6), :154 (E7), :146 (E8). The v1 lines cited (controls/runner_c04 runner.py :373, :411, :527-532, :268, :504-505, :410, :283-291, :229-231; gitops.py :145-153; agent.py :103-110) show the stated root causes | PASS |
| U1-fix | Repair present in v2 | runner.py:687 (R1), gitops.py:168-189 + runner.py:1119-1130, :1054-1062 (R2), runner.py:950, :976, :991-995 (R3), agent.py:213-216 + watchdog.py:62-65 + runner.py:845-873 (R4), runner.py:314-329, :438-471 (R5), :1089-1092 (E6), :963-966 (E7), :400-405, :574-580, :1047-1079, :1257-1260 (E9) | All present | PASS |
| U1-test | A test fails without each repair | `mutants.py` → `mutants.out` (baseline: 59 tests OK) | Killed: R1, R2a (local-only tag pushed), R3a, R3b, R5, E6, E7, E9a, E9b, E9c. **Survived: R2b** (failed tag push not queued for retry; drill + Delivery OK, 10 tests) and **R4** (resumed runner does not wait for the live agent group; all 55 named tests OK) | **FAIL** (R4, R2 retry: F6, F7) |
| U2-1 | Persist execution state | state.py:12-20 (atomic write + fsync + replace); saves before each step; mutants R1, R3b, E6, E7 killed | Holds | PASS |
| U2-2 | Crash recovery | runner.py:826-863; drill at 5 points (`tests_named_clone.out`: 6 drill tests ok) | In-process recovery holds; real kill see U3 | PASS (in-process) |
| U2-3 | No lost completed work | drill `committed_in_state`, `remote_equals_head`; session point "committed once, as itself" | Holds in the drill | PASS |
| U2-4 | No duplicate execution after restart | RunLock state.py:35-57; `_reattach` runner.py:845-863 | Drill holds (stand-in agent, no pid). The real-agent path (wait for a live group) has no test (R4 mutant survives, F6); a kill before `on_spawn`'s save leaves a live agent unwaited (F8, reproduced) | UNKNOWN |
| U2-5 | Usage-limit pauses | runner.py:803-815 (clamped to `ends_at` at :812); `test_usage_limit_pauses_until_reset` ok | Holds | PASS |
| U2-6 | Active and paused time separate | runner.py:356-371, :462-471; `repro_failed_session_and_pauses.out` part B | A runner outage during a recorded backoff pause is recorded as a second pause over the same time; paused time is counted twice: wall 5402 s, active 3602 s, paused 3300 s (union 1800 s); `active + paused <= wall: False` | **FAIL** (F5) |
| U2-7 | Commit identities preserved | gitops.py:39-42, :168-189; `test_force_push_forbidden`, `test_tags_never_overwritten`, `test_a_tag_on_the_remote_at_another_commit_is_never_moved` ok | Holds | PASS |
| U2-8 | Bounded push retries | gitops.py:127-145; runner.py:1047-1073; Delivery test asserts exactly 3 final attempts; E9b killed | Holds | PASS |
| U2-9 | Verified remote delivery | gitops.py:132-137 (ls-remote read-back of the branch), :160-166 and :187-188 (tag read back, peeled); `test_push_failure_is_reported_not_assumed`, `test_commit_excludes_and_push_verifies` ok | Holds | PASS |
| U2-10 | Stop at the window's end | runner.py:267-273, :507-508, :543-544; `test_one_twelve_hour_cycle_labelled_5_and_nothing_after`, `test_authorized_until_cuts_the_window` ok | Holds. Gating and final delivery can still run after `ends_at` (bounded) | PASS |
| U2-11 | Never start the next cycle | config.cycle05.json `cycles: 1`; preflight.py:127; same test | Holds | PASS |
| U3 | Re-run the real SIGKILL exercise | `cd clone && python3 -m research.experiments.exp_0051_sigkill --json $TMPDIR/...` | Printed `refusing inside a runner-managed session`, exit 2 (the script refuses when `TBS_RUNNER_CHILD` is set, exp_0051_sigkill.py:291-293). Not routed around. From the code (exp_0051_sigkill.py:184-190) it SIGKILLs a real `python -m orchestrator run` subprocess, and the recorded file says `p1_returncode -9` with agent and watchdog alive afterwards. Consistent with a real uncatchable kill, but not reproduced here | **UNKNOWN** |
| U4 | Push failure: recorded, bounded, not rewritten, verified, actionable | runner.py:1036-1079, :1257-1260; gitops.py:39-42, :127-145; Delivery tests ok (4); E9a/b/c killed | All five hold for the branch. Tag retry is not tested (F7) | PASS |
| U5 | Restart and time | as U2-4, U2-6, U2-10, U2-11 | No next cycle and window fixed: hold. Duplicate execution: UNKNOWN (F6, F8). Paused time: wrong in a reachable case (F5) | **FAIL** |
| U6 | Live run, sessions 1 to 3 | runner.log (17 lines), run_state.json, `git show --stat da8aa56 bf3ad7f` (clone) | Correct: backoff 300 s then 600 s (config 300, doubling); 2 pause records; graceful stop 06:39:35Z with `restarts: 0`; relaunch 06:41:48Z, "resumed 133s after the last recorded activity" (below the 600 s gap, so no outage pause); the x2 pause held until 06:44:05Z; session 3 in flight (stage agent, watchdog pid recorded, deadline 08:14:05Z). Defects: sessions 1 and 2 (exit 1, ok false, 0 tokens) were gated about 5.5 min each and committed and pushed as "Cycle 5 session N: verified progress", holding only `ledger-run-28617b6b.jsonl` (+1) and `usage-run-28617b6b.jsonl` (+2) (F3). The x1 failure pause 06:28:33Z-06:33:33Z lies inside the gating, which ran to 06:34:02Z (F4) | **FAIL** (F3) |
| U7 | Audit claims §1-§3, §5, §6 | `check_sigkill_claims.out`, the files above | §1: all citations reproduced; "each repair has a test that runner v1 fails": not reproduced for R4 and the R2 retry (F6, F7). §2: the table's evidence exists, but "active and paused time separate" is contradicted by F5. §3: reproduced from the file: -9, 17 sessions / 17 invocations, 3 final attempts, exit 4 then 0, 0 calls in P3, 1 restart, 14/14 verdicts, usage complete. **Wrong**: the run window "05:55:01Z to 05:59:01Z", "05:58:41Z" and "206.6 s" (the file says 06:04:26Z to 06:08:26Z, 06:08:06Z, 206.5 s; F1); "hashes equal commit 1837fa6's" (supervisor.py equals b0d4cd6's; F2). Run 1: not reproducible (no file kept). §1 also: "EXP-0038's drill still pins its defects" reproduced (`tests_exp0038_clone.out`: 15 tests OK against v1). §5: run 1 6/9 and run 2 9/9 match `e2e_smoke.json` / `e2e_smoke_2.json` (05:55:01Z-06:05:32Z, 06:16:08Z-06:26:30Z); the sandboxed suite tails read `FAILED (failures=3, skipped=1)` (run 1) and `OK (skipped=1)` (run 2), as claimed; the totals "1,454" and "1,451 of 1,454" are not in the kept tails (UNKNOWN). §6: fail-closed on unknown usage reproduced (`test_session_point_is_fail_closed` ok); `keep_awake: true` + runner.py:1251-1254 (caffeinate) read; launchd and write-protection limits not checked | **FAIL** (F1, F2) |

## 4. Findings

**F1 (medium). The audit and EXP-0051 describe a SIGKILL run that is not the one in the result file
they cite.** `reports/RUNNER_RECOVERY_AUDIT.md:58,64` and `research/experiments/EXP-0051-runner-recovery.md:40,67,73`
give "run 2, 2026-11-06T05:55:01Z to 05:59:01Z", "At 05:58:41Z" and "active 206.6 s". The only committed
`EXP-0051/sigkill.json` (added in b0d4cd6, unchanged at bf3ad7f) records 06:04:26Z to 06:08:26Z, remote
unwritable at 06:08:06Z, active 206.5 s. Either the cited run's output was overwritten by a later run,
or the prose is wrong. The verdicts (14/14) and the other counts match the file. Reproduction:
`check_sigkill_claims.py` → `check_sigkill_claims.out`. Proposed fix: a new dated note (do not edit
the records) stating that the kept file is the 06:04:26Z run, with its own numbers, and that the
05:55Z run's output was not kept.

**F2 (low). "sha256 of every orchestrator file ... equal commit 1837fa6's" is not exact.** Of the 14
recorded hashes, 13 equal 1837fa6's. `supervisor.py`'s equals b0d4cd6's (and bf3ad7f's), so the run
used an uncommitted supervisor.py while `code_under_test` says 1837fa6. No effect on the exercise,
which does not use the supervisor. Reproduction: `check_sigkill_claims.out` (last three lines).
Proposed fix: the exercise should record `git status --porcelain -- orchestrator/` and refuse, or flag
the run, when the tree is dirty; correct the statement in a dated note.

**F3 (medium). A session that fails is still gated and committed as "verified progress", and counted
as committed.** In the live run, sessions 1 and 2 failed authentication (exit 1, `ok: false`, 0 tokens,
about 2 s). Each was then gated for about 5.5 minutes and committed and pushed to the official remote
as `da8aa56` / `bf3ad7f` "Cycle 5 session N: verified progress". The commits hold only the runner's own
ledger rows, and the session records say `integrated: committed`, so the cycle report
(runner.py:1140) will count them among the sessions "committed after passing gates". Cause:
`_one_session` integrates whatever changed, whatever the result (runner.py:708-709). The runner's own
ledger appends always make the tree dirty, so `no_changes` (:941-945) never applies. The default title
is "verified progress" (:961). Reproduction: `repro_failed_session_and_pauses.py` part A (4 failed
sessions → 4 "verified progress" commits holding only ledger files; report line
"Sessions: 4 (4 committed after passing gates)"). Proposed fix: in `_integrate_session`, when the
session is not `ok` and the only changes are the run's ledger files, skip the gates and record
`integrated: "failed_no_work"` (the ledger rows go with the next commit or a checkpoint). Never use
the "verified progress" title for a session that is not `ok`. Count only `ok` committed sessions in
the report.

**F4 (low). A failure-backoff pause is recorded over time the runner spends gating.** `_after_session`
records the pause `[now, now + wait]` (runner.py:794-796) before integration (:709). Live: pause
06:28:33Z-06:33:33Z while the gates ran until 06:34:02Z, so time the runner was working is recorded
as paused, and the 300 s backoff did not delay session 2 (started 06:34:03Z). Reproduction:
`run_state.json` pauses and runner.log lines 4-8 (read only). Proposed fix: set `paused_until` and
record the pause after integration, starting at its end.

**F5 (high). Paused time is counted twice when a runner outage overlaps a recorded backoff pause.**
`_record_outage` (runner.py:462-471) appends a `runner_not_running` pause from the last activity
without regard to pauses already recorded, and `cycle_accounting` (:364-371) sums the intervals.
After a stop or kill during a failure or usage-limit backoff, with a restart more than
`heartbeat_gap_seconds` later (600 s in config.cycle05.json), the overlap is counted twice. Then
active + paused exceeds the wall, against the runner's own claim (runner.py:29-30) and the taskbook's
crash-recovery requirement that elapsed active and paused time remain correct (§4, item 8; property 6).
The live run escaped it only because the relaunch came 133 s after the stop. Usage-limit pauses
(up to 5 h) make the case likely. Reproduction: `repro_failed_session_and_pauses.py` part B (pauses
2-1802 s and 2-1502 s; wall 5402 s, active 3602 s, paused 3300 s, union 1800 s;
`active + paused <= wall: False`). Proposed fix: in `_record_outage`, subtract the parts of
`[start, now]` already covered by recorded pauses (or end the backoff pause at the outage start), and
sum the union of pause intervals in `cycle_accounting`. Add a test: a failure backoff, a stop, and a
relaunch after more than `heartbeat_gap_seconds`, asserting active + paused <= wall.

**F6 (medium). R4's reattach, the step that prevents a second agent after a restart, has no test in
the suite.** The mutant `if pid and self._is_our_watchdog(pid, inf):` → `if False:` (runner.py:848) survives all 55 tests of the six
named modules (`mutants.out`, R4). The drill uses a stand-in `session_fn` without a pid, and
`tests/test_agent.py` tests the watchdog's deadline, not the resume. The only evidence is the external
SIGKILL exercise, which is not in the suite and could not be re-run here (U3). The audit's "each
repair has a test that runner v1 fails" is therefore not reproduced for R4. Proposed fix: a unit test
that starts a real watchdog group with a short stand-in command, writes `inflight` with its pid, calls
`_recover_inflight`, and asserts that it returns only after the group ends and collects its result.
Also a pid-reuse case (`watchdog.json` naming another pid).

**F7 (medium). R2's "unpushed tags are retried" has no test.** The mutant that drops the
`pending_tags` entry after a failed tag push (runner.py:1130) survives the drill and the Delivery
tests (`mutants.out`, R2b). `test_a_failed_final_push_is_retried_and_reported_then_delivered` makes
the tag push fail but never checks the tag on the remote, so the run reports `delivery: verified`
while `tbs-cycle-01` is missing there. Proposed fix: in that test, assert that `pending_tags` is
non-empty after the first run, and that `refs/tags/tbs-cycle-01^{commit}` on the remote equals the
recorded checkpoint commit after the second.

**F8 (low). A kill between the watchdog's spawn and `on_spawn`'s save leaves a live agent that the
resumed runner does not wait for.** `inflight` gets its `pid` only in `_on_spawn` (runner.py:713-717),
after `Popen` (agent.py:213-216). In that window the state on disk has stage `agent` and no pid.
`_reattach` (runner.py:847-863) then returns at once, though the watchdog has already written its pid
to `watchdog.json` in the log directory (watchdog.py:62-65). The resumed runner would integrate a
half-done tree and start a second agent beside the first. The window is milliseconds wide.
Reproduction: `repro_r4_unsaved_pid.py` → `.out`: "_reattach returned after 0.0s; agent group still
alive afterwards: True". The positive control, with the pid saved, could not run here: `_is_our_watchdog`
calls `ps`, which the reviewer's sandbox refuses ("Operation not permitted: 'ps'"). Proposed fix: when
`inflight` has no pid, read `watchdog_pid` from `log_dir/watchdog.json` and apply the same
`_is_our_watchdog` check before deciding that no agent is running.

## 5. Commands run (exit codes)

| Command | Exit |
|---|---|
| `git archive bf3ad7f \| tar -x -C $TMPDIR/c05rev-runner/tree`; `git clone -q ... clone`; `git log -1` | 0, 0, 0 |
| `git diff --stat 1837fa6 bf3ad7f -- orchestrator/ research/experiments/exp_0051_sigkill.py tests/` (clone) | 0 |
| `python3 -m unittest tests.test_runner_v2 tests.test_runner tests.test_agent tests.test_gitops tests.test_supervisor tests.test_exp_0051_runner_drill` in the archive tree | 1: 55 tests, 1 error, `Controls.test_the_v1_control_is_byte_identical_to_dde1634` (needs git history: `git show dde1634:...` exit 128 in a non-repository) |
| the same, `-v`, in the clone → `tests_named_clone.out` | 0: `Ran 55 tests in 117.056s`, `OK` |
| `python3 -m research.experiments.exp_0051_sigkill --json $TMPDIR/c05rev-runner/sigkill_rerun.json` (clone) | 2: `refusing inside a runner-managed session` |
| inline hash/field comparison of `sigkill.json`, then `check_sigkill_claims.py` → `.out` (clone) | 0, 0 |
| `python3 research/review/c05/runner/mutants.py` → `mutants.out` | 0 (baseline OK, 59 tests; 10 killed, 2 survived) |
| `repro_failed_session_and_pauses.py` → `.out` (tree) | 0 |
| `repro_r4_unsaved_pid.py` → `.out` (tree; first run's cleanup hit `os.killpg` EPERM, second run's positive control hit `ps` EPERM) | 1, 1 |
| `python3 -m unittest tests.test_exp_0038_recovery_drill` (clone) → `tests_exp0038_clone.out` | 0: `Ran 15 tests in 27.538s`, `OK` |
| field extraction from `e2e_smoke.json`, `e2e_smoke_2.json`; `config.cycle05.json` values (tree) | 0 |
| reads of `orchestrator/state/runner/{runner.log,run_state.json,launch.json}`, `ls sessions/ agent/` | 0 |
| `git show --stat da8aa56`, `git show --stat bf3ad7f` (clone) | 0 |

Notes. The reproduction scripts and the test suite remove `TBS_RUNNER_CHILD` only inside their own
Python process, for an in-process runner object on a temporary repository, as `tests/test_runner_v2.py`
`Base.setUp` and the drill do. No runner process, no agent and no `claude` were started, and the
SIGKILL exercise's top-level refusal was left in place.
