# Fact-check brief: EXP-0034's results as written, against the files

You are a fact-checker. Session 44 wrote EXP-0034's results by hand into two documents. Check every
number and claim in them against the files that hold the data. Report each claim that the files do
not support, with the file evidence. You are not asked to judge the design or the conclusions.

## What to check

- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`, these sections:
  - "The gold run";
  - "The gold check's verdict";
  - "The held-out receivers and the elicitors";
  - "The labeller's outcome";
  - "The analysis", with all its subsections.
- `reports/CYCLE_03.md`, the section "Runner session 44".

## The files that hold the data (all may be read)

- `research/experiments/EXP-0034/analysis_heldout.json` (Q1, Q1s, Q5, Q6 and the reported parts)
  and `research/experiments/EXP-0034/analysis_extra.json` (Q4, flips, lenient flags, formats);
- `research/experiments/EXP-0034/runs/`: the `heldout/` and `gold/` chunks, `elicit_*.json`,
  `gold_verdicts.json` and `spend.json`;
- `research/experiments/EXP-0034/labels.json`, and `orchestrator/state/s44_labels_check.txt`
  (the labels check's output);
- `research/benchmarks/cross_context_v2/heldout.json` (the tasks);
- `orchestrator/state/s44_gold_view.txt`, `orchestrator/state/s44_flips.txt` and
  `orchestrator/state/s44_summary.txt` (session 44's views).

## How to run code

Write a script `orchestrator/state/s44_fc_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s44_fc_<name>.py > orchestrator/state/s44_fc_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`.
- Make no model call. Never run `python3 -m research.experiments.exp_0034` with `run`.
- Do not edit any file except your own scratch files.

## Report

Write your findings to `orchestrator/state/s44_factcheck.md`, rewriting the whole file each time
you add to it. List each wrong or unsupported claim as W1, W2, …. Give the document and section,
the exact words, what the files say, and how you checked. Mark each as wrong (a number or fact
differs), misleading (true but likely to be misread) or unsupported (no file holds it). Then
list the parts you checked and found right, briefly.

End your final reply with the findings as a JSON list of objects with keys `id`, `kind`, `where`,
`claim`, `files_say` and `how`.

**Deadline: reply by 11:02Z.** If you are not finished then, reply with what you have.
