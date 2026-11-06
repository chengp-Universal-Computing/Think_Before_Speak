# Brief: a fresh check of runner session 8's answers to the review-phase findings

**Kind:** a development check by another context of the same model, launched by runner session 8 of
Cycle 05 (2026-11-06). It is not one of the cycle's independent reviews. Hashed before the checker
started (`research/experiments/C05/session08/brief_hashes.txt`).

You check records that session 8 wrote, against the four independent reviews they answer or
summarize. You did not write any of it. The session wants errors found, not agreement.

## What to check

The answers are not committed yet. They are in the working tree of `/Users/user/Think_Before_Speak`,
on top of commit `1087174e75b08dc759ee4a251197a4d83638cd46`. Their full diff is
`research/review/c05/session08-answers-check/answers.diff`
(`git diff 1087174 -- <the eight files>`). The eight files:

1. `research/proposals/runner_patches/P01-failed-session-title/README.md`: the addendum answering
   `research/review/c05/p01/REVIEW.md`.
2. `research/candidates/AUDIT-0002-values-0.2.md`: the addendum answering
   `research/review/c05/integrity/REVIEW.md` F1 to F3.
3. `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`: the addendum answering the same review (field 9,
   F1 and F4 to F9, and a new row H15).
4. `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`: the addendum answering
   `research/review/c05/proposals/REVIEW.md` (F2 to F6, F9), and its summary of
   `research/review/c05/vnext-infra/REVIEW.md`.
5. `research/proposals/CONTEXT_SELECTION_VNEXT.md`: the addendum answering the proposals review's
   F7, F8 and F10.
6. `research/experiments/C05/session06/README.md`: the note answering the proposals review's F1.
7. `reports/INDEPENDENT_REVIEW_C05.md`: the new section "Review phase: the cycle's own
   deliverables and P01", a summary of all four reviews.
8. `reports/CYCLE_05_STABILIZATION.md`: session 8's entry at the end, with its two acceptance-matrix
   rows (G01, G10).

## Checks

- **A1 Fidelity.** Does every sentence that reports a review say what the review says? Look at
  verdicts, severities, finding ids, numbers, quotations and file names. Compare with the four
  `REVIEW.md` files.
- **A2 Facts.** Is every other fact right? This covers line numbers, commit ids, hashes, quoted
  text, arithmetic and section or item numbers. Check them against the files and the git history.
  You may run read-only git in the real repository (`git show`, `git log`, `git diff`, `git
  rev-parse`, `git ls-tree`, `git cat-file`) and `shasum`.
- **A3 Append-only.** Does the diff only add lines? Does every addendum leave the text above it as
  it was?
- **A4 Governance.** Is anything proposed called approved? Does any answer decide something that is
  the founder's? Is every new founder item marked PENDING or "for the founder"?
- **A5 Completeness.** Does each review's finding have an answer, or a stated reason why it is left
  open?
- **A6 Wording.** Is anything unclear, or claimed more strongly than the evidence supports?

## Rules

- Do not edit, move or delete any file in the repository, and make no git write.
- Do not start subagents. Do not use the network.
- Do not run `python3 -m gates ...` or `python3 -m orchestrator ...`.
- Python, if you need it, runs with `-B` from a scratch directory under `$TMPDIR`.
- A subagent's Write of a report file is refused in this run. Put your whole report in your final
  reply; the launching session saves it as `research/review/c05/session08-answers-check/FINDINGS.md`.
- Number findings K1, K2, ... in the order found, and never renumber. Give each:
  - its severity (high: a false statement; medium: a real gap or an overclaim; low: wording);
  - the file and line;
  - what is wrong;
  - the fix.
- Never write a number you did not see printed. Read `date -u` when you start and when you finish.
- The deadline is in the message that starts you. If time runs short, report what you have and mark
  the rest UNKNOWN.
