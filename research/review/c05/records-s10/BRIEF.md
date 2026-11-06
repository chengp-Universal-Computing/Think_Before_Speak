# Brief: independent review of runner session 10's records, before its commit (topic `records-s10`)

**Kind:** an independent review in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8), by a fresh context. Written by runner session 10 (2026-11-06),
which wrote the records under review; you did not. Hashed before the Reviewer started
(`research/experiments/C05/session10/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message that
starts you gives its sha256; check it first). Changes to that brief:

- **What is under review is not committed.** Your tree is the message's directory: `git archive` of
  `ba8c39c6…` (HEAD, session 9's commit) with the patch `research/review/c05/records-s10/session10_work.diff`
  applied (8 changed files, 130 new; check its sha256 from the message). `git diff`-style views of each
  change: compare your tree with `git show ba8c39c:<path>` in the real repository. This brief is not in
  your tree; read it in the working tree at the path the message gives.
- **Never create a link, a FIFO or any file in `/Users/user/Think_Before_Speak`.** The live runner reads
  `orchestrator/state/` and `reports/` there.
- The code changes in the patch (`research/benchmarks/selected_fact_set.py`, `tests/test_selected_fact_set.py`,
  `research/experiments/C05/session10/mutate_check.py`) and the P02 proposal's code have had checks of
  their own; they are not yours to review. What the records say about them is.

## What is under review

1. `reports/INDEPENDENT_REVIEW_C05.md`: session 10's section at the end.
2. `reports/CYCLE_05_STABILIZATION.md`: session 10's entry at the end (corrections of session 9's
   entry; review outcomes; P02; gates; acceptance-matrix statements).
3. Dated notes at the ends of `research/candidates/AUDIT-0002-values-0.2.md`,
   `research/experiments/C05/session09/README.md`, `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`
   and `research/proposals/runner_patches/README.md`.
4. `research/proposals/runner_patches/P02-agent-file-links/README.md`: the proposal's text and the review
   addendum at its end.
5. `research/experiments/C05/session10/README.md` and the record files beside it (`brief_hashes.txt`,
   `evidence.txt`, `clean_copy*.out`, `gates_check.txt`, `pyc_and_shadow_check.txt`, `mutate_check*.txt`).

The sources these records report, in the same patch, are not under review, but check that the records
report them faithfully: the replies `research/review/c05/records-s09/REVIEW.md`,
`research/review/c05/vnext-infra-fixes3/REVIEW.md`, `research/review/c05/vnext-infra-fixes3/REVIEW_FIXES4.md`
and `research/review/c05/p02/REVIEW.md`, with their files, and the earlier records they cite.

## Checks

- **R1 Fidelity.** Does every sentence that reports a review say what it says: verdicts, severities,
  finding ids, numbers, quotations, times?
- **R2 Facts.** Hashes (recompute them), line numbers, commit ids, counts, arithmetic, times (against the
  Reviewers' printed times and `orchestrator/state/runner/runner.log`, read-only). Agent-tool durations
  and token counts appear in no committed output; say so rather than marking them wrong.
- **R3 Append-only.** Does each change to a file that existed at `ba8c39c` only add lines at its end?
- **R4 Governance.** Is anything proposed called approved, or decided for the founder? Is every new
  founder item PENDING?
- **R5 Completeness.** Does every finding of the four reviews have an answer or a stated reason why it
  is open?
- **R6 The corrections.** Are session 10's corrections of earlier records (the `records-s09` F1 to F5
  answers, and the P02 addendum's corrections of its own README) right against their sources?
- **R7 Wording.** Is anything unclear, or claimed more strongly than the evidence supports?
- **R8 Matrix statements.** Do the G01, G03, G08 and G10 statements in record 2 each give one outcome as
  taskbook §13 (lines 948 to 959) defines it, with evidence that supports it?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/records-s10/REVIEW.md`. Number your findings F1, F2, ... in the order found and
never renumber. For each: severity (common brief §4), file and line in your tree, what is wrong, and the
fix. Overall verdict as in common brief §4. Do not start subagents. About 12,000 characters.
