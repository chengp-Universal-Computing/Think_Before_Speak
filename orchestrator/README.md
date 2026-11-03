# TBS autonomous runner

Runs the four 12-hour development cycles of directive v3.0 as a sequence of
bounded Claude Code sessions (`claude -p`), one at a time. It is meant to be
started by you from your own terminal; it outlives each Claude session, but it
does not outlive your machine being off. If it stops, start it again and it
resumes, recording the gap as paused time.

## Launch

```bash
git checkout dev/tbs-autonomous-research
python3 -m unittest discover -s tests -t .     # should pass first
claude --version                                # Claude Code must be installed and signed in
python3 -m orchestrator init                    # pins run start (now) and the trusted-gate hash
tmux new -s tbs 'python3 -m orchestrator run 2>&1 | tee -a orchestrator/state/runner.log'
```

Other commands:

```bash
python3 -m orchestrator status     # cycle, phase, tokens, pauses, last pushed SHA
python3 -m orchestrator stop       # graceful stop after the current session
python3 -m orchestrator run        # resume
python3 -m orchestrator run --max-sessions 1   # a single supervised session (good first test)
```

`init --start-at 2026-11-03T04:07:58Z` anchors the window to an earlier time
instead of now. Then time already passed counts against the 48 hours.

## What it does each loop

1. Works out the cycle (1–4) and phase from wall-clock time since the run start.
2. At a cycle boundary: gates and commits outstanding work, pushes, writes
   `orchestrator/checkpoints/cycle_0N.json` and the runner block of
   `reports/CYCLE_0N.md`, commits and pushes that, tags `tbs-cycle-0N` if the
   tag does not exist.
3. Starts one Claude session with `orchestrator/session_prompt.md`, the cycle
   goals, time and token budget, and the previous session's handoff. Handoffs
   alternate between a TBS packet and plain prose so the two can be compared.
4. Runs the trusted gates. Passing work is committed and pushed to
   `dev/tbs-autonomous-research`, and the push is read back from the remote.
   Failing work is moved to a `candidate/*` branch, so nothing is lost.
5. Appends token usage to `orchestrator/token_ledger/ledger.jsonl`.

## Safety limits

- One agent process at a time, with a timeout (default 90 min) and process-group kill.
- The agent gets `TBS_RUNNER_CHILD=1`; a runner refuses to start inside it.
- Usage limits are detected and waited out (until the stated reset, or with
  backoff up to 5 h). They are never bypassed.
- It refuses to start if `ANTHROPIC_API_KEY` is set, unless you set
  `allow_api_key: true` in `orchestrator/config.json`.
- It stops at 48 h after the run start, or when the soft token ceiling is reached.
- It never force-pushes, never overwrites tags, never touches `main`.
- The agent's tool permissions are set in `DEFAULT_CONFIG["agent_command"]` in
  `runner.py`. Edits are auto-accepted; git push/commit/reset/checkout and edits
  to `gates/` and benchmark data are denied. Review and adjust these before a
  long run. The permission rules are a first line of defence only: the
  integrity gate is what rejects evaluator changes.
