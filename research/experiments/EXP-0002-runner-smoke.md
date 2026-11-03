# EXP-0002: Runner smoke test through the real entry point

- Date: 2026-11-03, about 04:21 to 04:25 UTC
- Setup: a clone of the dev branch at `e92365f` in a scratch directory with a local bare remote.
  `orchestrator/config.json` pointed `agent_command` at a stand-in script that prints
  `claude -p --output-format json`-shaped output, so **no model was called and no tokens were spent**.
  Real gates, real git, real system clock.

## Runs

| Session | Stand-in behaviour | Outcome |
|---|---|---|
| 1 | writes a research note, commit title and a TBS handoff packet | all 5 gates passed; committed; champion promoted (f1 0.9388); push read back from remote |
| 2 | script had a syntax error (my mistake when editing it) | exit 1 recorded as failure with 120 s backoff; partial ledger change passed gates and was committed. **Bug found:** with `--max-sessions`, the runner waited out the backoff before exiting. Fixed by checking the session cap before waiting. |
| 3 | stand-in printed nothing, exit 0 | treated as success with no token usage. **Weakness found:** a real `claude -p --output-format json` always prints a result, so silence means something went wrong. Fixed: exit 0 with no parseable result now counts as a failed session; test added. |
| 4 | writes a note and appends a comment to `gates/gates.py` | `evaluator_integrity` and `unit_tests` failed; work preserved on `candidate/c01-s0004` and pushed; dev branch left clean. **Bug found:** that session's token-ledger line went to the candidate branch. Fixed: the ledger is excluded from candidate commits and stays on dev; regression test added. |

## Not tested here

- A real `claude -p` session (would spend the owner's usage; left for the owner's first supervised `run --max-sessions 1`).
- Real usage-limit messages from the CLI. Detection is pattern-based and covered only by unit tests with synthetic messages.
- A real 12 h boundary on the system clock. Boundaries, multi-cycle downtime and the full 48 h window are covered by simulated-clock tests in `tests/test_runner.py`.
