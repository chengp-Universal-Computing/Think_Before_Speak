# Review brief: EXP-0034's analysis assembly, before any held-out reading

You are a Reviewer. `research/experiments/exp_0034_report.py` is new. It runs EXP-0034's
registered analysis on the held-out rows once the runs exist. It must only wire the registered
functions (`research/experiments/exp_0034_analysis.py` and the driver's `gold_account`,
`load_rows`, `material_costs`, `models_apart`, `load_material`, `material`) to the inputs that the
plan and its amendments name. No held-out run exists yet.

Find defects you can show with an input:
- a question computed with the wrong receiver, arm, `keep`, cost input (S, S$, W$) or `apart`,
  against analysis plan §7 and Amendment 2 (items 2 to 11, 18, 20 and 23) and Amendment 4;
- any receiver result printed while a suspect gold check has no verdict, or while a held-out
  chunk is missing;
- a missing-material row (arm 3S or 5 not accepted) counted otherwise than item 4 says;
- a number in the reported parts that is wrong (by-arm, by-task, carried split, sizes, net ratio,
  Q1s on all required checks and on opus-confirmed checks);
- an output that the call-cost audit (`research/experiments/call_costs.py`) would read as model
  calls, or that is not valid JSON.

Report only what you can show with an input. You are not asked to approve the code. Keep it
short: this is a check of one module of about 250 lines.

## The specification

- `research/experiments/EXP-0034/analysis_plan.md`, §7.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`: the section "Amendments"
  (Amendment 2 and Amendment 4).
- EXP-0024's gold check: `gold_check` and `gold_status` in `research/experiments/exp_0024_report.py`.

## The code under review

- `research/experiments/exp_0034_report.py`;
- its tests, `tests/test_exp_0034_report.py`, which build a held-out-like directory from the dev run.

You may read what it imports, and the dev run: `research/experiments/EXP-0034/runs/dev/`, and
`research/experiments/EXP-0034/runs/senders/D11.json`, `D12.json`, `runs/writers/D11.json`,
`D12.json`, and `research/benchmarks/cross_context_v2/dev.json`.

## Do not open

- `research/benchmarks/cross_context_v2/heldout.json` or `research/benchmarks/cross_context_v2/tasks/H*.json`;
- `research/experiments/EXP-0034/runs/senders/H*.json`, `runs/writers/H*.json`, or anything under
  `runs/gold/` or `runs/heldout/` (they may not exist yet);
- anything under `orchestrator/state/cc_v2/`.

Never run `python3 -m research.experiments.exp_0034_report` or `python3 -m research.experiments.exp_0034`
(they read the held-out tasks or make model calls). Call `exp_0034_report.report(tasks, out)` only
with the dev tasks renamed `H` + id and a `tempfile.TemporaryDirectory()`, as the tests do. Make
no model call.

## How to run code

Write a script `orchestrator/state/s44_rr_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s44_rr_<name>.py > orchestrator/state/s44_rr_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Report

Write your findings to `orchestrator/state/s44_reportrev.md`, rewriting the whole file each time
you add to it. List them as R1, R2, ..., each with a severity (high: a verdict could change;
medium: a reported number is wrong; low), the function, a minimal input, what was observed and
what the registration requires.

End your final reply with the findings as a JSON list of objects with keys `id`, `severity`,
`where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 10:25Z.** If you are not finished then, reply with what you have.
