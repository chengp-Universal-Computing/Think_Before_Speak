# Brief: fresh-context fact-check of four report addenda (Cycle 05, session 7)

You are a fresh checker. You did not write the addenda, and you must not edit anything. This is a
development check by another context of the same model, not the cycle's independent review. Say
what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is in the message that starts you):
  `git archive` of commit `2fa5041` plus the files listed in `brief_hashes.txt`, as hashed. Read the
  reports there.
- **For git history** (commits, blobs, other branches) and for the runner's log, you may run
  read-only commands in the real repository `/Users/user/Think_Before_Speak`:
  `git log`, `git show`, `git rev-parse`, `git merge-base --is-ancestor`, `git ls-tree`, and reading
  `orchestrator/state/runner/runner.log`. Use `cd /Users/user/Think_Before_Speak && git ...`.
  Write nothing there, and run no other command there. Its working tree differs from the clean copy
  (the addenda are uncommitted); for file contents use the clean copy or `git show`.
- **Do not edit any file.** Scratch scripts go in a scratch directory of your own under `$TMPDIR`.
- **Do not start subagents.** No network, no model calls, no git writes.
- **Put all your findings in your final reply** (a subagent cannot write report files here).
- **Report by the deadline in the message that starts you** (read `date -u`); if time runs short,
  report what you have.

## What was added

Taskbook §14 (`docs/directives/v3.1-cycle05.md` lines 987 to 998) asks each completed repair's
report for ten fields. A dated addendum was appended to each of `reports/TOKEN_LEDGER_AUDIT.md`,
`reports/RUNNER_RECOVERY_AUDIT.md` and `reports/VALUES_02_SECURITY_REVIEW.md`. Each maps the fields to
places in the report, and completes the fields it marks "in part" or "missing". A short addendum was
appended to `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`. The four additions are
`research/review/c05/session07-addenda-check/addenda.diff`. Nothing above them was changed.

## What to check

1. **The field maps.** For each mapped field: does the cited place (section and lines) really give
   that field? Is a field marked as given in full really given in full? Is one marked "in part" or
   "missing" really so? Is any field missing from the map?
2. **Every fact in the completions.** Recompute each of the following and say right or wrong:
   - every commit id, blob id and sha256;
   - every date;
   - every "ancestor of" statement;
   - every runner-log quotation.
3. **The quoted commands.** Is each the exact text at the cited line of its record? Is any command
   a record gives missing from the list?
4. **Unsupported claims.** Is there any claim in the addenda that the evidence does not support, or
   that contradicts the text above it?

## How to report

- Number findings A1, A2, ... and keep the ids of findings you have already written (add new ones
  at the end).
- For each: severity (high, medium or low), where (file and line), evidence (a command and its
  output, or file and line), and a proposed fix.
- Then PASS, FAIL or UNKNOWN for each of the four checks above, with one line each.
- Last, the time you finished (`date -u`).
