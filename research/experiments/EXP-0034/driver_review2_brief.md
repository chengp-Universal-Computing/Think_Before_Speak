# Review brief, second pass: EXP-0034's driver part 2, version 2, before any held-out call

You are a Reviewer. A first Reviewer found 8 problems (D1 to D8) in version 1 of the code below;
they are in `research/experiments/EXP-0034/driver_review.md`. The Developer then wrote version 2.
Your task has two parts:

1. **Check each fix.** For each of D1 to D8, show with an input whether version 2 now does what
   the registration requires, or not.
2. **Look for new problems in the changed code.** These are the journal and `recover`, the replay
   of an interrupted sender or writer in `attempts` and `run_material`, `save_spend`, the order
   refusals in `run_phase`, the frozen-task check, and the elicitor loop. Look especially for:
   - dollars counted twice or not at all after one or more interruptions;
   - a task that gets more than two attempts, or a different reply than an uninterrupted run
     would use;
   - a refusal that wrongly blocks a run that the registered order allows.

Report only what you can show with an input. You are not asked to approve the code.

## The specification

- `research/experiments/EXP-0034/analysis_plan.md`, sections 3 to 6 and 9.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`, the section "Amendments"
  (Amendment 2, items 2, 4, 6, 10, 12, 13, 15, 18 and 21; Amendment 4).
- `research/experiments/call_costs.py`: the call-cost audit that reads every committed run file.

## The code under review

- `research/experiments/exp_0034.py`, below the line `# ==== part 2`. Its header comment lists
  the version 2 changes.
- The tests: `tests/test_exp_0034_driver_part2.py` and `tests/test_exp_0034_driver_review.py`.

You may read what the code imports: `research/experiments/exp_0024_runs.py`, `exp_0024.py`,
`exp_0024_report.py`, `exp_0034_prompts.py`, `exp_0034_sender.py`,
`research/benchmarks/paired_handoff.py` and `tbs/model_elicitor.py`.

## Do not open

- anything under `research/benchmarks/cross_context_v2/` or `research/experiments/EXP-0034/runs/`;
- anything under `orchestrator/state/cc_v2/`;
- any task file except `research/benchmarks/cross_context_v1/dev.json`.

## No model calls

Never call `run_phase`, `run_material`, `run_chunk`, `attempts` or `run_elicitors` without your
own fake `make_call` or `make_elicitor`. Always pass `pins=lambda: []` and `version=lambda: "fake"`
to `run_phase`, and an `out` made by `tempfile.TemporaryDirectory()`. Never call
`make_cli_call(...)`'s result, `make_model_elicitor(...).ask`, or `cli_version()` with its default
runner. Never run `python3 -m research.experiments.exp_0034` with any command. The tests show
fakes: `Fakes` in `tests/test_exp_0034_driver_part2.py`, and `Kill` and `raising` in
`tests/test_exp_0034_driver_review.py`.

## How to run code

Write a script `orchestrator/state/s43_dr2_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s43_dr2_<name>.py > orchestrator/state/s43_dr2_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Report

Write your findings to `orchestrator/state/s43_driverrev2.md`, rewriting the whole file each time
you add to it.
- Start with one line per D1 to D8: "fixed", "not fixed" or "partly", each with the input you used.
- Then list the new findings (E1, E2, ...). Each has a severity: high (a verdict could change,
  money could be spent outside the rules, or the order broken), medium (a recorded number is
  wrong), or low. Each also has the function, a minimal input, the call, what was observed, and
  what the registration requires.

End your final reply with the new findings as a JSON list of objects with keys `id`, `severity`,
`where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 09:40Z.** If you are not finished then, reply with what you have.
