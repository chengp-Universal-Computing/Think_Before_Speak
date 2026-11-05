# Review brief, fourth pass: EXP-0034's driver part 2, version 4, before any held-out reading

You are a Reviewer. Three earlier Reviewers found problems in this code:
- D1 to D8 in version 1 (`research/experiments/EXP-0034/driver_review.md`);
- E1 to E7 in version 2 (`research/experiments/EXP-0034/driver_review2.md`);
- F1 to F3 in version 3 (`research/experiments/EXP-0034/driver_review3.md`).

The Developer then wrote version 4, the current file. Your task has two parts:

1. **Check the F fixes.** For each of F1 to F3, show with an input whether version 4 now does
   what the registration requires.
2. **Look for new problems in version 4's changes,** and in the code paths of the phases that
   have not run yet: `run --phase gold`, `run --phase heldout` (12 chunks) and
   `run --phase elicit`. Version 4's changes are the pre-pass in `run_material`, the `run` field
   on spend entries (`save_spend` and `recover`), and the journal rewrite through `os.replace`.
   See them with
   `git diff --no-index -U3 orchestrator/state/s43_exp_0034_v3.py research/experiments/exp_0034.py > orchestrator/state/s44_dr4_diff.txt 2>&1`
   (version 3 is the saved copy `orchestrator/state/s43_exp_0034_v3.py`, sha256 `bf4d692b…`).
   Look especially for:
   - a call that starts once the recorded total, including every returned call, reaches USD 15;
   - dollars counted twice or not at all, in the spend file, a record, or the call-cost audit;
   - a normal run, with no interruption, of the gold, held-out or elicit phase that behaves
     differently from version 3, refuses when the registered order allows it, or writes a record
     the analysis functions (`load_rows`, `gold_account`, `material_costs`) cannot read.

Report only what you can show with an input. You are not asked to approve the code. Keep it
short: this is a check of a small change, not a full review.

## The specification

- `research/experiments/EXP-0034/analysis_plan.md`, sections 3 to 6.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`: the section "Amendments"
  (Amendment 2, items 2, 4, 10, 12 and 13; Amendment 4), and the section "Driver, part 2", which
  records the reviews and the fixes.
- `research/experiments/call_costs.py`: the call-cost audit.

## The code under review

- `research/experiments/exp_0034.py`, below the line `# ==== part 2`. Its header comment lists
  the version 2, 3 and 4 changes.
- The tests: `tests/test_exp_0034_driver_part2.py` and `tests/test_exp_0034_driver_review.py`.

You may read what the code imports: `research/experiments/exp_0024_runs.py`, `exp_0024.py`,
`exp_0024_report.py`, `exp_0034_prompts.py`, `exp_0034_sender.py`, `exp_0034_analysis.py`,
`research/benchmarks/paired_handoff.py` and `tbs/model_elicitor.py`.

## Do not open

- anything under `research/benchmarks/cross_context_v2/` or `research/experiments/EXP-0034/runs/`;
- anything under `orchestrator/state/cc_v2/`;
- any task file except `research/benchmarks/cross_context_v1/dev.json`.

## No model calls

Never call `run_phase`, `run_material`, `run_chunk`, `attempts`, `run_elicitors` or
`ModelCheck.run` without your own fake `make_call` or `make_elicitor`. Always pass
`pins=lambda: []` and `version=lambda: "fake"` to `run_phase`, and an `out` made by
`tempfile.TemporaryDirectory()`. Never call `make_cli_call(...)`'s result,
`make_model_elicitor(...).ask`, or `cli_version()` with its default runner. Never run
`python3 -m research.experiments.exp_0034` with any command. The tests show fakes: `Fakes` in
`tests/test_exp_0034_driver_part2.py`, and `Kill`, `raising` and `elicitor_class` in
`tests/test_exp_0034_driver_review.py`.

## How to run code

Write a script `orchestrator/state/s44_dr4_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s44_dr4_<name>.py > orchestrator/state/s44_dr4_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Report

Write your findings to `orchestrator/state/s44_driverrev4.md`, rewriting the whole file each time
you add to it.
- Start with one line per F1 to F3: "fixed", "not fixed" or "partly", each with the input you
  used.
- Then list the new findings (G1, G2, ...). Each has a severity: high (a verdict could change,
  money could be spent outside the rules, or the order broken), medium (a recorded number is
  wrong), or low. Each also has the function, a minimal input, the call, what was observed, and
  what the registration requires.

End your final reply with the new findings as a JSON list of objects with keys `id`, `severity`,
`where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 10:22Z.** If you are not finished then, reply with what you have.
