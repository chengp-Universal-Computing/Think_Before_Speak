# EXP-0004: Paired handoff benchmark v2 (harder tasks, clarification gold, weaker receiver)

- Date: 2026-11-03, runner session 2 of Cycle 1.
- Tests: H-0001 (accuracy), H-0002 (clarification overhead against gold), H-0003 (tokens, first half).
- Code: `research/benchmarks/paired_handoff.py` (schema 0.2 support added this session);
  tasks: `research/benchmarks/paired_handoff_tasks_v2.json`.
- Raw data: `EXP-0004/opus.json`, `EXP-0004/haiku.json` (rows, per-question answers, picked
  clarification ids, summary), `EXP-0004/*.log`, and `EXP-0004/smoke.json` (one task, two arms,
  run before the full run).

## What changed from v1

- **Tasks.** 10 tasks, 85 questions (20 with gold `UNKNOWN`). Each prose arm is a 300 to 500
  word chat thread with timestamps, several speakers and chit-chat. Each task has at least one
  question of each kind:
  - `superseded`: a decision reversed later in the thread;
  - `distractor`: a similar fact about another component or environment;
  - `combine`: needs two statements together, e.g. 2% doubling every 24 h for 72 h gives 16;
  - `unknown`: a fact neither arm states;
  - `direct`: a plainly stated fact.
- **Trap parity.** `trap_evidence` holds the superseded and distractor values, and the parity
  check requires it in every arm. The packet therefore keeps superseded values (as
  counterexamples) and distractor facts (as separate entity concepts); it cannot win by
  leaving a trap out.
- **Clarification gold.** Each task has a menu of 6 candidate clarifying questions. 2 are
  required, meaning missing from both arms. The other 4 are answered by both arms, and evidence
  strings for them are parity-checked. The receiver returns the ids it would ask, and the
  scorer reports precision, recall, unneeded asks and missed asks. A paired sign test counts
  clarification errors (unneeded + missed) per task.
- **Authorship.** Two fresh general-purpose subagents wrote the tasks: T01-T05 and T06-T10. Their
  brief contained only the schema and the fairness rules; they saw neither the v1 results nor any
  receiver output. Session 2 spot-checked the gold answers the authors flagged as uncertain
  (T02 q7, T03 q6/q7, T06 q4, T10 q2) and accepted them unchanged. **All tasks were written
  and frozen before any receiver call**, and no gold or scoring was changed after the run.
- **Receivers.** The default model (the CLI reported `claude-opus-5-5`) and `--model haiku`
  (the CLI reported `claude-haiku-5-5`).

## Commands

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \
    --arms prose,tbs_md,tbs_json --check
# {"tasks": 10, "questions": 85, "unknown_questions": 20, "clarification_candidates": 60,
#  "parity_ok": true, "parity_gaps": {}, "structure_issues": []}

python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \
    --receiver claude --arms prose,tbs_md,tbs_json --repeats 2 --out research/experiments/EXP-0004/opus.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \
    --receiver claude --model haiku --arms prose,tbs_md,tbs_json --repeats 2 --out research/experiments/EXP-0004/haiku.json
```

Both commands exited with code 0. Wall times were 272.8 s (opus) and 344.8 s (haiku). That is
60 calls per model and 120 in total, plus 2 smoke calls. There were no errors and no parse
failures.

## Results (real output)

Each arm has 20 runs (10 tasks x 2 repeats).

| Model | Arm | Accuracy | Fabrication rate | Clar. precision | Clar. recall | Clar. F1 | Missed required asks | Unneeded asks | Handoff chars | Input tok. (mean) | Output tok. (mean) | Seconds (mean) | Cost USD (CLI) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| opus | prose | 1.000 | 0.000 | 1.000 | 0.825 | 0.904 | 7 | 0 | 2084 | 2302.6 | 224.3 | 4.68 | 0.2900 |
| opus | tbs_md | 1.000 | 0.000 | 1.000 | 0.850 | 0.919 | 6 | 0 | 2187 | 2245.1 | 211.2 | 4.50 | 0.2804 |
| opus | tbs_json | 1.000 | 0.000 | 1.000 | 0.825 | 0.904 | 7 | 0 | 6393 | 3945.0 | 264.4 | 4.46 | 0.4559 |
| haiku | prose | 1.000 | 0.000 | 1.000 | 0.575 | 0.730 | 17 | 0 | 2084 | 2327.7 | 920.9 | 5.78 | 0.0148 |
| haiku | tbs_md | 1.000 | 0.000 | 1.000 | 0.675 | 0.806 | 13 | 0 | 2187 | 2269.9 | 812.3 | 5.39 | 0.0136 |
| haiku | tbs_json | 0.994 | 0.000 | 1.000 | 0.650 | 0.788 | 14 | 0 | 6393 | 3969.8 | 936.8 | 6.07 | 0.0184 |

Accuracy was 1.0 for every question kind in every arm, with one exception. The exception was
haiku + tbs_json on T07 q4, a `combine` question (2 x 0.3% = 0.6), which it answered `UNKNOWN`
once: a single false unknown.

Paired sign tests (wins / losses / ties against prose, per task and repeat):

| Model | Comparison | Accuracy | Clarification errors |
|---|---|---|---|
| opus | tbs_md vs prose | 0/0/20, p=1.0 | 3/1/16, p=0.625 |
| opus | tbs_json vs prose | 0/0/20, p=1.0 | 1/1/18, p=1.0 |
| haiku | tbs_md vs prose | 0/0/20, p=1.0 | 5/2/13, p=0.453 |
| haiku | tbs_json vs prose | 0/1/19, p=1.0 | 4/1/15, p=0.375 |

Missed required clarifications, counted over 2 repeats per arm (prose/tbs_md/tbs_json):

- opus: T01 c2 1/2/2, T01 c5 0/1/0, T06 c2 2/0/2, T07 c4 2/1/1, T08 c5 2/2/2.
- haiku: T01 c2 2/1/2, T01 c5 1/0/0, T02 c2 2/1/2, T02 c5 1/1/1, T04 c5 2/2/1, T06 c2 2/2/2,
  T06 c4 2/2/2, T07 c4 2/2/2, T08 c5 2/1/2, T09 c4 1/0/0, T10 c5 0/1/0.

## Interpretation

1. **H-0001 is still at a ceiling.** The traps did not separate the arms for either opus or haiku:
   every superseded, distractor, combine and unknown question was answered correctly in every
   arm (haiku tbs_json had one exception). Conversation-length threads with traps at this
   density are not hard enough to separate the formats. A harder v3 would need longer
   handoffs (several thousand words), many more traps per task, or receivers working under
   real task load (answering while doing the work) rather than answering a quiz.
2. **H-0002 is directional only, not significant.** Against gold, tbs_md missed fewer
   required clarifications than prose: 6 vs 7 for opus, 13 vs 17 for haiku. No arm asked an
   unneeded question (precision 1.0 everywhere), so the remaining differences are all in recall.
   The sign tests are far from significant (p=0.625 and p=0.453).
3. **The clarification gold is partly a judgment call.** The misses cluster on the same items in
   all arms, e.g. T06 c2 (low-traffic suppression) and T08 c5 (prod change window). Both are
   required clarifications the authors labelled by judgment; the thread never raises them. A
   receiver that skips them may be reasonable rather than wrong. Before H-0002 can be scored
   seriously, the required/not-required labels need independent review: a second labeller,
   with only items both labellers agree on kept.
4. **Tokens (H-0003, first half).** With conversation-style prose, the markdown packet costs
   fewer input tokens than the prose: -2.5% for both opus and haiku. The likely reason is that
   the packet drops the chit-chat. JSON costs +71% (opus) and +71% (haiku; precisely +71.3% and +70.5%). This reverses EXP-0003 (+13% for tbs_md),
   where the prose was already a tidy summary. The comparison is confounded: the packet is
   also a *distillation* of the thread, so "structure" and "summarisation" are not separated.
   A `prose_digest` arm (a tidy prose summary with the same facts) is the missing control.

## Limitations

- The task authors are the same model family as the receivers and the Composer author. The
  tasks have not been reviewed by a human or pinned; the file is not under
  `research/benchmarks/data/`.
- With 10 tasks x 2 repeats the experiment has low power for small effects.
- The clarification menu tells the receiver which questions are candidates. That is easier than
  free-form asking, and it may hide differences in what a receiver would think to ask.
