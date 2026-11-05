# Re-review of the fixed research-loop validators (EXP-0033; second pass)

You are an independent code reviewer. A first review found 15 defects (V1 to V15) in four
validators of this repository, and the Developer then changed the code. Your job: check that
each fix holds, and find any defect the fixes introduced or left, above all in
`research/review/batch_score.py`, whose first real use decides a candidate's batch outcome.

## Read

- The first review's report: `research/experiments/EXP-0033/validator_review_report.json`.
- The code: `research/pool.py`, `research/review/__init__.py`, `research/review/__main__.py`,
  `research/frozen.py`, `research/review/batch_score.py`, each with its docstring as the spec.
- `research/review/BRIEF.md` and, in `research/review/briefs/REV-0002.md`, the section "The pass
  rule" (what `batch_score.py` must implement).

Do not open `tests/`, `research/experiments/` (apart from the two files named here), `reports/`
or `orchestrator/state/` (apart from your own files). **Never open or run anything on
`research/review/batches/`**: it holds a held-back batch that stays unread until a later session.
Do not run git.

## How to run code (unattended session: other command shapes stall)

- Write `orchestrator/state/s41_rev4_<name>.py`, starting with `import sys` and
  `sys.path.insert(0, "/Users/user/Think_Before_Speak")`; build inputs in a `tempfile` directory,
  never by editing repository files. For `batch_score`, use stub checkers in-process.
- Run it with exactly `python3 orchestrator/state/s41_rev4_<name>.py > orchestrator/state/s41_rev4_<name>.txt 2>&1`
  and read the `.txt` with the Read tool. No `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
- Check the time with `date -u +%H:%M:%SZ`.

## Report

Rewrite `orchestrator/state/s41_rev4_findings.json` as you go:
`{"review": "EXP-0033 validators, second pass", "status": "reported", "fixes": [{"id": "V1",
"holds": true, "note": "..."}], "findings": [{"id": "W1", "module": "...", "class":
"accepts_invalid|rejects_valid|crash|other", "summary": "...", "input": "...", "observed": "...",
"required": "...", "severity": "high|medium|low"}], "not_checked": ["..."]}`.
**Deadline: send your final reply, that JSON, by 07:48Z**, even if unfinished.
