# Brief: fresh-context check of the revised report addenda (Cycle 05, session 7)

You are a fresh checker. You did not write the addenda or their revisions, and you must not edit
anything. This is a development check by another context of the same model, not the cycle's
independent review. Say what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is in the message that starts you):
  `git archive` of commit `2fa5041` plus the files listed in `fixcheck_brief_hashes.txt`, as hashed.
  Read the reports there.
- **For git history** and the runner's log, you may run read-only commands in the real repository
  `/Users/user/Think_Before_Speak`: `git log`, `git show`, `git rev-parse`,
  `git merge-base --is-ancestor`, `git ls-tree`, and reading `orchestrator/state/runner/runner.log`.
  Use `cd /Users/user/Think_Before_Speak && git ...`. Write nothing there, and run no other command
  there. For file contents use the clean copy or `git show`.
- **Do not edit any file.** Scratch scripts go in a scratch directory of your own under `$TMPDIR`.
- **Do not start subagents.** No network, no model calls, no git writes.
- **Put all your findings in your final reply.**
- **Report by the deadline in the message that starts you** (read `date -u`).

## What happened before you

- Dated addenda for taskbook §14's ten fields (`docs/directives/v3.1-cycle05.md` lines 987 to 998)
  were appended to four reports:
  - `reports/TOKEN_LEDGER_AUDIT.md`;
  - `reports/RUNNER_RECOVERY_AUDIT.md`;
  - `reports/VALUES_02_SECURITY_REVIEW.md`;
  - `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`.
- A first fresh checker found A1 to A16:
  `research/review/c05/session07-addenda-check/FINDINGS.md`.
- The addenda were then revised: `research/review/c05/session07-fixcheck/addenda_fixes.diff`, from
  the checked text to the current text.
- The answers are in `research/experiments/C05/session07/README.md` §5. §4 there lists the commands
  behind the addenda.

## What to check

1. **Each answer.** For each of A1 to A16: fixed, fixed in part, or not fixed. One line each, with
   the place.
2. **Every new or changed fact.** Recompute each sha256, blob, commit, date, ancestor statement,
   record line reference and runner-log quotation that the revisions add, and say right or wrong.
3. **New unsupported claims.** Is there any claim the evidence does not support, or that
   contradicts the report text above it? Look in particular at the correction to the runner
   report's R4 row.
4. **The README.** Are the claims of §4 and §5 about the addenda and their revision right?

## How to report

- Number new findings B1, B2, ... and keep the ids of findings you have already written (add new
  ones at the end).
- For each: severity (high, medium or low), where (file and line), evidence (a command and its
  output, or file and line), and a proposed fix.
- Then the A1 to A16 table, and PASS, FAIL or UNKNOWN for each of the four checks, with one line
  each.
- Last, the time you finished (`date -u`).
