# EXP-0044 plan review brief (a fresh Reviewer; runner session 55)

You are a fresh Reviewer, not the Developer. Review one file:
`research/experiments/EXP-0044/analysis_plan.md`, the analysis plan of `cross_context_v3`
(sha256 `0caaeea7cde6b40dd2e228475d65e2fab1bcb4abffb832b0766b39a53080303e`, hashed before any
author was launched). It may not be edited: your findings become dated amendments in the record.

## What to read

- ADR-0006 §3 and §11 (`research/decisions/ADR-0006-cycle4-plan.md`). §3 fixes the test's tasks,
  arms, receivers, cap and decision rule.
- EXP-0034's analysis plan (`research/experiments/EXP-0034/analysis_plan.md`) and its
  "Amendments" section (`research/experiments/EXP-0034-cross-context-v2-preregistration.md`,
  about lines 125 to 310). The plan imports both "as EXP-0034".
- The code the plan names, as needed: `research/experiments/exp_0024_runs.py` (`carried`),
  `exp_0024_analysis.py` (`at_least`, `EPS`, `pass_rate`), `research/pool.py` (`batch_passed`,
  `preregistered`), `exp_0034_prompts.py`, `exp_0034_sender.py`, `exp_0034.py`,
  `exp_0034_report.py`, `research/experiments/exp_0044_briefs.py` and `exp_0044_freeze.py`.

## Questions

1. Where does the plan depart from ADR-0006 §3? Name each place.
2. Is every decision rule computable from rows the driver will have, with no judgment left for
   after the data is seen? Look hardest at Q9's four conditions (the size bound, "forbidden kept
   out"), and at Q5r and Q6r being decided on arm 3S2 "when the v2 arms run".
3. Does importing EXP-0034's plan and amendments create conflicts or gaps? This test has 8 tasks,
   7 arms, no arm 1, no Q4, no labeller and no dev tasks of its own.
4. Can held-out blindness hold? The tasks must not be read before the registered run, and linker
   v2 must be built without them. Is there a leak path?
5. Is the plan feasible on Cycle 4's clock (ADR-0006 §11: code freeze 03:30:10Z on 2026-11-05,
   final-report draft due 05:10:58Z) and within the USD 10 cap?

## Rules

- **Do not read anything under `orchestrator/state/cc_v3/` or
  `research/benchmarks/cross_context_v3/`.** Those are the held-out tasks, which the authors are
  writing now. Do not read the authors' replies.
- No model calls, no harness, no gates, and no edits to any tracked file. Do not start subagents.
- Write your findings as you go to `orchestrator/state/s55_planrev.md`. Give them ids P1, P2, …,
  keep the ids of findings already written, and add new ones at the end. For each, give:
  - its severity (high, medium or low);
  - the plan section;
  - the problem, with the line or text it rests on;
  - a suggested amendment.
- Shell: single commands only, such as `python3 orchestrator/state/s55_planrev_<name>.py >
  orchestrator/state/s55_planrev_<name>.txt 2>&1`. Use no `$`, no heredocs and no pipes. Prefer
  the Read and Grep tools.
- **Deadline:** reply by 19:40Z with the final list. Reply earlier if you are done.
