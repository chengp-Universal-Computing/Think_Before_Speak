# Brief: a narrow fresh-context check of the last revision of four report addenda (Cycle 05, session 7)

You are a fresh checker. You did not write the text, and you must not edit anything. This is a
development check by another context of the same model, not the cycle's independent review. Say
what you find, with evidence, and do not soften it. Keep to the scope below.

## Where to work

- A clean copy is at `CLEAN_COPY` (in the message that starts you): `git archive` of `2fa5041` plus
  the files in `brief_hashes.txt`, as hashed.
- **For git history** and the runner's log, you may run read-only commands in the real repository
  `/Users/user/Think_Before_Speak`: `git log`, `git show`, `git rev-parse`,
  `git merge-base --is-ancestor`, `git ls-tree`, and reading `orchestrator/state/runner/runner.log`.
  Use `cd /Users/user/Think_Before_Speak && git ...`. Write nothing there.
- **Do not edit any file.** Scratch files go under `$TMPDIR`.
- **No subagents, no network, no model calls, no git writes.**
- **Put all your findings in your final reply.** Report by the deadline in the message that starts
  you.

## Scope

- A previous check (`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`) found B1 to B10 in
  the session 7 addenda at the end of four reports:
  - `reports/TOKEN_LEDGER_AUDIT.md`;
  - `reports/RUNNER_RECOVERY_AUDIT.md`;
  - `reports/VALUES_02_SECURITY_REVIEW.md`;
  - `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`.
- The revision that answers them is `research/review/c05/session07-fixcheck2/addenda_fixes2.diff`.
- `research/experiments/C05/session07/addenda_facts.py` printed the git facts the revision cites,
  into `addenda_facts.txt`.

## What to check

1. **Each answer.** For each of B1 to B10: fixed, fixed in part, or not fixed. One line each.
2. **The runner report's correction.** Check every claim of the revised correction to §1's R4 row
   and to lines 3 and 4 against its sources. The sources are
   `git show 2fa5041:research/review/c05/runner/REVIEW.md` and the report's own text.
3. **New facts.** Recompute every new hash, line reference and claim in the revision. Does
   `addenda_facts.txt` match what its script prints now?
4. **New errors.** Is there any new unsupported or contradictory claim?

## How to report

- Number new findings C1, C2, ... Keep their ids; add new ones at the end.
- For each: severity, where, evidence and a proposed fix.
- Then PASS, FAIL or UNKNOWN for each of the four checks, with one line each.
- Last, the time you finished (`date -u`).
