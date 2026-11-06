# Brief: narrow check of session 11's post-review changes to the final report (topic `final-report-post`)

**Kind:** an independent check in Cycle 05 (taskbook `docs/directives/v3.1-cycle05.md` §8), by a
fresh context. Written by runner session 12 (2026-11-06), which wrote none of the text under review.
Hashed before the Reviewer started (`research/experiments/C05/session12/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message that
starts you gives its sha256; check it first). Changes to that brief:

- **The commit under review is `166aa4384bd80c7dda4247667201412405539139`** (HEAD, session 11's
  commit). Your clean copy is the message's directory, `git archive` of that commit (checked by the
  launching session: 1,605 files, none missing, different or extra). This brief is not in your tree;
  read it in the working tree at the path the message gives.
- **Never create a link, a FIFO, a directory or any file in `/Users/user/Think_Before_Speak`.** The live
  runner reads `orchestrator/state/` and `reports/` there. All your writes go in your own scratch
  directory under `$TMPDIR`. `git apply` and `git diff --no-index` inside your scratch directory are
  allowed; any other git command only read-only in the real repository (common brief §1).
- **This is a narrow check.** Session 11 had its final report checked as an uncommitted patch
  (`research/review/c05/final-report/session11_work.diff`, on `8e4b28f`), got the review
  `research/review/c05/final-report/REVIEW.md` (findings K1 to K6, all low), and then changed the text
  before its commit. Those changes and the records of them have had no check. Check only these. Do
  not re-review the rest of the final report or of session 11's records.
- The two file names in the first lines of `post_review.diff` are git-ignored scratch files in the real
  repository. You may read them there (read-only), but your own rebuild (N1) is the evidence.

## What is under review (all in your tree)

1. `research/review/c05/final-report/post_review.diff`: the changes between the text the `final-report`
   Reviewer read and the committed text.
2. `reports/CYCLE_05_STABILIZATION.md` lines 1001 to 1031 (the subsection "The check of this final
   report"), and the whole file as a change from `8e4b28f`.
3. `research/experiments/C05/session11/README.md` §4 to §6 (lines 95 to 181).
4. `reports/INDEPENDENT_REVIEW_C05.md` lines 949 to 988 (the `final-report` summary, appended after
   that review).

## Checks

- **N1 After the review.** Rebuild the tree the `final-report` Reviewer read: `git archive 8e4b28f`
  into your scratch directory, then `git apply` the patch
  `research/review/c05/final-report/session11_work.diff` from your tree (its sha256 is at
  `research/experiments/C05/session11/brief_hashes.txt` line 7). Compare the rebuild with your clean
  copy. List every difference, and say for each whether it is a change to the cycle report, lines
  added at the end of another file, a new file, or the token ledger (`orchestrator/token_ledger/`,
  which the runner writes). Is anything else changed?
- **N2 The diff and the append.** Is `post_review.diff` exactly the difference between the rebuild's
  `reports/CYCLE_05_STABILIZATION.md` and your tree's, apart from the file names in its first lines
  (`git diff --no-index -U2` gives the same form)? Is your tree's report equal to
  `git show 8e4b28f:reports/CYCLE_05_STABILIZATION.md` followed only by added text, and does the whole
  file contain no HTML comment opener? Run a negative control on a copy. Do the sizes, line counts
  and sha256 values in `research/experiments/C05/session11/append_final.out` and README §4 match the
  files?
- **N3 The changes against their sources.** For each hunk of `post_review.diff`, which finding (K1 to
  K6) or which of session 11's three own edits does it answer, and is the new text right against its
  sources? Among them:
  - K1 (G05 and §17 B): `research/review/c05/values-0.3-followup/REVIEW.md`, V3b;
  - K3: the times and values in `research/experiments/C05/session11/usage_totals.txt`,
    `usage_totals_early.txt`, `ledger_spans_stamped.out` and `pyc_and_shadow_check_stamped.txt`;
  - K4: (a) `research/review/c05/ledger/REVIEW.md` (L8, F8) and
    `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`; (b) `orchestrator/state/runner/runner.log` in the
    real repository (read-only); (c) the section the new text cites;
  - K5 (blocker 2): `research/review/c05/p02/REVIEW.md` (F2, F5) and
    `research/review/c05/sandbox/REVIEW.md` (F7);
  - K6: the preregistration's own status;
  - the three own edits: the "Independently reviewed" citation, the G01 sentence against
    `history_diff_1087174_8e4b28f.out`, and the four facts under "Why not NO-GO" against
    `agent_files_check.txt` and the records each one cites.

  Does any change make the text claim more than its source, or leave a finding unanswered?
- **N4 The records of the check.** Are items 2 to 4 above (the subsection, the README sections and the
  summary) right against the files they cite: `final-report/REVIEW.md` (its checks table and K1 to
  K6), `brief_hashes.txt`, `extract_reply_final.out`, `append_final.out` and the other outputs in
  `research/experiments/C05/session11/`? Recompute every hash, size, count and time you can. For times
  that no committed output shows, say so rather than marking them wrong.
- **N5 Governance and wording.** Does any change call anything proposed approved, or decide anything
  for the founder? Does any change alter an outcome in the acceptance matrix or the recommendation,
  and where a record says nothing changed, is that so? Is anything unclear, out of order, or claimed
  more strongly than its evidence, or in conflict with another record of the same commit?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/final-report-post/REVIEW.md`. Number your findings M1, M2, ... in the order found
and never renumber. For each: severity (common brief §4), file and line in your tree, what is wrong,
and the fix. Overall verdict as in common brief §4. Do not start subagents. About 10,000 characters.
