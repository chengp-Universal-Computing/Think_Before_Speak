# Brief: fresh-context check of the fixes to a preregistration proposal (Cycle 05, session 6)

You are a fresh checker. You did not write the document or its fixes, and you must not edit
anything. This is a development check by another context of the same model, not the cycle's
independent review. Say what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is in the message that starts you):
  `git archive` of commit `352760b` plus the files listed in `fixcheck_brief_hashes.txt`, as hashed.
  Work only there and in a scratch directory of your own under `$TMPDIR`. Do not read or write
  `/Users/user/Think_Before_Speak`.
- **Do not edit any file in the clean copy.** Scratch scripts go in your scratch directory; run Python
  with `-I -B`.
- **Do not start subagents.** No network, no model calls, no git operations.
- **Put all your findings in your final reply** (a subagent cannot write report files here).
- **Report by 10:56Z** (read `date -u`); if time runs short, report what you have.

## What happened before you

A first fresh checker reviewed `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` and found
P1 to P23 (`research/review/c05/session06-prereg-check/FINDINGS.md` in the clean copy). The
document was then revised to answer them. The changes are
`research/review/c05/session06-prereg-fixcheck/prereg_fixes.diff` (the document) and
`sample_size_fixes.diff` (the sample-size script, which gained 52- and 60-task power figures, the
median SD and revised call counts). Its new output is
`research/experiments/C05/session06/sample_size.out`; the first output is `sample_size_v1.out`.

## What to check

1. **Each answer.** For each of P1 to P23: is it fixed by the revision, fixed in part, or not fixed?
   One line each, with the place in the revised text.
2. **New errors in the fixes.** Check every new or changed number against `sample_size.out` (you may
   rerun `python3 -I -B research/experiments/C05/session06/sample_size.py` from the clean copy's
   root and compare). Check every new citation and quotation against its source: the taskbook
   `docs/directives/v3.1-cycle05.md`; `research/proposals/CONTEXT_SELECTION_VNEXT.md`;
   `research/hypotheses/H-0001-tbs-handoffs.md`; `research/experiments/EXP-0019-tight-budget-length-matched.md`;
   `research/experiments/EXP-0044-cross-context-v3-preregistration.md` ("E44:N" is its line N);
   `research/experiments/EXP-0044/analysis_plan.md`; and the code in `research/benchmarks/`.
3. **New design or statistics problems** that the fixes introduce, for example:
   - rules that now conflict;
   - a precedence that is still unclear;
   - a decision rule that could still favour one arm;
   - the move from 40 to 60 tasks and the new arm C\*;
   - the switch to message words for the length conditions, and to t intervals for decisions;
   - the earlier closing of amendments.
4. **Consistency.** Do the section references, §12's list of founder decisions and the appendix
   still match the body?

## How to report

- Number new findings R1, R2, ... and keep the ids of findings you have already written (add new
  ones at the end).
- For each: severity (high, medium or low), where (section and quoted text), evidence (file and
  line), and a proposed fix.
- Then the P1 to P23 table (fixed, in part, not fixed), and an overall PASS, FAIL or UNKNOWN for each
  of the four checks above, with one line each.
- Last, the time you finished (`date -u`).
