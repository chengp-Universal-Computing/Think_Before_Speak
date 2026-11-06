# Review brief: runner v2 recovery and delivery (topic `runner`)

Read `research/review/c05/BRIEF_COMMON.md` first; it is binding. Topic name for paths: `runner`.
Acceptance gates G03 and G04 (taskbook `docs/directives/v3.1-cycle05.md` §4 and §13).
**Final reply due by 07:40Z.** Permissions and the sandbox are reviewed separately (topic `sandbox`);
leave them out except where recovery depends on them.

## Under review (at bf3ad7f)

- `orchestrator/runner.py`, `agent.py`, `watchdog.py`, `gitops.py`, `state.py`, `clock.py`,
  `supervisor.py`, `preflight.py`; the v1 control `orchestrator/controls/runner_c04/`.
- Tests: `tests/test_runner_v2.py`, `test_runner.py`, `test_agent.py`, `test_gitops.py`,
  `test_supervisor.py`, `test_exp_0051_runner_drill.py`.
- Defect sources: `research/experiments/EXP-0038-recovery-drill.md` and anything the audit cites.
- Evidence: `research/experiments/EXP-0051-runner-recovery.md`, `exp_0051_runner_drill.py`,
  `exp_0051_sigkill.py`, `exp_0051_e2e_smoke.py`, `research/experiments/EXP-0051/*.json`.
- `reports/RUNNER_RECOVERY_AUDIT.md`: every factual claim.
- The live run, read only: `orchestrator/state/runner/runner.log`, `run_state.json`, `sessions/`,
  `launch.json`, and commits `da8aa56` and `bf3ad7f` (in your clone).

## Checks

- **U1 Defects.** For each of R1, R2, R3 (remaining part), R4, R5, E6, E7 and E9: the source definition
  (`path:line`), the repair in the code, and a test that fails without it (mutate a separate copy).
- **U2 Mandatory properties.** The eleven runner properties of taskbook §4: code and test evidence
  for each.
- **U3 Real process kill.** Re-run the SIGKILL exercise as its record documents, in your copy, if it
  can run in the sandbox (temporary repositories and disposable local bare remotes under `$TMPDIR`
  are fine; never the real remote or the real repository). Compare with `EXP-0051/sigkill.json`. Is
  it a real uncatchable kill of a real runner process, not a simulation?
- **U4 Push failure.** A failed final push is recorded; retries are bounded; commits are not rewritten
  or duplicated; remote acknowledgement is verified; persistent failure gives a visible, actionable
  error.
- **U5 Restart and time.** No duplicate execution after a restart; active and paused time kept apart;
  pauses never extend the window; no next cycle is started.
- **U6 The live run.** Do `runner.log` and `run_state.json` show correct behaviour for sessions 1 to 3
  (failure backoff, pause records, the graceful stop, the relaunch and resume)? Record any defect,
  for example the commit titles of `da8aa56` and `bf3ad7f` for sessions that failed authentication
  (`git show --stat` in your clone).
- **U7 Report claims.** Each numeric or factual claim in `reports/RUNNER_RECOVERY_AUDIT.md` (§1 to §3,
  §5, §6): reproduced, not reproduced, or wrong.
