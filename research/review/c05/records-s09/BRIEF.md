# Brief: independent review of runner session 9's committed records (topic `records-s09`)

**Kind:** an independent review in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8), by a fresh context. Written by runner session 10
(2026-11-06), which did not write the records under review. Hashed before the Reviewer started
(`research/experiments/C05/session10/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message
that starts you gives its sha256; check it first). Changes to that brief:

- The commit under review is `ba8c39c6…` (the full id is in the message that starts you): HEAD of
  `dev/tbs-stabilization-cycle-05`, runner session 9's commit. The common brief's header names
  `1087174`, the commit the first reviews covered; for you, `ec49e32` (session 8's commit) is only
  the base of the diff.
- This brief is not in your clean copy (it was written after the commit). Read it in the working
  tree at the path the message gives, after checking its sha256.
- A second Reviewer checks session 9's code (`research/review/c05/vnext-infra-fixes3/`) at the same
  time. The code itself is not yours to review; what the records say about it is.

## What is under review

Runner session 9 wrote these records. Check yourself (`git diff ec49e32 ba8c39c -- <file>`) that each
change to an existing file only adds lines at its end.

1. `research/candidates/AUDIT-0002-values-0.2.md` (lines 109 to 126 in `ba8c39c`): a correction
   answering `research/review/c05/records-s08/REVIEW.md` F1.
2. `reports/INDEPENDENT_REVIEW_C05.md` (lines 625 to 754): session 9's section, which summarizes the
   `records-s08` review and the two checks of the infrastructure's fixes, and answers `records-s08`
   F2, F3, F4 and F7.
3. `reports/CYCLE_05_STABILIZATION.md` (lines 547 to 600): session 9's entry, with a correction
   answering `records-s08` F5 and statements about the acceptance matrix (G01, G10).
4. `research/experiments/C05/session08/README.md` (lines 266 to 276): a note answering `records-s08`
   F6.
5. `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` (lines 860 to 920): session 9's
   addendum (founder items 18, 19, new 27 and 28; final hashes).
6. `research/proposals/CONTEXT_SELECTION_VNEXT.md` (lines 210 to 221): a note on its lines 127 to
   128.
7. `research/experiments/C05/session09/README.md` (new) and the record files beside it in
   `research/experiments/C05/session09/` (hash lists, tree checks, gate and mutation outputs).

The sources these records report are part of the same commit and are not under review, but check
that records 1 to 7 report them faithfully: `research/review/c05/records-s08/` (its `REVIEW.md` and
files), `research/review/c05/vnext-infra-fixes/` (`REVIEW.md`, `REVIEW_FIXES2.md`, the three
`fixes*.diff` patches, their files), `research/review/c05/vnext-infra/REVIEW.md`, and
`research/review/c05/integrity/` (the source of `records-s08` F1).

## Checks

- **B1 Fidelity.** Does every sentence that reports a review say what the review says: verdicts,
  severities, finding ids, numbers, quotations, file names, times?
- **B2 Facts.** Is every other fact right: line numbers, commit ids, hashes (recompute the sha256 of
  each committed file a record names with a hash; for a state that is not committed, say how far you
  could check it), quoted text, counts, arithmetic, section or item numbers, times? Check times
  against the Reviewers' own printed times and the runner's records (`orchestrator/state/runner/`,
  read-only).
- **B3 Append-only.** Does each change to an existing record only add lines, leaving the text above
  as it was?
- **B4 Governance.** Is anything proposed called approved, or does any record decide something the
  founder decides (preregistration §12, context selection §7, runner patches, D1 to D8, pins,
  promotion)? Is every new founder item marked PENDING or "for the founder"?
- **B5 Completeness.** Does every finding of `records-s08` (F1 to F7), `vnext-infra` (F1 to F8) and
  the two fix checks (FX1 to FX5, FY1 to FY3) have an answer, or a stated reason why it is open?
- **B6 The AUDIT-0002 correction.** Is the correction itself now right against its sources (the
  integrity review's mutant outputs and `records-s08`'s reruns)? Does it say which mutants get
  through which checks, and what that means, without overclaiming?
- **B7 Wording.** Is anything unclear, or claimed more strongly than the evidence supports?
- **B8 Matrix statements.** Do the G01 and G10 statements in record 3 each give one outcome as
  taskbook §13 (lines 948 to 959) defines it, with evidence that supports it?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/records-s09/REVIEW.md`. Number your findings F1, F2, ... in the order found and
never renumber. For each: severity (common brief §4), file and line in `ba8c39c`, what is wrong, and
the fix. Overall verdict as in common brief §4. Do not start subagents.
