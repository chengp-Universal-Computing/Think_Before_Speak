# Brief: independent check of the Cycle 05 final report, before its commit (topic `final-report`)

**Kind:** an independent check in Cycle 05 (taskbook `docs/directives/v3.1-cycle05.md` §8), by a
fresh context. Written by runner session 11 (2026-11-06), which also wrote the text under review; you
did not. Hashed before the Reviewer started (`research/experiments/C05/session11/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message that
starts you gives its sha256; check it first). Changes to that brief:

- **What is under review is not committed.** Your tree is the message's directory: `git archive` of
  `8e4b28fe9bbc42c10ba33881fb13a037d00ec4b5` (HEAD, session 10's commit) with the patch
  `research/review/c05/final-report/session11_work.diff` applied (its sha256 is in the message). Compare
  your tree with `git show 8e4b28f:<path>` in the real repository to see each change. This brief and
  the patch are not in your tree; read them in the working tree at the paths the message gives.
- **Never create a link, a FIFO, a directory or any file in `/Users/user/Think_Before_Speak`.** The live
  runner reads `orchestrator/state/` and `reports/` there. All your writes go in your own scratch
  directory under `$TMPDIR`.
- `research/experiments/C05/session11/README.md` from its §4 on is unfinished. Do not review it, and do
  not review this folder.

## What is under review

1. **Mainly:** the section "Final report (written by runner session 11 ...)" at the end of
   `reports/CYCLE_05_STABILIZATION.md`, and session 11's work-log entry just before it.
2. **Secondary, if time allows:** session 11's dated answers to the `records-s10-answers` review. These
   are at the ends of `reports/INDEPENDENT_REVIEW_C05.md`, `research/experiments/C05/session10/README.md`
   (§8), `research/experiments/C05/session10/evidence.txt` and
   `research/proposals/runner_patches/P02-agent-file-links/README.md`. Check them against that review
   (`research/review/c05/records-s10-answers/REVIEW.md`) and its sources.

The evidence the final report cites is in your tree. That includes the earlier sections of the two
reports, the reviews under `research/review/c05/`, the records under `research/experiments/C05/`,
`research/proposals/`, `governance/` and the taskbook. `orchestrator/state/runner/runner.log` in the
real repository is read-only and allowed.

## Checks

- **H1 Matrix.** Does each gate G01 to G10 have exactly one outcome from the set taskbook §13 allows
  (lines 948 to 959)? Does the cited evidence support it, under the rules at lines 961 to 965? Is any
  outcome stronger or weaker than its evidence?
- **H2 Facts.** Check every number, time, hash, commit id, count, line number and citation in the
  section against its source. Recompute where you can: `research/experiments/C05/session08/history_diff.py`,
  `git for-each-ref`, `research/experiments/C05/session11/ledger_spans.py`,
  `research/experiments/C05/session03/pyc_and_shadow_check.py` (run on your tree, with `-B`), and the
  taskbook lines cited.
- **H3 §14.** Does the deliverables table distinguish Implemented, Tested, Independently Reviewed, Human
  Approved, Pending, Failed and Unknown (taskbook lines 1004 to 1012)? Does each cell match its records?
- **H4 §17.** Do the answers A to D answer the questions asked (taskbook lines 1070 to 1098), and agree
  with the evidence? Does E give exactly one of GO, CONDITIONAL GO or NO-GO, supported by reproducible
  evidence? Is it not based on time or tokens left (lines 1100 to 1108)? Are the named blockers
  complete against the FAIL findings and the open high findings?
- **H5 Governance and prohibited claims.** Is anything proposed called approved, or decided for the
  founder? Does the text claim, or imply, any of these: superior efficiency, that the first run was
  independently validated, a release (taskbook lines 43 to 47, §16)?
- **H6 Append-only.** Does the cycle report change only by lines added at its end? Does it contain no
  HTML comment opener, since the runner finds its record block by one?
- **H7 Consistency.** Does the final section contradict an earlier record (the reviews' outcomes in
  `reports/INDEPENDENT_REVIEW_C05.md`, or the earlier matrices) without saying so?
- **H8 (secondary).** Are the answers to G1 to G6 right against their sources?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/final-report/REVIEW.md`. Number your findings K1, K2, ... in the order found and
never renumber. For each give its severity (common brief §4), file and line in your tree, what is
wrong, and the fix. Give the overall verdict as common brief §4 defines it. Do not start subagents.
About 12,000 characters.
