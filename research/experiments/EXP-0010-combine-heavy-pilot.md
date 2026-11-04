# EXP-0010 (pilot): Do combine-heavy long threads take receivers off the ceiling?

- Date: 2026-11-03, runner session 6 of Cycle 1. This is a **pilot**: 2 tasks, a go/no-go
  signal for the design of paired-handoff v3. It tests no hypothesis.
- Why: every handoff hypothesis (H-0001, H-0002, the second half of H-0003, H-0004) is blocked
  by a ceiling. EXP-0009 found that length plus traps leaves haiku at 3.3% errors, but every
  haiku error in EXP-0004, EXP-0008 and EXP-0009 (6 of 6) was a `combine` question. In the
  EXP-0009 pilot, haiku got 16.7% of combine answers wrong. The questions it missed needed 4 or
  5 facts and arithmetic; the 3-fact ones it answered. This pilot tests whether a task built
  mostly from such questions gets haiku's error rate high enough for v3 to detect
  differences between arms.

## Pre-registration (written 2026-11-03T10:12Z (file created 10:12:41Z), before any pilot task or receiver output existed)

**Tasks.**
- Two fresh general-purpose subagents (default model) write one task each: author A writes
  C01, author B writes C02, in task schema 0.2.
- They work blind. Each opens no repository file other than its own output file. Its only
  commands are the two checks below, run on its own file.
- Each task has a Slack-style thread of 2,000 to 2,600 words with 4 or more participants,
  decision chains (at least one revert), near-miss distractors and corrections.
- Each task has 20 questions: 12 `combine`, 2 `direct`, 2 `superseded`, 2 `distractor` and
  2 `unknown`. It also has 4 clarification candidates: 2 required and 2 answered by the thread.
- Combine questions must meet all of these, checked by `research/benchmarks/combine_check.py`
  (written before any task existed):
  - Each has at least 3 evidence strings. These are exact substrings of the thread.
  - The smallest window containing one occurrence of every evidence string spans at least
    300 words.
  - At least 6 are deep, with 4 or more evidence strings.
  - At least 4 need the current value of a decision that changed, and carry the superseded
    values as `trap_evidence`.
  - At least 3 have set answers (`options`) whose members are added or removed in different
    places.
  - At least 3 have numeric answers computed by simple exact arithmetic.
- The authors are told:
  - every answer must follow unambiguously from the thread for a careful reader;
  - each combine question must say what to combine, naming the quantities or decisions
    involved, without stating the facts themselves;
  - numeric gold must be exact.
- No concepts, so only the prose arm exists. A pilot needs no packet.
- Stored as `research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json`. **Dev data:** never
  use it as held-out v3 data.

**Acceptance before any receiver call.**
- `python3 -m research.benchmarks.paired_handoff --tasks <file> --arms prose --check` exits 0.
- `python3 -m research.benchmarks.combine_check <file>` exits 0. Its warnings (a numeric gold
  that also appears as a number in the thread) are reported, not blocking.
- If a check fails, that author gets one repair round. The session never edits task content.
- The merged file is frozen and its sha256 recorded before any receiver call. The session reads
  no task content before the runs; it sees only checker output.

**Runs.** Prose arm only, same receivers and repeats as EXP-0009:

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json \
    --receiver claude --model haiku --arms prose --repeats 3 --out research/experiments/EXP-0010/haiku.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json \
    --receiver claude --model sonnet --arms prose --repeats 2 --out research/experiments/EXP-0010/sonnet.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json \
    --receiver claude --arms prose --repeats 2 --out research/experiments/EXP-0010/opus.json
```

**Gold check.** Same rule as EXP-0009.
- A question is **confirmed** if at least one opus or sonnet run answers it as the gold does.
- It is **suspect** if every opus and sonnet run disagrees with the gold. The session then reads
  the thread for that question and records a verdict:
  - gold right: the question is kept and counted as hard;
  - gold wrong or ambiguous: the question is dropped.
- No gold is edited.

**Go/no-go rule (haiku, on confirmed plus kept questions).**
- **Go:** haiku's error rate is at least **10%**. Errors are wrong answers to known questions
  plus fabrications on unknown questions. If go, v3 is built combine-heavy, as described in
  EXP-0009.
- **No-go** otherwise. v3 then moves to work-applying receivers: the receiver produces an
  artifact, such as a config or a migration plan, and a deterministic checker scores it.

**Reported, not decisive:**
- haiku's error rate on combine questions only, on deep versus 3-fact combine questions, and on
  trap-carrying, set and numeric combine questions;
- the share of haiku errors that are false `UNKNOWN`s;
- opus and sonnet error rates;
- the number of suspect and dropped questions.

```
python3 -m research.experiments.exp_0010 [--keep C01:q7 ...]   # writes EXP-0010/analysis.json
```

Power note: v3 compares arms within the same task and repeat. At a 10% base error rate, 10 tasks ×
20 questions × 3 repeats gives about 60 errors per arm and model. A modest effect would still
be hard to detect. 10% is the floor for a usable design, not a guarantee of one.

## Authoring (real)

- Both authors were launched at about 10:13Z, right after the pre-registration.
  - **Author A (C01, thumbnail-service capacity plan):** 1,543 s, 26 tool uses, 86k tokens. Its
    first draft had 1,755 words, under the minimum, so it added chit-chat lines that change no
    decision.
  - **Author B (C02, mobile release train):** 1,895 s, 9 tool uses, 125k tokens. It could not
    see exit codes, because appending `; echo $?` was denied. The session re-ran both checks on
    the merged file (below).
- Both authors report both checks passing, 0 combine-check warnings, and no gold they are less
  than fully certain about.
- `orchestrator/state/freeze_c_pilot.py` merged the two files after a 30 s stability window. It
  prints metadata only. **Frozen at 10:46:31Z**, sha256
  `c6be8e2ed04bff1585d794dbf80bcd62c081e5ea4096db854796c04d15b72d3c`. Source hashes:
  - C01.json `b133c075dfc6...`
  - C02.json `66de5c27750e...`
- Acceptance checks on the merged file:
  - `paired_handoff --check`: exit 0, 40 questions (4 unknown), 8 clarification candidates,
    `parity_ok: true`, no structure issues.
  - `combine_check`: `ok: true`, no issues, 0 warnings.

| Task | Words | Combine evidence strings | Smallest window (words) | Deep | Trap-carrying | number / option / options |
|---|---|---|---|---|---|---|
| C01-thumbr-capacity | 2,200 | 4 to 8 | 655 to 1,764 | 12 | 12 | 7 / 2 / 3 |
| C02-kestrel-7-4-release-train | 2,293 | 3 to 6 | 919 to 1,574 | 11 | 12 | 5 / 4 / 3 |

- The session read no task content before the runs, only checker output and metadata.

## Runs (real)

`orchestrator/state/run_c_pilot.py` ran the three pre-registered commands in parallel. They are
the same arguments in a different order, and each log is in `EXP-0010/<model>.log`. Start
10:46:36Z, end 10:47:47Z. All exited 0, with 0 receiver errors and 0 parse failures.

| Receiver | Runs | Model reported by the CLI | Mean input tokens | Mean output tokens | Wall time | Cost USD |
|---|---|---|---|---|---|---|
| haiku | 6 | `claude-haiku-5-5` | 7415 | 2491 | 71.1 s | 0.0110 |
| sonnet | 4 | `claude-sonnet-5-5` | 7393 | 997 | 34.6 s | 0.1032 |
| opus | 4 | `claude-opus-5-5` | 7389 | 794 | 31.6 s | 0.1900 |

## Results (real output of `python3 -m research.experiments.exp_0010`)

- **Gold check.** opus and sonnet answered all 40 questions as the gold does in every run: 80 of
  80 each. All 40 questions are confirmed, none is suspect, and none was dropped.
- **haiku: 0 wrong in 120 answers, an error rate of 0.0.** Every run scored 20 of 20, with 0
  false UNKNOWNs and 0 fabrications.
- **Decision by the pre-registered rule: no-go.** 0% is below the 10% threshold.
- Error rate by class, for haiku, opus and sonnet alike: 0 in combine (haiku 72 answers), deep
  combine (69), trap-carrying combine (72), number combine (36), set combine (18), option
  combine (18), direct, superseded, distractor, and unknown (0 fabrications).

## Exploratory (not pre-registered)

**What the questions looked like.** The session read them after the runs. They are genuinely
multi-hop. Examples:

- workers needed across 3 launch regions: 3 peak rates, the current size list (one size added,
  one dropped, one parked) and the per-worker rate (8 evidence strings);
- whether a monthly compute cost fits the budget: a floor billed at a reserved price, the rest
  on demand, and the current autoscaling maximum after a revert (8);
- who makes a rollout call: a stage start date, a stage duration that changed, a role rule, and
  an engineer's PTO crossed with the on-call rota (5);
- current device-matrix size after drops, a restore and swaps on two platforms (6).

haiku answered every one correctly in all 3 runs.

**Against EXP-0009.**
- haiku's combine errors were 4 of 24 there and 0 of 72 here (two-sided Fisher exact p =
  0.0032). Over all questions it was 4 of 120 against 0 of 120 (p = 0.12). The tasks and authors
  differ, so this is a post-hoc comparison.
- The design difference that stands out is the **cue**. The pre-registered author instruction
  here was that every combine question names what to combine ("Using the current per-worker
  throughput and ..."). In EXP-0009, two of the three questions haiku answered with a false
  UNKNOWN name no inputs:
  - P01 q19: "How many half-year tasks will the backfill DAG create?"
  - P02 q4: "How many merchants will be flagged into v2 during stage 1?"
  
  The third, P01 q4, names them and was missed once in 3 runs.
- **Post-hoc hypothesis (H-0006):** what made combine questions hard was the uncued
  combination, not the number of hops, the distance between facts, or traps. Uncued means the
  receiver must notice which facts are relevant, and that the answer can be derived despite
  "Do not infer or guess". This rests on 2 + 2 tasks and cannot be separated from author
  differences. A cue ablation on the same tasks can separate them (see the handoff).

**Clarification picks.**
- haiku picked no clarifying question in any of its 6 runs: required-ask recall 0 of 12, no
  unneeded asks.
- opus and sonnet each picked only C02 c1: recall 2 of 8 each, no unneeded asks.
- In v2, every arm asked every blind-confirmed required question.
- These "required" labels are each author's single judgment and have **not** been
  blind-relabelled. EXP-0006 confirmed only 5 of 20 such labels on v2, so this is not evidence of
  anything yet. If two blind labellers confirm them, clarification on long threads may be off
  the ceiling even though answers are not.

## Interpretation for the v3 design

1. Cued quiz questions are at a ceiling for haiku even with 4 to 8 scattered facts, decision
   chains with reverts, and traps. A quiz v3 built this way would not separate arms.
2. Under the pre-registered rule, v3 moves to **work-applying receivers**. The receiver gets the
   handoff and a work order, such as "write the launch config", and produces an artifact that a
   deterministic checker scores field by field. The field names are a much weaker cue than
   "Using X and Y, compute Z": the receiver must find the relevant facts itself, which is what
   real handoffs require.
3. A cheap check comes first: a **cue ablation** on these same two dev tasks. The combine
   question texts are rewritten blind with the cues removed, the gold is kept, and the run is
   repeated. It tests H-0006 within the same tasks:
   - If uncued questions put haiku at 10% or more, with gold still confirmed by opus or sonnet,
     v3 can stay a quiz with uncued questions and reuse all existing tooling.
   - If not, the work-applying build is needed.

**Follow-up (same session).** The cue ablation ran as EXP-0011
(`EXP-0011-cue-ablation.md`) and was also **no-go**. Uncued, haiku made 1 error in 120 answers
against 0 in 120 for the concurrent cued control, so H-0006 is not supported. v3 therefore uses
work-applying receivers.

## Limitations

- 2 tasks by 2 authors, 6 haiku runs. The 10% threshold was chosen before the run but is
  arbitrary.
- Each author knew that combine questions were the point. The cue instruction was deliberate,
  to make every gold answer derivable, and it may be the reason the questions were easy.
- The class analysis is post-hoc. The tasks are now spent on design decisions and are dev data.
- Cost: 14 receiver calls, $0.30. Authoring: 2 subagents, 211k tokens.

## Side artifact in the same session (not part of the pilot)

- `tbs/candidates/compact_render.py` is a candidate compact plain-text rendering of a packet.
  It drops the hash, sender, receiver, ids and headings, and groups relations by target name.
  `render_markdown` is unchanged, and the candidate is not wired into any benchmark arm.
- Offline measurement on the 10 v2 tasks: characters and words only. Tokens were **not**
  measured.

  | Rendering | Mean characters | Mean words |
  |---|---|---|
  | tbs_md | 2187 | 327 |
  | compact | 1786 | 272 |
  | prose_digest | 1431 | 239 |

  - compact is 0.817 of tbs_md in characters and 0.833 in words;
  - compact is 1.248 of the digest in characters and 1.140 in words;
  - every evidence, trap and clarification-evidence string is present on all 10 tasks
    (`tests/test_compact_render.py`).
- Test it for harm only on a benchmark that can detect harm.
