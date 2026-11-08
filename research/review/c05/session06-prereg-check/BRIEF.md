# Brief: fresh-context check of a benchmark preregistration proposal (Cycle 05, session 6)

You are a fresh checker. You did not write the document you check, and you must not edit it or
anything else. This is a development check by another context of the same model, not the cycle's
independent review; say what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is given in the message that starts
  you). It is `git archive` of commit `352760b` plus three new files. Work only there and in a
  scratch directory of your own under `$TMPDIR`. Do not read or write
  `/Users/user/Think_Before_Speak`.
- **Do not edit any file in the clean copy.** Scratch scripts go in your own scratch directory; run
  Python with `-I -B`.
- **Do not start subagents.** No network, no model calls, no git operations.
- **Put all your findings in your final reply** (a subagent cannot write report files here).
- **Report by 10:45Z** (read `date -u`); if time runs short, report what you have.

## What to check

The document: `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` (new, PROPOSED). Its stated
purpose is taskbook v3.1 §11's preregistration proposal (`docs/directives/v3.1-cycle05.md`, lines
772 to 858), for the sender design in `research/proposals/CONTEXT_SELECTION_VNEXT.md`.

Its sources, all in the clean copy:

- `docs/directives/v3.1-cycle05.md` (the binding taskbook; §10, §11, §13 to §16 matter most) and
  `governance/FOUNDER_DECISIONS_C05.md`;
- `research/proposals/CONTEXT_SELECTION_VNEXT.md`;
- `research/benchmarks/selected_fact_set.py`, `research/benchmarks/vnext_harness.py`, and their tests
  `tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py`;
- `research/experiments/C05/session05/README.md` (the infrastructure's record, with the findings F1
  to F20 and G1 to G7 the document refers to) and `final_hashes.txt` in the same folder;
- `research/experiments/C05/session06/sample_size.py` and its output `sample_size.out` (new). You may
  rerun it: `python3 -I -B research/experiments/C05/session06/sample_size.py` from the clean copy's
  root;
- `research/experiments/EXP-0044-cross-context-v3-preregistration.md` ("E44:N" is its line N),
  `research/experiments/EXP-0044/analysis_plan.md`, and the held-out analysis files
  `research/experiments/EXP-0034/analysis_heldout.json` and `EXP-0044/analysis_heldout.json`.

Answer each question PASS, FAIL or UNKNOWN, with the evidence:

1. **Accuracy.** Does every number, quotation, line citation ("taskbook line N", "E44:N"), hash,
   file path, function name and CLI command in the document match its source? List each one that
   does not.
2. **Coverage.** Is every requirement of taskbook §11 answered concretely enough that a reviewer
   could check it? Does the appendix map each requirement to the right section?
3. **Statistics.** Are the hypotheses, decision rules, multiplicity handling, sample-size reasoning
   (check the formulas and approximations in `sample_size.py` against its output), the bootstrap,
   the missing-data rules and the ceiling guard sound and consistent? Could any rule bias the result
   toward one arm?
4. **Design validity.** Does C against B isolate selection, and D against C isolate format? Look for
   confounds: B's length limit, the shared sender model, elicitation held fixed, the sender answers
   document, the scoring of sender failures, the pilot's calibration rule. Does anything contradict
   the taskbook or the companion proposal?
5. **Governance.** Does anything claim or imply an approval, a result, a run or a measurement, or
   overstep the taskbook's boundaries (no confirmatory run in this cycle, no paid API, no pin, no
   promotion)?
6. **Internal consistency.** Do the section cross-references (§N) point to the right places? Are
   numbers repeated consistently? Does §12's list of founder decisions cover every choice the body
   leaves open?

## How to report

- Number your findings P1, P2, ... and keep the ids of findings you have already written (add new
  ones at the end).
- For each: severity (high, medium or low), where (section and the quoted text), the evidence (file
  and line), and a proposed fix.
- Then Q1 to Q6 with PASS, FAIL or UNKNOWN and one line each.
- Last, the time you finished (`date -u`).
