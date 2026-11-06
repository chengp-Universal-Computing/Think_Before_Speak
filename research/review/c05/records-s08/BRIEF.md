# Brief: independent review of runner session 8's committed records (topic `records-s08`)

**Kind:** an independent review in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8), by a fresh context. Written by runner session 9
(2026-11-06), which did not write the records under review. Hashed before the Reviewer started
(`research/experiments/C05/session09/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message
that starts you gives its sha256; check it first). Two changes to that brief:

- The commit under review is `ec49e32c0d…` (the full id is in the message that starts you): HEAD of
  `dev/tbs-stabilization-cycle-05`, runner session 8's commit. The common brief's header names
  `1087174`, the commit the earlier reviews covered; for you, `1087174` is only the base of the diff.
- This brief is not in your clean copy (it was written after the commit). Read it in the working
  tree at the path the message gives, after checking its sha256.

## What is under review

Runner session 8 wrote these records. Each change from `1087174` to `ec49e32` adds lines only
(808 added, 0 removed, by `git diff --stat`); check that yourself.

1. `research/proposals/runner_patches/P01-failed-session-title/README.md`: an addendum answering
   `research/review/c05/p01/REVIEW.md`.
2. `research/candidates/AUDIT-0002-values-0.2.md`: an addendum answering
   `research/review/c05/integrity/REVIEW.md` F1 to F3.
3. `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`: an addendum answering the same review (field 9,
   F1 and F4 to F9, a new row H15).
4. `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`: an addendum answering
   `research/review/c05/proposals/REVIEW.md` (F2 to F6, F9) and summarizing
   `research/review/c05/vnext-infra/REVIEW.md`.
5. `research/proposals/CONTEXT_SELECTION_VNEXT.md`: an addendum answering the proposals review's
   F7, F8 and F10.
6. `research/experiments/C05/session06/README.md`: a note answering the proposals review's F1.
7. `reports/INDEPENDENT_REVIEW_C05.md`: the section "Review phase: the cycle's own deliverables and
   P01", which summarizes all four reviews.
8. `reports/CYCLE_05_STABILIZATION.md`: session 8's entry at the end, with its acceptance-matrix
   rows G01 and G10.
9. `research/experiments/C05/session08/README.md`: session 8's record (new file).

`git diff 1087174 ec49e32 -- <file>` shows each change. The four `REVIEW.md` files and their
scratch files are part of the same commit; they are the sources, not under review, but check that
records 1 to 8 report them faithfully.

## Checks

- **A1 Fidelity.** Does every sentence that reports a review say what the review says: verdicts,
  severities, finding ids, numbers, quotations, file names?
- **A2 Facts.** Is every other fact right: line numbers, commit ids, hashes, quoted text,
  arithmetic, section or item numbers, times? Check them against the files and the git history.
  Times in record 9 can be checked against the Reviewers' own printed times (their `REVIEW.md` §2
  and end) and the runner's records (`orchestrator/state/runner/`, read-only).
- **A3 Append-only.** Does each change only add lines, and leave the text above it as it was?
- **A4 Governance.** Is anything proposed called approved, or does any record decide something the
  founder decides (preregistration §12, context selection §7, runner patches, D1 to D8, pins,
  promotion)? Is every new founder item marked PENDING or "for the founder"?
- **A5 Completeness.** Does each review finding have an answer, or a stated reason why it is open?
- **A6 Wording.** Is anything unclear, or claimed more strongly than the evidence supports?
- **A7 Earlier check (only after A1 to A6 are done).** A development check of an earlier, uncommitted
  draft of records 1 to 8 found 17 problems, K1 to K17:
  `research/review/c05/session08-answers-check/FINDINGS.md` (its brief and diff are in the same
  folder). Session 8 says it corrected all 17 before the commit. For each K, is it corrected in
  `ec49e32`, partly corrected, or not? Did a correction introduce a new error? Give PASS, FAIL or
  UNKNOWN per K.
- **A8 Matrix rows.** Do the G01 and G10 rows in record 8 each give one outcome as taskbook §13
  (lines 948 to 959) defines it, with evidence that supports it?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/records-s08/REVIEW.md`. Number your findings F1, F2, ... in the order found and
never renumber. For each: severity (common brief §4), file and line in `ec49e32`, what is wrong, and
the fix. The A7 table refers to K ids; keep those separate from your F ids. Overall verdict as in
common brief §4. Do not start subagents.
