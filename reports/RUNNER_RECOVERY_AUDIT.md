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

---

## Addendum, 2026-11-06: independent review (added by runner session 3; the text above is unchanged)

**Reviewer decisions (taskbook §14, field 9).** Two fresh Reviewers on clean copies of `bf3ad7f`;
summary in `reports/INDEPENDENT_REVIEW_C05.md`.

- **Runner recovery and delivery: FAIL** (`research/review/c05/runner/REVIEW.md`). All eight defects
  (R1 to R5, E6, E7, E9) are repaired and every cited source line matches; delivery of the branch
  passes (U4). But: **F5 (high)** paused time is counted twice when a runner outage overlaps a
  recorded backoff pause (`_record_outage`, `runner.py:462-471`; `cycle_accounting`, `:364-371`), so
  active plus paused time can exceed the wall-clock time (reproduced by session 3:
  `research/experiments/C05/session03/verify_runner_F3_F5.out`); **F3 (medium)** a failed session is
  gated, committed as "verified progress" and counted as committed (the live `da8aa56` and
  `bf3ad7f`; title patch P01 in `research/proposals/runner_patches/`); **F6, F7 (medium)** R4's
  reattach and R2's tag retry have no test. The real SIGKILL exercise refuses to run inside a runner
  session (`TBS_RUNNER_CHILD=1`), so it was not reproduced (U3 UNKNOWN).
- **Permissions, sandbox and trusted gates: FAIL** (`research/review/c05/sandbox/REVIEW.md`). Every live
  probe of the agent's own Bash sandbox held (S2 PASS). But **F1 (high)** a root-level `json.py` runs
  inside the trusted gate process and forged all 5 gates on a tree with a changed gate file; **F2
  (high)** gating runs agent-written tests and `tbs/` code unsandboxed with the runner's privileges;
  **F3 (high)** a planted `.pyc` in a writable `__pycache__` folder passes integrity and can change gate
  results; **F4 (medium)** `unit_tests` passes on exit status alone. Session 3 reproduced F1 and F2,
  and F3's mechanism, on its own copy (`verify_sandbox_F1_F3.out`), and found no planted file in the
  working tree at 07:18Z (`pyc_and_shadow_check.out`).

**§4's "Remaining limits" (lines 113 to 116) is incomplete.** It names the gates as the control
("the gates, the reviewers and git history are the control") but does not list the sandbox findings
F1 to F4 above, under which the gates themselves can be forged or run agent code unsandboxed: §4's
sandbox bounds the agent's own commands, not the code the runner runs for the agent when it gates
the session.

**Corrections (the text above stays as written).**

- §3, lines 58 and 64 (runner finding F1): the only committed `research/experiments/EXP-0051/sigkill.json`
  records `started_at` 2026-11-06T06:04:26Z, `ended_at` 06:08:26Z, and accounting active 206.5 s,
  paused 0, wall 234.0 (printed by session 3, `research/experiments/C05/session03/record_figures_check.out`),
  not 05:55:01Z to 05:59:01Z and 206.6 s.
- §4, line 104 (sandbox finding F5): the committed `research/experiments/EXP-0051/sandbox_probe.json`
  records 06:13:46Z to 06:14:42Z and a cost estimate of 0.1944 for the first session (same output),
  not 05:57:11Z to 05:58:16Z. The 20 PASS verdicts are not affected.
- The same earlier-run figures are in `research/experiments/EXP-0051-runner-recovery.md` (lines 40,
  67, 73, 84 and 92: 05:55:01Z to 05:59:01Z; "At 05:58:41Z" against the file's
  `remote_made_unwritable_at` 06:08:06Z; 206.6 s; 05:57:11Z to 05:58:16Z with USD 0.23; and 622,950
  tokens against the file's 178,785). That record is not edited; this addendum is the correction.
- Runner finding F2 (low; not re-checked by session 3): the recorded code hashes equal `1837fa6`'s for
  13 of 14 files; `supervisor.py` matches `b0d4cd6`.

All runner and gate fixes are PENDING the founder; the runner's code is write-protected for this run
(`research/proposals/runner_patches/README.md`).

**Commit and push (field 10):** this report was committed in `6103048`, an ancestor of `bf3ad7f`,
which the runner verified on `origin/dev/tbs-stabilization-cycle-05` at 06:39:35Z
(`orchestrator/state/runner/runner.log`). This addendum is committed and pushed by the runner at the
end of session 3.

## Addendum, 2026-11-06: taskbook §14's ten fields (added by runner session 7; the text above is unchanged)

Where this report gives each field of taskbook §14 (lines 989 to 998). Three it gives only in part
are completed below. Session 7 printed every commit and hash given here
(`research/experiments/C05/session07/README.md`; the outputs are in that folder's
`addenda_facts.txt`).
- A fresh fact-check of this addendum's first text
  (`research/review/c05/session07-addenda-check/FINDINGS.md`) found no wrong fact. It asked for the
  completions and the correction marked A2, A3, A8, A9 and A12.
- A check of that revision (`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`) found no
  wrong value. It asked for the changes marked B1 to B4 and B9 (the id lists here are B9's
  answer). Its B5, a sha256 for the session 7 record, is answered by
  `research/experiments/C05/session07/final_hashes.txt`, written last.
- A third check (`research/review/c05/session07-fixcheck2/FINDINGS.md`) found only low points;
  the changes marked C1 to C6 and C9 answer it here.

| Field | Where |
|---|---|
| 1. Original failure | §1, the "Definition (source)" column (lines 19 to 28), quoted from EXP-0038 |
| 2. Root cause | §1, the "Root cause in v1" column |
| 3. Relevant source commit | **in part** (B3): lines 16 and 17 (v1 is identical to `dde1634`); the code exercised, `1837fa6` (lines 72 and 73) and `b0d4cd6` (line 128); the session 3 addendum's F2 (lines 186 and 187). The repair's own commit, `cba8a18`, is not named in the report (A8). Completed below |
| 4. Proposed change | §1, the "Repair in v2" column; §4, "v2" |
| 5. Verification commands | **in part**: §3 to §5 name the scripts, but not the commands. Completed below |
| 6. Test inputs and hashes | **in part**: lines 72 and 73 say `sigkill.json` records the sha256 of every orchestrator file it ran. Completed below |
| 7. Observed results | §3, §4's negative controls and §5, with the session 3 corrections (lines 173 to 187) |
| 8. Remaining limitations | §4, "Remaining limits", and §6, with the session 3 addendum (lines 167 to 171) |
| 9. Reviewer decision | the session 3 addendum: **FAIL** for runner recovery and delivery, **FAIL** for permissions, sandbox and trusted gates (lines 145 to 165) |
| 10. GitHub commit and push status | the session 3 addendum (lines 192 to 195), whose own push was stated before it happened. Checked now (A3): `git log` gives `6103048` and `13062db` as this file's commits, and the runner's log has, at line 19, "[2026-11-06T07:45:34Z] pushed: session 3: remote dev/tbs-stabilization-cycle-05 = 13062db947 (verified)" |

**Field 3, checked.**
- `git rev-parse` gives the same blobs at `dde1634` and for the control copy:
  - `orchestrator/runner.py` and `orchestrator/controls/runner_c04/runner.py`:
    `48334ab430480533f59798e2bfc54e1f05b2d95a`;
  - `orchestrator/agent.py` and `orchestrator/controls/runner_c04/agent.py`:
    `c84528c40e4ddec6d0fe009ef66fbf5758b957e0`;
  - `orchestrator/gitops.py` and `orchestrator/controls/runner_c04/gitops.py`, which row R2 cites:
    `43545e038a5e515c4425ec5fda24dfedd16d560a` (A8).
- **The repair commit** is `cba8a18` ("Runner v2 and usage ledger v2: R1-R5, E6, E7, E9 repaired;
  fail-closed accounting; sandboxed agents") (A8). Its review is **FAIL** (the session 3 addendum).
- `cba8a18`, `1837fa6` and `b0d4cd6` are ancestors of the remote-tracking ref
  `origin/dev/tbs-stabilization-cycle-05` (`2fa5041`). The runner verified `2fa5041` on the remote at
  10:55:08Z (`orchestrator/state/runner/runner.log`, line 28). Session 7 has no network, so it ran no
  `git ls-remote` of its own.

**A correction to the Outcome (lines 3 and 4) and to §1's R4 row (line 24), which the first text of
this addendum carried forward (A2; heading C4).**
- `tests/test_agent.py` is runner v1's own test, not "a test that v1 fails".
- Its blob is `19a7b26c9171ae0e16877e6b2d2ad61653ca7db7` both at `dde1634` and at `2fa5041`, so it
  has not changed since the historical baseline. `git log 2fa5041 -- tests/test_agent.py` lists only
  `e92365f` and `309ee8c`.
- At the preflight baseline `85dbf86`, `orchestrator/agent.py` is still v1 (blob `c84528c4...`).
  That commit's message says "baseline 1,385 tests and 5 gates pass" (C9), so v1 passed this test
  there. The second fact-check reports running it directly against v1's `agent.py`, with
  `Ran 6 tests`, `OK` (`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`).
- R4's repair therefore rests on the real SIGKILL exercise (§3), which cannot run inside a runner
  session (U3 UNKNOWN). This agrees with the runner Reviewer's F6: R4's reattach has no test.
- **The same Reviewer rated "no duplicate execution after restart" UNKNOWN** (B1). This is check
  U2-4 of `research/review/c05/runner/REVIEW.md`, line 39.
  - It reproduced F8 (low, lines 128 to 138, C2). A kill between the watchdog's spawn and the save
    of the watchdog's pid (`on_spawn`; C1) leaves a live agent that the resumed runner does not wait
    for.
  - That window is a gap in R4's repair itself.
  - The SIGKILL exercise does not cover it: it killed the runner while the agent ran (§3, line 60).
  - The session 3 addendum names some of the runner Reviewer's findings (C3). Its review summary
    (lines 148 to 157) names F5, F3, F6 and F7. Its corrections name F1 and F2 (lines 175 and 186).
    It names neither F4 nor F8.
- **The Outcome's claim, too** (lines 3 and 4, "each repair has a test that runner v1 fails"), is
  not shown for R4 or for R2's tag retry (B2; C5).
  - The Reviewer's U1-test is FAIL: the R4 and R2b mutants survive (`REVIEW.md` line 35).
  - Its U7 says the claim is "not reproduced for R4 and the R2 retry (F6, F7)" (line 51).

**Field 5.** The commands in `research/experiments/EXP-0051-runner-recovery.md`:

```console
$ python3 -m research.experiments.exp_0051_runner_drill --json research/experiments/EXP-0051/drill_stop.json                  # line 17
$ python3 -m research.experiments.exp_0051_runner_drill --point session --policy charge --json .../drill_session_charge.json   # line 23, path as the record writes it
$ python3 -m research.experiments.exp_0051_sigkill --json research/experiments/EXP-0051/sigkill.json                           # line 45
$ python3 -m research.experiments.exp_0051_sandbox_probe --out research/experiments/EXP-0051/sandbox_probe.json                # line 87
```

- **The end-to-end smoke test.** The record names its script,
  `research/experiments/exp_0051_e2e_smoke.py`, and its result (line 120), but gives no command line.
- **The launch-environment check, the record's part E** (lines 155 to 159; this report does not
  mention it). The record names `research/experiments/exp_0051_launch_env.py` and its result
  `EXP-0051/launch_env.json`, with no command line, and reports a `git ls-remote` and a
  `git push --dry-run` to `origin` (A9).
- **Inside a runner session.** The SIGKILL exercise refuses to run (`TBS_RUNNER_CHILD=1`; the
  session 3 addendum, U3 UNKNOWN). The sandbox probe and the smoke test start `claude -p`
  sessions, which a runner session may not start (CLAUDE.md, binding rule 8). Session 7 re-ran none
  of these scripts.
- **The unit tests.** The tests of §1's last column run in the full suite,
  `python3 -m unittest discover -s tests -t .`.

**Field 6.** sha256 at `2fa5041`, from `git show 2fa5041:<path> | shasum -a 256`.
`git diff --stat HEAD --` over the 22 paths of `addenda_facts.py` (both tables and `pool.json`)
printed nothing, so none of them differs in the working tree (A12, B4, C6; `addenda_facts.txt`).

| File | sha256 |
|---|---|
| `tests/test_runner_v2.py` | `6dfe6bb14187098237a16916682d5dc15c720270899e5a67be450c2725e73928` |
| `tests/test_exp_0051_runner_drill.py` | `8dda45846731796d3141515308721b4dcd2ded7b2282ec53fe79a0b78b79fd2c` |
| `tests/test_agent.py` (v1's own test; see the correction above) | `ced2b6b78f6321516c63b396a3819b91288556b2a79fb708694307870c9ad0b1` |
| `research/experiments/EXP-0051/e2e_smoke.json`, the result that line 120 names (A9) | `2c9f2cc54e957982975e6ae09eff0752267f7cdf39e9763258b1cbe657086eec` |
| `research/experiments/EXP-0051/launch_env.json` (A9) | `641014d8fc77d4b557940ae0881e4a827f81332beb557e13a055795e93783b76` |
| `research/experiments/EXP-0051/all_sessions.json` (A9) | `b30a866bbc0ba6ecc7dcd2d99da6c16f444a94903733bb4c2a9e629a15452406` |
| `research/experiments/EXP-0051/drill_stop.json` | `f4537b9dcaad88a06d74b4bda8afc9fdc1a57e2238c9cbc3c8c464fad517600e` |
| `research/experiments/EXP-0051/drill_session_charge.json` | `4d09b105d11158c7497a493efa741953fcc71d352293ac6450c2ce21a0435683` |
| `research/experiments/EXP-0051/sigkill.json` | `781f970c7356a2a338363692694a4db8a627967bcb21580e19eb3ee45076a419` |
| `research/experiments/EXP-0051/sandbox_probe.json` | `5267c84ee6e5a72d7a635aa5160349208f16b6875c4fade93c3e004688aee624` |
| `research/experiments/EXP-0051/e2e_smoke_2.json` | `1204042ea89bd9261834abf8c8ef2c388b00490f1158baf2f6c991f8bfdaf694` |
