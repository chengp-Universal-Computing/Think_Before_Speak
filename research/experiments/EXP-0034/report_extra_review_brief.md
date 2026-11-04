# Review brief: EXP-0034's reported-apart analysis parts, before the analysis is run

You are a Reviewer. `research/experiments/exp_0034_report_extra.py` is new. It computes EXP-0034's
parts that are reported apart from the deciding questions:
- Q4 (EXP-0024's `exp_0024_report.q4`, on the labeller's gold and the elicitor rows);
- item 16's flip list (checker v2 0.2's views against checker v1, haiku rows, counted checks);
- Amendment 3's lenient flag reading;
- pass rates by artifact format;
- EXP-0024's rescoring checks (`rescore_mismatches`, `rescore` without dropped checks,
  `referents_left_out`) and the count of jobs the cost cap stopped.

It must only wire registered or frozen functions to the inputs the plan names, and implement
Amendment 3 and item 16 as their text says. Find defects you can show with an input:
- a part computed on the wrong rows, receiver, arm, checks or reading, against analysis plan §7,
  Amendment 2 (items 2, 4, 16 and 20) and Amendment 3;
- the lenient reading differing from Amendment 3's text, or not containing the strict reading;
- Q4's inputs differing from EXP-0024's assembly (`exp_0024_report.analyse` and `main`: the
  labels file's form, the elicitor rows, the gold);
- an exception on an input the runs can produce (an errored row, a missing-material row, an
  empty artifact, a task without a kept check);
- an output that is not valid JSON or that the call-cost audit (`research/experiments/call_costs.py`)
  would read as model calls.

Report only what you can show with an input. You are not asked to approve the code. Keep it short.

## The specification

- `research/experiments/EXP-0034/analysis_plan.md`, §7.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`: the section "Amendments"
  (Amendments 2 and 3).
- `research/experiments/exp_0024_report.py` (EXP-0024's assembly) and
  `research/benchmarks/cross_context.py` (the strict flag rule and the referent outcomes).

## The code under review

`research/experiments/exp_0034_report_extra.py`. You may read what it imports, and the dev run:
`research/experiments/EXP-0034/runs/dev/`, `runs/senders/D11.json`, `D12.json`,
`runs/writers/D11.json`, `D12.json`, and `research/benchmarks/cross_context_v2/dev.json`.
`tests/test_exp_0034_report_review.py` has a `build(out)` that makes a held-out-like directory
from the dev run; use it or copy it.

## Do not open

- `research/benchmarks/cross_context_v2/heldout.json` or `research/benchmarks/cross_context_v2/tasks/H*.json`;
- `research/experiments/EXP-0034/runs/senders/H*.json`, `runs/writers/H*.json`, or anything under
  `runs/gold/` or `runs/heldout/`;
- anything under `orchestrator/state/cc_v2/`.

Never run any `python3 -m research.experiments.exp_0034...` command (they read the held-out tasks
or make model calls). Call `report_extra(tasks, out, labels_path)` only with the dev tasks renamed
`H` + id and a `tempfile.TemporaryDirectory()`; make your own labels and elicit files there. Make
no model call.

## How to run code

Write a script `orchestrator/state/s44_rx_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s44_rx_<name>.py > orchestrator/state/s44_rx_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Report

Write your findings to `orchestrator/state/s44_extrarev.md`, rewriting the whole file each time
you add to it. List them as X1, X2, ..., each with a severity (high: a decision could change;
medium: a reported number is wrong; low), the function, a minimal input, what was observed and
what the registration requires.

End your final reply with the findings as a JSON list of objects with keys `id`, `severity`,
`where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 10:27Z.** If you are not finished then, reply with what you have.
