# Brief: independent review of session 9's last code answers, `fixes3.diff`, and the patch chain (topic `vnext-infra-fixes3`)

**Kind:** an independent review in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8), by a fresh context. Written by runner session 10
(2026-11-06), which did not write the code under review. Hashed before the Reviewer started
(`research/experiments/C05/session10/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message
that starts you gives its sha256; check it first). Changes to that brief:

- The commit under review is `ba8c39c6…` (the full id is in the message that starts you): HEAD of
  `dev/tbs-stabilization-cycle-05`, runner session 9's commit. Its base for the code is `ec49e32`
  (session 8's commit).
- This brief is not in your clean copy (it was written after the commit). Read it in the working
  tree at the path the message gives, after checking its sha256.
- You may read anything in `research/review/c05/vnext-infra/`, `research/review/c05/vnext-infra-fixes/`
  and `research/experiments/C05/session09/`. A second Reviewer checks session 9's records at the
  same time; the records are not yours to review.

## What is under review

The proposed vNext benchmark infrastructure (PROPOSED, PENDING the founder; not a gate, not a frozen
evaluator, not benchmark data), as committed in `ba8c39c`:
`research/benchmarks/selected_fact_set.py`, `research/benchmarks/vnext_harness.py`,
`tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py` and
`research/experiments/C05/session09/mutate_check.py`.

Session 9 changed them in three patches, all committed in
`research/review/c05/vnext-infra-fixes/`: `fixes.diff` (answers to `research/review/c05/vnext-infra/REVIEW.md`;
checked in `REVIEW.md` of that folder, FX1 to FX5), `fixes2.diff` (answers to FX1 to FX5; checked in
`REVIEW_FIXES2.md`, FY1 to FY3) and `fixes3.diff` (answers to FY1 to FY3). **`fixes3.diff` has had
no check.**

## Checks

- **C1 Patch chain.** In your scratch directory, `git archive ec49e32c0d` and apply `fixes.diff`,
  `fixes2.diff` and `fixes3.diff` in that order (`git apply`). Are the five files byte for byte the
  ones in your clean copy of `ba8c39c`? Which `.py` files did `ba8c39c` change from `ec49e32`
  (`git diff --stat ec49e32 ba8c39c -- '*.py'` in the real repository)? Any code change outside the
  three patches is a finding.
- **C2 FY1.** Is `parse_packet`, and so `identity` through every one of its arguments, now total:
  does every input give a result with problems rather than an exception? Try what you think could
  still raise. Does the wider `except` hide anything that should not be reported as "the packet does
  not load"?
- **C3 FY2.** Does the module docstring's `input_error` now match what `load_context` refuses and
  what the CLI reports as `input_error`?
- **C4 FY3.** Does the mode-000 case run in a test of its own, skip with a reason where the file
  stays readable, and fail when the behaviour it guards is broken (a mutant in a copy)? Did moving
  it out of the earlier test lose anything that test checked?
- **C5 Tests and mutants.** In a copy of your clean copy, from its root, with `-B`:
  `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness`;
  `python3 -B research/experiments/C05/session09/mutate_check.py`;
  `python3 -B research/experiments/C05/session07/mutate_check.py`;
  `python3 -B research/experiments/C05/session05/mutants/mutate_check.py` (each mutates in memory;
  about 1 to 2 minutes each; run long ones in the background). Do the results match what
  `research/experiments/C05/session09/README.md` §5b says?
- **C6 Scope.** Did `fixes3.diff` change anything beyond FY1 to FY3? Is its mutant P27 a fair
  negative control for FY1?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/vnext-infra-fixes3/REVIEW.md`. Number your findings F1, F2, ... in the order
found and never renumber. For each: severity (common brief §4), file and line in `ba8c39c`, what is
wrong, a reproduction and the fix. Overall verdict as in common brief §4. Do not start subagents.
Keep it short (about 8,000 characters).
