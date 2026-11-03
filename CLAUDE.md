# Think Before Speak (TBS) — instructions for Claude Code

TBS: communicate concepts, not just words. Before a message is sent, the
meaning it carries is elicited, pinned down as explicit Concepts, and composed
into a verifiable Concept Packet.

## Standing directive: Master Development Directive v3.0 (mandatory)

Full text: `docs/directives/v3.0.md`. It supersedes v2.0 on scheduling and Git
workflow; v2.0 product and research requirements remain. Binding rules:

1. **Four 12-hour cycles, 48 hours total, measured in wall-clock time.**
   Each cycle: research & planning, implementation, testing & verification,
   recursive self-improvement, git commit & push, cycle report & next-cycle plan.
   Do not end a cycle early; keep doing the next useful task. Do not run past
   the 48h window. Cycle goals live in `orchestrator/cycles.json`.
2. **Never fabricate** elapsed time, continuous execution, tests, benchmark
   numbers, commits, or push confirmations. Interruptions are recorded as
   paused time. Experiments that were not run are not reported.
3. **Git:** the existing GitHub repo is the official remote. Work on
   `dev/tbs-autonomous-research`. Experimental work goes to short-lived
   `candidate/*` branches or worktrees. Never force-push, rewrite history,
   overwrite tags, or merge into `main` without the owner's authorization.
   Push each meaningful, tested artifact promptly and verify the remote ref.
   A local commit is not a push.
4. **Cycle checkpoints:** commit, push, record SHA, remaining work, token
   ledger, benchmark outcomes, best verified candidate, failures; tag
   `tbs-cycle-0N` (never overwrite).
5. **Self-improvement every cycle:** compare natural-language handoffs with
   TBS handoffs (accuracy, semantic fidelity, tokens, time, clarification
   overhead, recovery cost, verified throughput). Keep previous versions as
   controls (`tbs/controls/`). Adopt process changes only on reproducible evidence.
6. **Trusted evaluation:** never change evaluators or acceptance criteria to
   make a candidate pass. Do not promote on favorable LLM judgments alone.
7. **Resources:** the 6B-token budget is a soft ceiling, not a target. Do not
   bypass rate limits or account restrictions, do not switch to paid API
   credentials without explicit authorization, and do not start uncontrolled
   recursive Claude processes.
8. **Hygiene:** never commit credentials, secrets, private transcripts, or
   large generated data. Store hashes and reproducible metadata instead.

## Repository map

| Path | What |
|---|---|
| `tbs/` | Product: `concept.py` (representation), `elicitation.py`, `workspace.py`, `composer.py`, `cli.py` |
| `tbs/controls/` | Frozen earlier versions used as experimental controls. Do not edit. |
| `orchestrator/` | 48h runner: `runner.py` (scheduler, checkpoints), `agent.py` (Claude subprocess), `gitops.py`, `ledger.py`, `state.py` |
| `orchestrator/state/` | Live run state, session logs, handoffs (git-ignored) |
| `orchestrator/token_ledger/` | Per-session token usage (committed) |
| `orchestrator/checkpoints/` | Per-cycle snapshots and the research champion (committed) |
| `gates/` | Trusted Evaluation Gates and `TRUSTED_MANIFEST.json` (protected) |
| `research/benchmarks/` | Benchmarks; `data/` is protected |
| `research/{experiments,hypotheses,decisions}/` | Research records |
| `reports/` | `CYCLE_0N.md`, `FINAL_RESEARCH_REPORT.md` |

## Commands

```bash
python3 -m unittest discover -s tests -t .      # all tests (stdlib only, no installs)
python3 -m gates check                           # run every gate on the working tree
python3 -m research.benchmarks.elicitation_bench # elicitation benchmark
python3 -m tbs elicit "make it fast"             # try the prototype
python3 -m orchestrator status                   # runner state
```

## Rules for runner-managed sessions (TBS_RUNNER_CHILD=1)

- The runner commits, pushes and tags. Do not run git commit/push/tag/reset/checkout.
- Do not edit `gates/`, `research/benchmarks/data/` or the trusted manifest;
  the integrity gate rejects it. Re-pinning (`python -m gates pin`) is a human action.
- Write a one-line commit title to `orchestrator/state/commit_message.txt`
  and a handoff (`orchestrator/state/handoff.json` as a TBS packet and/or
  `orchestrator/state/handoff.md`) before finishing.
- Record real commands and outputs in `research/experiments/`.
- Add to the narrative section of `reports/CYCLE_0N.md`; never edit the
  `runner:begin/end` block.

## Code conventions

Python 3.11+, standard library only unless a dependency is clearly worth it.
Every new module gets tests in `tests/`. Keep deterministic components
deterministic so they can serve as baselines and gates.
