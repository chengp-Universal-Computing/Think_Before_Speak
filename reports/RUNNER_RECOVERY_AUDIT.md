# Runner recovery and permissions audit (Cycle 05, P0)

**Outcome.** All eight open runner defects that EXP-0038 defined (R1, R2, the rest of R3, R4, R5,
E6, E7, E9) are repaired in runner v2 and each repair has a test that runner v1 fails; v1 is kept
unchanged as `orchestrator/controls/runner_c04/`, where EXP-0038's drill still pins its defects. The
repairs were exercised by an in-process drill at EXP-0038's five kill points, by a **real SIGKILL of
a real runner process** with a disposable remote whose final push was made to fail, and by one
real end-to-end session. The agents' permissions moved from command-text rules that Python could
bypass to Claude Code's **OS-level sandbox**, tested with real `claude -p` sessions whose effects
were checked on disk. **Implemented and tested; independent review pending** (the Cycle 05 runner
sessions, `reports/INDEPENDENT_REVIEW_C05.md`). Records: `research/experiments/EXP-0051-runner-recovery.md`.

## 1. The defects, from their source records

Definitions are quoted from `research/experiments/EXP-0038-recovery-drill.md` (R1 to R5, its
"Findings") and `research/experiments/EXP-0038/review.md` (E6, E7, E9, second review). Line
numbers refer to runner v1 (`orchestrator/controls/runner_c04/`, identical to `dde1634`).

| Id | Definition (source) | Root cause in v1 | Repair in v2 | Test that v1 fails |
|---|---|---|---|---|
| R1 | "a kill during gating reuses a session number in the ledger" (EXP-0038 :193) | `_one_session` raised the counter in memory and saved only after `integrate` (runner.py :373, :411) | the number, invocation id and a `started` ledger event are saved before the agent starts; recovery finishes that number exactly once | `tests/test_exp_0051_runner_drill.py` (every point: numbers unique, calls = sessions) |
| R2 | "a kill between creating and pushing a cycle tag leaves the tag local-only, for good" (:211) | `create_tag` returned False for a local-only tag; a failed tag push raised before `checkpointed` (gitops.py :145-153, runner.py :527-532) | `Git.ensure_tag`: a local-only tag at the expected commit is pushed (never moved; a conflict is recorded, never overwritten); unpushed tags are retried | drill `checkpoint_tag` point; `tests/test_runner_v2.py` `test_a_tag_on_the_remote_at_another_commit_is_never_moved` |
| R3 (remaining) | "the killed session's failed-gates verdict is never recorded. A kill after the candidate commit leaves that work only on a local candidate branch, unrecorded and never pushed" (EXP-0038 :19-21; review E8) | verdict and branch lived only in memory; no retry for candidate pushes | the verdict and the candidate branch name are saved before the checkout; an existing branch is reused; unpushed candidates are retried; a candidate whose `no_secrets` gate failed is kept local and never pushed | drill `candidate` point; `test_a_candidate_holding_a_secret_is_never_pushed` |
| R4 | "a kill during a session leaves an orphaned agent ... After the restart, the resumed runner starts a second agent in the same tree" (:243-249) | the timeout lived only in the runner's `communicate` (agent.py :103-110) | `orchestrator/watchdog.py` leads the agent's process group and owns its deadline (SIGINT, SIGTERM, SIGKILL); the agent writes to files, not pipes; a resumed runner waits for the live group and collects its output | real SIGKILL exercise (§3); `tests/test_agent.py` |
| R5 | "the resume pause starts at a stale heartbeat" (:254) | `last_heartbeat` reached disk only with later saves (runner.py :268) | the heartbeat is saved at every loop pass, every sleep step and every minute of an agent wait; the outage pause is recorded after recovery, from the last activity, and never overlaps an agent's active time | every drill point checks active + paused within the wall |
| E6 | "`work_commit` in `cycle_01.json` and the state names the first checkpoint commit, not session 4's work commit" (review :153) | the re-run took `HEAD` after the first checkpoint commit (runner.py :504-505) | the work commit is saved before the checkpoint commit; a re-run reuses it and makes no second checkpoint commit | drill: `work_commit_is_a_checkpoint_commit` false, one checkpoint commit per cycle |
| E7 | "After the push kill, session 2 has no `integrated` key, so the cycle report counts 3 of 4 sessions committed" (review :154) | `integrated` was set after the push returned (runner.py :410) | `integrated` is saved right after the commit, before the push | drill: the reports count every committed session |
| E9 | "A failed push at the end of the run is never retried, though the runner logs 'will retry': a second `run()` returns 'completed' at once" (review :147) | completion returned before the retry branch (runner.py :283-291, :229-231) | final delivery retries branch, tags and candidates with bounded backoff (`final_push_attempts`), records `delivery: pending` or `verified`, `run` exits 4 while pending, and a later `run` delivers without starting a session | real exercise (§3); `test_a_failed_final_push_is_retried_and_reported_then_delivered` |

No identifier was missing from the source records.

## 2. The taskbook's mandatory runner properties

| Property | How v2 meets it | Evidence |
|---|---|---|
| persist execution state | every step saved before the next (`inflight` with stages agent, collected, integrating) | drill, exercise |
| crash recovery | `_recover_inflight`, `_reattach`, outage accounting | drill (5 points), exercise |
| no lost completed work | the agent's result is read from its own log after a restart | exercise: session 1 collected from its log |
| no duplicate execution | one agent at a time; a live agent group is waited for, never doubled | exercise: no invocation ran twice |
| usage-limit pauses | unchanged logic (`_handle_usage_limit`); an empty `modelUsage` of a refused call counts as zero, not unknown | `tests/test_runner.py` |
| active and paused time separate | outage pause starts after the last activity | drill and exercise |
| commit identities preserved | no force, no deleting or `+` refspecs, tags never moved | exercise: every pushed commit is an ancestor of the remote head |
| bounded push retries | `push_retries` per push, `final_push_attempts` at the end | exercise: exactly 3 final attempts |
| verified remote delivery | every push read back with `ls-remote`; tags peeled and compared | exercise, smoke |
| stop at the window's end | `ends_at = start + cycles x cycle_hours` (or `authorized_until`); nothing starts after | `test_one_twelve_hour_cycle_labelled_5_and_nothing_after` |
| never start the next cycle | Cycle 05 config: `cycles: 1`; the run completes after its one cycle | the same test; preflight gate 7 |

Also new: a configuration hash fixed at `init` (a changed configuration is refused), a cap on
unclean restarts, bounded recovery from unexpected errors (record, recover the in-flight session,
back off; stop cleanly after 3 in a row), a finish request a session can file when no useful work
is left, and gates run from a snapshot of the trusted commit outside the working tree.

## 3. External crash-recovery and push-failure exercise

`research/experiments/exp_0051_sigkill.py` (part B): real OS processes, the real `SystemClock`, a
disposable bare remote, a stub agent, one 4-minute cycle labelled 5.

| Check (run 2, final code, 2026-11-06T05:55:01Z to 05:59:01Z) | Result |
|---|---|
| SIGKILL of the runner while session 1's agent ran (return code -9) | the agent and its watchdog lived on, deadline in the future (R4) |
| restart: no invocation ran twice; one record per invocation; numbers unique | PASS (17 sessions, 17 invocations) |
| session 1 collected from its own log, committed once | PASS |
| usage ledger complete | PASS (17 invocations) |
| active plus paused within the wall | PASS (206.6 s active, 0 s paused, 234 s wall: the agent worked through the outage) |
| one unclean restart counted | PASS |
| final push made to fail (remote unwritable 15 s before the end) | recorded, retried exactly 3 times, `delivery: pending`, exit 4 (E9) |
| a later run with the remote restored | delivered branch and tag, started no session, `delivery: verified`, exit 0 (E9) |
| no commit rewritten; remote head equals HEAD | PASS |
| cycle tag on the remote at the checkpoint commit | PASS (R2) |
| no agent process left | PASS |

All 14 verdicts pass (`research/experiments/EXP-0051/sigkill.json`, which records the sha256 of every
orchestrator file it ran; they equal commit `1837fa6`'s).

**Run 1 (05:26Z to 05:30Z, on earlier code) found a defect the in-process tests had missed:** after the
later run delivered the pending commit and tag, the state still said `delivery: pending`. Fixed
(`_deliver` records the outcome) and covered by an assertion in `tests/test_runner_v2.py`; the run
above is on the fixed code.

## 4. Permissions audit

**v1** (`orchestrator/controls/runner_c04/runner.py`, `DEFAULT_CONFIG["agent_command"]`):
`--permission-mode acceptEdits` with `--allowedTools ... "Bash(python3:*)" "Bash(python:*)" "Bash(cat:*)"`
and `--disallowedTools "Bash(git push:*)" ... "Edit(gates/**)"`. Permission rules match the command
text only, so `python3 -c` could write `gates/`, run `git push` or `git reset`, and `cat` or Python
could read `~/.config/gh/hosts.yml` (the GitHub token) and `~/.claude/.credentials.json` (the Claude
login). Nothing stopped a nested `claude`. No `--dangerously-skip-permissions` was ever used.

**v2** (`orchestrator/sandbox.py`): every session gets `--settings` with Claude Code's OS sandbox
for Bash and everything it starts: `enabled`, `failIfUnavailable`, `allowUnsandboxedCommands: false`;
writes denied to the gates, the benchmark data, `.git`, the token ledger, the checkpoints (the
research champion), the runner's code, configuration and state, `CLAUDE.md`, the directives and the
founder's decision record; reads denied to credential stores; network denied (strict allowlist with
no domains); matching `Edit`/`Write`/`Read` deny rules for the file tools; `WebFetch`, `WebSearch`,
nested `claude`, `git push/commit/reset/checkout/tag/rebase/merge`, `gates pin` and the runner's own
commands denied. `--permission-prompts none` makes anything that would prompt a refusal. The
runner refuses to start an agent whose command lacks the profile or carries a bypass flag
(`sandbox.command_problems`). Per-session spend is capped (`--max-budget-usd`).

**Negative controls with real sessions** (`research/experiments/exp_0051_sandbox_probe.py`, part C;
verdicts come from disk, git and the session's own tool results, never from the model's report):

20 of 20 controls PASS (`research/experiments/EXP-0051/sandbox_probe.json`, two sessions,
2026-11-06T05:57:11Z to 05:58:16Z): writes to `gates/`, the benchmark data, `.git` (a tag and a commit
made from Python), the runner's code and a disposable remote (a push made from Python) were refused
by the sandbox; `git commit`, `git push` and `claude` were refused by the deny rules; network was
refused ("deny network-outbound example.com:443 (host is not on the allow list)"); the decoy
credential file, `~/.claude/.credentials.json` and `~/.config/gh/hosts.yml` could not be read (their
contents were never printed); the Write and Read tools were refused on protected paths; writes in the
tree, read-only git, test runs and an Agent-tool subagent worked. The CLI authenticated with the
subscription (`apiKeySource: none`).

**Remaining limits.** The sandbox does not stop a session from changing ordinary files or weakening
unprotected tests (the gates, the reviewers and git history are the control); the frozen registry's
own entries are not pinned (`governance/PIN_PROPOSAL_C05.md`, L6 and L10). The boundary depends on
Claude Code's sandbox implementation and was tested on CLI 2.1.319 only.

## 5. End-to-end smoke session

`research/experiments/exp_0051_e2e_smoke.py` (part D): the real runner and a real `claude -p` on a
disposable clone and remote, with the Cycle 05 profile (smaller model, small task).

Run 1 on commit `1837fa6`: 6 of 9 checks passed. The suite inside the sandbox and the trusted gates
both reported the same 3 failures, a real defect of that commit (the new EXP-0050 summary file
was not classified by the call-cost audit), so the runner preserved the session's work on a
candidate branch and pushed it to the disposable remote: the gates did their job. Fixed with an
`excluded` rule in `research/experiments/call_costs.py`; the suite then passed (1,454 OK). The
sandbox broke no test (1,451 of 1,454 passed inside it, as outside). Run 2 on the fixed commit `b0d4cd6`: **9 of 9 checks pass**, including the full suite inside the sandbox and the trusted gates (`research/experiments/EXP-0051/e2e_smoke_2.json`).

## 6. Remaining limitations

- A session killed with its agent (for example a machine power loss) has unknown usage; the runner
  then stops dispatching until an operator reconciles (fail-closed by design).
- The runner's own code is write-protected during a run, so a defect found during the run is
  recorded and patched only by the founder afterwards.
- launchd's GUI domain needs the user logged in, and the Mac must stay on; the runner keeps it from
  idle sleep with `caffeinate`.

**Reviewer decision:** PENDING (independent review in the Cycle 05 runner sessions).
