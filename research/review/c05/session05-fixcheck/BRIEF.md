# Brief: fresh-context check of the fixes to the vNext benchmark infrastructure (Cycle 05, session 5)

You are a fresh reviewing context. You did not write this code and you must not edit it. A first
checker reviewed an earlier version and reported 20 findings; the code was then changed to answer
them. Your job is narrower: **check the changes**, for correctness and for new holes they open.
This is a development-time check, not the cycle's formal independent review.

## Where to work

- A clean copy is at `/tmp/claude-501/c05s05-fixcheck`: `git archive` of commit `dad4d48` plus the
  four changed files (final versions). Work **only** there. Do not read or write anything under
  `/Users/user/Think_Before_Speak` except this brief.
- In the copy, `review_input/FIRST_CHECK_FINDINGS.md` is the first checker's report (findings F1 to
  F20), and `review_input/fixes.diff` is the diff from the version it checked to the final one.
- Put scratch scripts and their outputs in the copy (for example `scratch/NAME.py` run as
  `python3 scratch/NAME.py > scratch/NAME.txt 2>&1` from the copy's root), and read outputs with the
  Read tool. No network, no git commands, no model calls, and do not start subagents.
- Your findings go in your **final reply** (the harness refuses a subagent's Write of a findings
  file). Number them G1, G2, ... and keep the numbers stable if you revise.

## The four files

- `research/benchmarks/selected_fact_set.py`
- `research/benchmarks/vnext_harness.py`
- `tests/test_selected_fact_set.py`
- `tests/test_vnext_harness.py`

## What to check (answer each PASS, FAIL or UNKNOWN, with the evidence you ran)

1. **Does each change answer its finding?** For F1 to F16, F18 and F19, does the change fix what
   the finding describes, without breaking anything the earlier version did right? In particular:
   `identity` now requires each delivered text to be byte for byte the canonical rendering; the new
   grounding rule for facts without a source; the value-in-a-cited-span rule; the relaxed span domain;
   the Cf refusal; the case and space folding of keys; the iterative cycle check; the Williams design
   (`williams_rows`, `assignment`, `carryover`) and its balance claims for even and odd numbers of
   arms; `verify_assignment` and `verify_manifest` with `expected_hash`; the CLI's `--task`.
2. **New holes.** Can a valid SFS now fail to render, fail its own identity check, or crash any
   function? Can two arms that differ still pass `identity`? Does any new rule refuse input that
   the module's docstring says is allowed, or accept input it says is refused?
3. **Tests.** Run `python3 -m unittest tests.test_selected_fact_set tests.test_vnext_harness` in the
   copy and report the result line. Do the new tests test what their names say? Does any test do
   network, git or credential work, write outside temporary directories, or depend on the time or
   the machine?

For each finding: severity (high, medium, low), the file and line, a reproduction you ran (command
and output), and a proposed fix. Report by **09:40Z** (read `date -u`); if time runs short, report
what you have and mark the rest UNKNOWN.
