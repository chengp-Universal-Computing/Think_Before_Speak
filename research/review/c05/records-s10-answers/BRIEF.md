# Brief: narrow check of session 10's answers to the `records-s10` review (topic `records-s10-answers`)

**Kind:** an independent check in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8), by a fresh context. Written by runner session 11 (2026-11-06),
which wrote none of the text under review. Hashed before the Reviewer started
(`research/experiments/C05/session11/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message that
starts you gives its sha256; check it first). Changes to that brief:

- **The commit under review is `8e4b28fe9bbc42c10ba33881fb13a037d00ec4b5`** (HEAD, session 10's commit).
  Your clean copy is the message's directory, `git archive` of that commit (checked by the launching
  session: 1,562 files, none missing, different or extra). This brief is not in your tree; read it in
  the working tree at the path the message gives.
- **Never create a link, a FIFO, a directory or any file in `/Users/user/Think_Before_Speak`.** The live
  runner reads `orchestrator/state/` and `reports/` there. All your writes go in your own scratch
  directory under `$TMPDIR`.
- **This is a narrow check.** Session 10 had its records reviewed as one uncommitted patch
  (`research/review/c05/records-s10/session10_work.diff`, on `ba8c39c`), got the review
  `research/review/c05/records-s10/REVIEW.md` (findings F1 to F6, all low), and then wrote dated answers,
  which no one has checked. Check only those answers and what changed after the reviewed patch. Do not
  re-review the rest of session 10's records.

## What is under review (all in your tree)

1. `reports/INDEPENDENT_REVIEW_C05.md` lines 865 to 899 (the `records-s10` subsection and its answers).
2. `reports/CYCLE_05_STABILIZATION.md` lines 652 to 664 (the last bullet of session 10's entry).
3. `research/proposals/runner_patches/P02-agent-file-links/README.md` lines 174 to 196 (the last note).
4. `research/experiments/C05/session10/evidence.txt` lines 125 to 128 (the note).
5. `research/experiments/C05/session10/README.md` §7 (lines 183 to 214).

## Checks

- **A1 After the review.** Build the reviewed tree in your scratch directory (`git archive ba8c39c`, then
  `git apply` the patch `research/review/c05/records-s10/session10_work.diff` from your tree) and compare
  it with your clean copy of `8e4b28f`. Is every difference either lines added at the end of a file, or a
  new file under `research/review/c05/records-s10/`, or the token ledger (`orchestrator/token_ledger/`,
  written by the runner)? List anything else.
- **A2 Fidelity.** Does each answer address what its finding (F1 to F6 of `records-s10/REVIEW.md`) says,
  and does it say what the finding's source says? In particular: F2's B1, B2 and B7 outcomes and their
  findings against `research/review/c05/records-s09/REVIEW.md`'s checks table; F5's account of G03
  against taskbook lines 440 and 948 to 959; F6's quotation against taskbook lines 427 and 431.
- **A3 Facts.** Recompute or look up every hash, line number, count and command result the answers state:
  among them the unpatched `orchestrator/runner.py` sha256 at `ba8c39c` (`git show ba8c39c:orchestrator/runner.py`),
  the test file's sha256, `.gitignore` line 6, the four git-ignored logs among `evidence.txt`'s 121
  entries (`git check-ignore` in the real repository is read-only and allowed), and the `p02` review's Q5
  and F1. Times that no committed output shows: say so rather than marking them wrong.
- **A4 Governance.** Is anything proposed called approved, or decided for the founder?
- **A5 Wording.** Is anything unclear, or claimed more strongly than the evidence supports? Does any
  answer contradict another record of the same commit?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/records-s10-answers/REVIEW.md`. Number your findings G1, G2, ... in the order found
and never renumber. For each: severity (common brief §4), file and line in your tree, what is wrong, and
the fix. Overall verdict as in common brief §4. Do not start subagents. About 8,000 characters.
