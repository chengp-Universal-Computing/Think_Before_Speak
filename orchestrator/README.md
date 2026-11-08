# TBS runner (v2, Cycle 05)

Runs authorized development cycles as a sequence of bounded Claude Code sessions (`claude -p`),
one at a time, from a supervisor that outlives any terminal. The 48-hour run's runner (v1) is kept
unchanged in `controls/runner_c04/`; `research/experiments/EXP-0051-runner-recovery.md` lists what v2
repairs (EXP-0038's R1 to R5, E6, E7, E9) and how each repair is tested.

## Cycle 05: the one authorized 12-hour cycle

```bash
python3 -m orchestrator.preflight --config orchestrator/config.cycle05.json      # the 9 mandatory gates
python3 -m orchestrator --config orchestrator/config.cycle05.json init           # fixes start, window, commit, config hash
python3 -m orchestrator.supervisor install --config orchestrator/config.cycle05.json   # launchd job, starts now
python3 -m orchestrator.supervisor status                                        # job pid + runner status
python3 -m orchestrator.supervisor stop                                          # graceful, after this session
python3 -m orchestrator.supervisor stop-now                                      # SIGTERM: end the turn, integrate, exit
python3 -m orchestrator.supervisor uninstall                                     # after the run has ended
tail -f orchestrator/state/runner/runner.log                                     # the runner's log
```

`config.json` is the 48-hour run's configuration and is not used for Cycle 05. The runner refuses
to `run` with a configuration that differs from the one hashed at `init`.

## What it does each loop

1. Works out the cycle and phase from wall-clock time since the recorded start. The window ends at
   `start + cycles * cycle_hours` (or `authorized_until`); after it nothing starts, ever.
2. At a cycle boundary: gates and commits outstanding work, pushes, writes
   `orchestrator/checkpoints/cycle_0N.json` and the runner block of the cycle report, commits and
   pushes that, and makes sure tag `tbs-cycle-0N` is on the remote at the checkpoint commit (a tag
   is never moved).
3. Starts one session under `watchdog.py` (its own process group and deadline), with the sandbox
   profile (`sandbox.py`), the cycle goals, time, usage so far and the previous session's handoff.
   The agent's output goes to files in `orchestrator/state/runner/agent/sNNNN/`.
4. Records the session's usage in `orchestrator/token_ledger/usage-<run_id>.jsonl` (`usage_ledger.py`):
   final from the CLI's cumulative `modelUsage`, partial (a lower bound) or unknown otherwise.
   While any usage is unknown, no new session starts (fail-closed).
5. Runs the trusted gates from a snapshot of the trusted commit, outside the working tree. Passing
   work is committed and pushed, and the push is read back from the remote. Failing work goes to
   a `candidate/*` branch (kept local if a secret was found).
6. Every step is saved before the next, so a killed runner resumes each session exactly once.

## Safety limits

- One agent at a time; its deadline is enforced by the watchdog even if the runner dies; SIGINT
  first, so the CLI still prints its final usage.
- Agents get `TBS_RUNNER_CHILD=1`; a runner, a pin or a supervisor command refuses to run inside one.
- Agent Bash runs in Claude Code's OS sandbox: no network, no writes to the gates, the benchmark
  data, `.git`, the ledger, the checkpoints or the runner's own files and state, no reads of
  credential stores (`sandbox.py`; tested with real sessions by `exp_0051_sandbox_probe.py`).
- Usage limits are waited out, never bypassed. `ANTHROPIC_API_KEY` set means refusal unless
  `allow_api_key` is true. Per-session spend is capped (`max_budget_usd_per_session`).
- It never force-pushes, never deletes or moves refs, never touches `main`.
- Pending pushes are retried with bounded backoff at the end; if the remote is still behind,
  `run` exits 4 and a later `run` delivers without starting a session.
