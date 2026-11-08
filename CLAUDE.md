# Think Before Speak (TBS) — instructions for Claude Code

TBS: communicate concepts, not just words. Before a message is sent, the
meaning it carries is elicited, pinned down as explicit Concepts, and composed
into a verifiable Concept Packet.

## Standing directive: Cycle 05 Taskbook v3.1 (mandatory)

Full text: `docs/directives/v3.1-cycle05.md`, with the owner's launch authorization
`docs/directives/v3.1-cycle05-launch.md`. They supersede v3.0 (`docs/directives/v3.0.md`)
where they conflict; v3.0 and v2.0 product and research requirements otherwise remain.
The founder's decisions D-01 to D-07 and what stays unapproved: `governance/FOUNDER_DECISIONS_C05.md`.
Binding rules:

1. **One 12-hour cycle (Cycle 05), wall-clock, then stop.** The first 48-hour run
   (`run-976d7098`) is history. No Cycle 06, no new 48-hour run, no automatic next
   cycle. The window is fixed when the runner starts; pauses are recorded and never
   extend it. Do not fill time for its own sake: when no useful work is left, write
   the reason to `orchestrator/state/REQUEST_FINISH` and the runner closes the cycle.
2. **Priorities (D-05):** token ledger correctness; runner reliability; the Values 0.2
   F1 defect (fixed only in a new candidate); JavaScript and browser validation; gate
   and dataset governance; independent benchmark design for Context Selection +
   Concept Elicitation (D-01). No new features or optimization before these.
3. **Never fabricate** elapsed time, tests, benchmark numbers, token usage, commits or
   push confirmations. Use UNKNOWN when evidence is missing. Experiments not run are
   not reported.
4. **Human approval boundaries (D-06).** Never run `python -m gates pin`, approve D1 to
   D8 or any protocol default, change frozen evaluators, benchmark data or acceptance
   criteria, promote a candidate (Values 0.2 stays not approved; Linker v2 is rejected
   for promotion), merge into `main`, tag a release, or publish the extension.
   Prepare approval packages instead and mark them PENDING.
5. **Git:** the existing GitHub repo is the official remote; the branch is
   `dev/tbs-stabilization-cycle-05`. Experimental work goes to `candidate/*` branches.
   Never force-push, rewrite history or move tags. A local commit is not a push.
6. **Developer and Reviewer separation:** a change is not certified by the context that
   wrote it. Use separate Reviewer contexts (Agent tool subagents) working from a clean
   copy (`git archive HEAD | tar -x -C <tmpdir>`), which do not edit what they review.
   A model's favourable opinion alone is never PASS; outcomes are PASS / FAIL / UNKNOWN.
7. **History is immutable.** Do not alter historical records, raw outputs, checkpoint
   records or earlier reports; add a new, dated record that links the original.
8. **Resources:** the token budget is a ceiling, not a target. Do not bypass rate limits
   or account restrictions, do not use paid API credentials, and do not start Claude
   processes yourself (the sandbox blocks it).
9. **Hygiene:** never commit credentials, secrets, private transcripts, or large
   generated data. Store hashes and reproducible metadata instead.

## Repository map

| Path | What |
|---|---|
| `tbs/` | Product: `concept.py` (representation), `elicitation.py`, `workspace.py`, `composer.py`, `cli.py`; candidates in `tbs/candidates/` |
| `tbs/controls/`, `orchestrator/controls/` | Frozen earlier versions used as experimental controls. Do not edit. |
| `orchestrator/` | Runner v2: `runner.py`, `agent.py` + `watchdog.py` (agent process), `usage_ledger.py` + `usage_sources.py` (usage), `sandbox.py` (agent permissions), `gitops.py`, `supervisor.py` (launchd), `preflight.py` |
| `orchestrator/state/` | Handoffs and scratch (git-ignored); `orchestrator/state/runner/` is the runner's own state (agents cannot write it) |
| `orchestrator/token_ledger/` | Usage ledgers (committed): `usage-<run_id>.jsonl` per run; `ledger.jsonl` is the 48-hour run's |
| `orchestrator/checkpoints/` | Per-cycle snapshots and the research champion (committed) |
| `gates/` | Trusted Evaluation Gates and `TRUSTED_MANIFEST.json` (protected) |
| `governance/` | Founder decisions, approval packages (pin proposal, D1–D8 review), inventories |
| `research/benchmarks/` | Benchmarks; `data/` is protected |
| `research/{experiments,hypotheses,decisions,proposals}/` | Research records |
| `reports/` | `CYCLE_0N.md`, `FINAL_RESEARCH_REPORT.md`, `CYCLE_05_STABILIZATION.md` and the Cycle 05 audits |

## Commands

```bash
python3 -m unittest discover -s tests -t .      # all tests (stdlib only, no installs)
python3 -m gates check                           # run every gate on the working tree
python3 -m research.benchmarks.elicitation_bench # elicitation benchmark
python3 -m tbs elicit "make it fast"             # try the prototype
python3 -m orchestrator.usage_ledger totals orchestrator/token_ledger/usage-<run_id>.jsonl
```

## Rules for runner-managed sessions (TBS_RUNNER_CHILD=1)

- Your Bash commands run in an OS sandbox (`orchestrator/sandbox.py`): no network, no
  writes to `gates/`, `research/benchmarks/data/`, `.git/`, `orchestrator/token_ledger/`,
  the runner's code and state, `CLAUDE.md`, `docs/directives/` or
  `governance/FOUNDER_DECISIONS_C05.md`, and no reads of credential stores. Do not try
  to work around it; a blocked action is information, not an obstacle to route around.
- The runner commits, pushes and tags. Git is read-only for you.
- Write a one-line commit title to `orchestrator/state/commit_message.txt` and both
  handoff forms (`orchestrator/state/handoff.json` as a TBS packet, and
  `orchestrator/state/handoff.md`) before finishing, early rather than last.
- Record real commands and outputs in `research/experiments/`.
- Add to the narrative of `reports/CYCLE_05_STABILIZATION.md`; never edit its
  `runner:begin/end` block.

## Code conventions

Python 3.11+, standard library only unless a dependency is clearly worth it.
Every new module gets tests in `tests/`. Keep deterministic components
deterministic so they can serve as baselines and gates.
