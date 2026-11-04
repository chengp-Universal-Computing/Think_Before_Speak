# EXP-0009 (pilot): Do long, trap-dense threads take receivers off the ceiling?

- Date: 2026-11-03, runner session 5 of Cycle 1. This is a **pilot**: 2 tasks, a go/no-go
  signal for the design of paired-handoff v3. It tests no hypothesis.
- Why: every handoff hypothesis (H-0001, H-0002, H-0003's second half, H-0004) is blocked by a
  ceiling. In EXP-0003, EXP-0004 and EXP-0008 receivers answered 1 or 0 questions wrong per
  roughly 1000 answers. EXP-0004 suggested longer handoffs with more traps as the first lever
  to try. If that lever does not move haiku, v3 needs a different design: receivers that must
  apply the facts in an artifact, scored by a checker.

## Pre-registration (written 2026-11-03T09:32Z, before any pilot task or receiver output existed)

**Tasks.**
- One fresh general-purpose subagent (default model) writes 2 tasks (P01, P02) in task schema
  0.2.
- It works blind: it opens no repository file other than its output, and its only command is
  the benchmark's `--check` on its own file.
- Each task has a 2,000 to 2,500-word Slack-style thread containing:
  - at least 4 decision chains of three or more values, including one revert;
  - at least 4 near-miss distractors;
  - facts that must be combined, placed at least 300 words apart;
  - corrections, and a proposal that is never adopted.
- Each task has 20 questions (3 direct, 6 superseded, 4 distractor, 4 combine, 3 unknown) and
  4 clarification candidates.
- The tasks have no concepts, so only the prose arm exists. A pilot needs no packet.
- Stored as `research/benchmarks/paired_handoff_v3_pilot/tasks.json`. **Dev data:** never use
  it as held-out v3 data.

**Runs.** Prose arm only:

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_pilot/tasks.json \
    --receiver claude --model haiku --arms prose --repeats 3 --out research/experiments/EXP-0009/haiku.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_pilot/tasks.json \
    --receiver claude --model sonnet --arms prose --repeats 2 --out research/experiments/EXP-0009/sonnet.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_pilot/tasks.json \
    --receiver claude --arms prose --repeats 2 --out research/experiments/EXP-0009/opus.json
```

**Gold check.** The author's gold is a single judgment, so it is checked against the blind
readers.
- A question is **confirmed** if at least one opus or sonnet run answers it as the gold does.
- A question that every opus and sonnet run answers differently from the gold is
  **suspect**. The session then reads the thread for it and records a verdict:
  - gold right: the question is kept as confirmed and counted as hard;
  - gold wrong or ambiguous: the question is dropped.
- No gold is edited.

**Go/no-go rule (for haiku, on confirmed questions).**
- **Go** (long threads are a usable lever for v3): haiku's error rate is at least 5%, counting
  wrong answers to known questions plus fabrications on unknown questions. EXP-0004 and
  EXP-0008 had about 0.1%.
- **No-go** otherwise: v3 should move to work-applying receivers instead.

Opus and sonnet error rates are reported for reference.

## Authoring (real)

- The author subagent ran for 1,865 s, made 4 tool uses and used 260k tokens.
- `--check` on its file reports 2 tasks, 40 questions (6 unknown), 8 clarification
  candidates, `parity_ok: true` and no structure issues.
- Threads are 2,332 words (P01, orders pipeline migration) and 2,382 words (P02, payouts
  API rollout); the session counted these by script. Each has the specified kind mix.
- The author flagged one gold answer as less than certain: P01 q4 (backfill hours = 6). A
  per-task rate was measured with 1 to 4 concurrent tasks, but the final setting runs 5.
- The file was unchanged for 90 s, then frozen at 10:04:01Z (sha256 `f08c1f639122...`). The
  session read none of the tasks' content before the receiver runs.

## Runs (real)

The three commands above ran in parallel at 10:04Z. All exited 0, with no errors and no parse
failures.

| Receiver | Runs | Model reported by the CLI | Mean input tokens | Wall time | Cost USD |
|---|---|---|---|---|---|
| haiku | 6 | `claude-haiku-5-5` | 7821 | 74.8 s | 0.0103 |
| sonnet | 4 | `claude-sonnet-5-5` | 7800 | 43.4 s | 0.0948 |
| opus | 4 | `claude-opus-5-5` | 7795 | 33.4 s | 0.1841 |

```
python3 -m research.experiments.exp_0009     # writes EXP-0009/analysis.json
```

## Results (real output)

- **Gold check.** opus and sonnet answered all 40 questions as the gold does in every run (80
  answers each, 0 wrong). All 40 questions are confirmed and none is suspect, including the
  author-flagged P01 q4.
- **haiku: 4 wrong in 120 answers, an error rate of 0.0333.** Per run (P01, P02):
  - repeat 0: 19 and 20 correct;
  - repeat 1: 20 and 19;
  - repeat 2: 18 and 20.
- **Decision by the pre-registered rule: no-go.** 3.3% is below the 5% threshold. Long,
  trap-dense threads alone do not take haiku far enough off the ceiling for v3.

## Exploratory (not pre-registered): where haiku fails

Every one of haiku's 4 errors is a `combine` question:

| Question | Gold | haiku |
|---|---|---|
| P01 q4: backfill hours | 6 | `UNKNOWN` |
| P01 q19: half-year backfill tasks | 10 | `UNKNOWN` |
| P02 q4: merchants flagged in stage 1 | 84 | `UNKNOWN` |
| P01 q14: tables loaded at cutover | 4 tables | 3 tables, `refund_lines` missing |

- By kind, haiku's error rate is:
  - combine: 4 of 24 answers (16.7%);
  - superseded (36 answers), distractor (24) and direct (18): 0;
  - unknown: 0 fabrications in 18.
- The decision chains (including a revert), near-miss distractors and corrections caused no
  errors at all.
- This matches the only misses in EXP-0004 and EXP-0008: haiku on T07 q4, a combine question
  answered `UNKNOWN`, once on tbs_json and once on tbs_md.
- **Across the three experiments, all 6 haiku errors are combine questions, and 5 of 6 are false
  `UNKNOWN`s.** The receiver does not take the wrong value. It declines to put together facts
  that are stated far apart.

## Interpretation for the v3 design

1. Length plus traps is a weak lever on its own: about 0.1% to 3.3% errors for haiku, and 0%
   for opus and sonnet.
2. The one kind that is off the ceiling is **multi-hop combination of scattered facts**. That
   is also where packet structure could plausibly matter, because a packet can put the related
   facts in one concept. A v3 built around many combine questions (3 or more facts, far apart,
   some needing a fact from a superseded chain) could test H-0001 off the ceiling. Treat this
   as a hypothesis from 2 tasks, not a finding.
3. Work-applying receivers remain the other lever: a deterministic checker scores an artifact
   (a config or a migration plan) instead of quiz answers.

## Limitations

- 2 tasks by one author; 6 haiku runs. The 5% threshold was chosen before the run but is
  arbitrary.
- The kind analysis is post-hoc.
- The tasks are dev data, now spent for design decisions.
