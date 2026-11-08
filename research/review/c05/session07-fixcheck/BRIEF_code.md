# Brief: fresh-context check of the fixes to the harness change (Cycle 05, session 7)

You are a fresh checker. You did not write the code or its fixes, and you must not edit anything.
This is a development check by another context of the same model, not the cycle's independent
review. Say what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is in the message that starts you):
  `git archive` of commit `2fa5041` plus the files listed in `fixcheck_brief_hashes.txt`, as hashed.
  Work only there and in a scratch directory of your own under `$TMPDIR`. Do not read or write
  `/Users/user/Think_Before_Speak`.
- **Do not edit any file in the clean copy.** Mutated copies go in your scratch directory. Run
  Python from the clean copy's root with `-B`, for example
  `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set`.
- **Do not start subagents.** No network, no model calls, no git operations.
- **Put all your findings in your final reply.**
- **Report by the deadline in the message that starts you** (read `date -u`).

## What happened before you

- A first fresh checker reviewed a change to `research/benchmarks/vnext_harness.py` and its tests:
  the frozen intent (P1), the `assign` example (P16) and `assign --verify`. Its findings, K1 to
  K11, are `research/review/c05/session07-harness-check/FINDINGS.md`.
- The code and tests were then changed to answer them:
  `research/review/c05/session07-fixcheck/harness_fixes2.diff`, from the checked version to the
  current one.
- The preregistration proposal `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` was updated
  for K1 and K11: `research/review/c05/session07-fixcheck/prereg_updates.diff`, against `2fa5041`.
- The answers are in `research/experiments/C05/session07/README.md` §3a.

## What to check

1. **Each answer.** For each of K1 to K11: fixed, fixed in part, not fixed, or recorded (not
   changed). One line each, with the place in the code or text.
2. **New errors in the fixes.** Look at:
   - `SelectionFailure` and `HarnessDefect`, and which refusal raises which;
   - `first_difference` and the mismatch message;
   - the canonical-JSON comparison in `verify_assignment`, and the duplicate-key hook;
   - the CLI's exit codes and its `kind` field;
   - the help texts;
   - the new tests, including `usage_variants` and `test_every_docstring_command_runs`.

   Find inputs that crash, pass wrongly or exit with a misleading code. Try your own mutants of the
   fixed code, in your scratch directory.
3. **The preregistration's updates.** Do they agree with the code now? Do they leave any statement
   of the old behaviour, or add an inconsistency (section references, counts, §12's list)?
4. **Regressions.** Does anything earlier break or weaken? Look at the pinned assignment hash, the
   example digest, session 5's smoke outputs, and the existing tests and their assertions.

## How to report

- Number new findings L1, L2, ... and keep the ids of findings you have already written (add new
  ones at the end).
- For each: severity (high, medium or low), where, evidence (a command and its output, or file and
  line), and a proposed fix.
- Then the K1 to K11 table, and PASS, FAIL or UNKNOWN for each of the four checks, with one line
  each.
- Last, the time you finished (`date -u`).
