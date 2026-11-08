# Note (added 2026-11-08): what this folder is

These outputs are the first reproduction run of Cycle 05.1. The new tests ran on the unchanged
code (`35a144b`) in the real working tree, between 06:4xZ and 06:5xZ on 2026-11-08. The tests were
early drafts. Several test files were changed after that run, so this folder does not show the
committed tests' results. The Reattach class in `tests/test_c05_1_recovery.py` is one example
(review g03-p01 F14: the line numbers cited here are 213 and 243, against 221 and 251 in `7f431a2`).

The record of the committed tests is `research/experiments/C05_1/reproduce/`. There,
`research/experiments/C05_1/reproduce.py` runs the candidate commit's `tests/test_c05_1_*.py`,
unchanged, against clean `git archive` copies of both the base and the candidate. The final run
for the final commit is listed in `reports/C05_1_REMEDIATION.md`.

These files are kept as they are (history is immutable).
