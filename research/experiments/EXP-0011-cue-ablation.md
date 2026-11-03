# EXP-0011 (pilot): Does removing the input cue from combine questions take haiku off the ceiling?

- Date: 2026-11-03, runner session 6 of Cycle 1. This is a **pilot** on the EXP-0010 dev tasks
  and a direct test of the post-hoc hypothesis H-0006. It decides which v3 to build.
- Why: in EXP-0010, haiku answered all 72 cued combine answers correctly. Every question named its
  inputs ("Using X and Y, ..."). In EXP-0009, two of haiku's three false-UNKNOWN questions named
  no inputs. Keeping the tasks and gold fixed and changing only the cue separates the cue from
  author and task differences.

## Pre-registration (written 2026-11-03T10:51Z (file created 10:51:16Z), before any uncued question or receiver output existed)

**Materials.**
- One fresh general-purpose subagent (default model), the rewriter, reads the frozen EXP-0010
  file (`research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json`, sha256
  `c6be8e2ed04b...`). It rewrites the `text` of the 24 combine questions only, removing the input
  cue:
  - **Remove** any clause that tells the reader which facts, people's numbers, rules or changes
    to use. Examples: "Using Marcus's peak upload rate ... and the current per-worker
    throughput,"; "Taking into account every region that was added to or removed from ...";
    "Applying Marcus's rule for ...".
  - **Keep:**
    - what is asked and its scope (region, platform, "at launch", "currently");
    - the unit;
    - the answer format, with the "One of:" and "Any of:" option lists byte-identical;
    - any hypothetical condition the thread does not state, so the question keeps exactly one
      correct answer, which is the existing gold.
- Everything else is unchanged and checked by `research/benchmarks/cue_ablation.py`:
  - the prose;
  - the gold, evidence, trap_evidence, kind, type and id of every question;
  - the text of every non-combine question;
  - the clarifications;
  - the option suffix of every combine question.
- Stored as `research/benchmarks/paired_handoff_v3_cue_ablation/tasks.json`, frozen with its sha256
  before any receiver call. **Dev data.**

**Runs** (prose arm). Uncued:

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_cue_ablation/tasks.json \
    --receiver claude --model haiku --arms prose --repeats 3 --out research/experiments/EXP-0011/haiku.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_cue_ablation/tasks.json \
    --receiver claude --model sonnet --arms prose --repeats 2 --out research/experiments/EXP-0011/sonnet.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_cue_ablation/tasks.json \
    --receiver claude --arms prose --repeats 2 --out research/experiments/EXP-0011/opus.json
```

Concurrent cued control on the unchanged EXP-0010 file, to rule out drift since EXP-0010:

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json \
    --receiver claude --model haiku --arms prose --repeats 3 --out research/experiments/EXP-0011/haiku_cued.json
```

**Gold check.** Same rule as EXP-0009 and EXP-0010, applied to the uncued runs.
- A question is **confirmed** if at least one opus or sonnet run answers it as the gold does.
- It is **suspect** if every opus and sonnet run disagrees. The session then reads the
  question and records a verdict:
  - gold right: kept;
  - the rewrite made it ambiguous or changed its answer: dropped.

**Decision rule (haiku, uncued, on confirmed plus kept questions, all 40 questions as in
EXP-0010).**
- **Go for an uncued-quiz v3:** haiku's error rate is at least **10%**. v3 then reuses the
  existing quiz tooling, with uncued combine questions.
- **No-go:** v3 is built with work-applying receivers, as EXP-0010 prescribes.

**Reported, not decisive:**
- haiku's error rate on combine questions, uncued versus the concurrent cued control;
- a per-question sign test on haiku errors over the scored combine questions, uncued versus
  cued;
- false UNKNOWNs and fabrications;
- opus and sonnet error rates.

```
python3 -m research.experiments.exp_0011 [--keep C01:q7 ...]   # writes EXP-0011/analysis.json
```

## Materials (real)

- **Rewriter:** one fresh general-purpose subagent, 240 s, 3 tool uses, 72k tokens. It wrote the
  24 texts to `orchestrator/state/v3_cue_ablation/texts.json`, and
  `orchestrator/state/apply_cue_texts.py` built the file and ran the check (`"ok": true`).
- It kept part of the original clause in 3 questions to keep the answer unique:
  - C01 q12: the cost depends on an assumed load, so "if every launch region ran at its
    autoscaling maximum" stays;
  - C02 q10: names which gate is meant ("the crash-free users gate");
  - C02 q14: names the Android rollout.
- **Frozen at 10:57:19Z**, after a 30 s stability window. sha256
  `daa72bbdf2ce1a1defafbff14a87e03491dd305b5aad85d2e715c3bfb697a811`.
  - `cue_ablation` check: exit 0, 24 combine questions, no issues.
  - `paired_handoff --check`: exit 0, `parity_ok: true`, no structure issues.
- The session did not read the uncued texts before the runs.
- After the runs, the session read 9 of the 24 pairs. The cues are gone: the texts average 17.1
  words uncued against 34.6 cued. For example:
  - cued: "Using Marcus's peak upload rate for eu-west-1, the number of thumbnail sizes generated
    per upload at launch, and the current per-worker throughput, how many workers does
    eu-west-1 need at peak?";
  - uncued: "How many workers does eu-west-1 need at peak?"
  - cued: "Using the base regression suite size, the cases added for offline maps, the cases
    retired for the old onboarding, the current number of testers and the planning throughput
    per tester, how many days does one full 7.4 regression pass take?";
  - uncued: "How many days does one full 7.4 regression pass take?"

## Runs (real)

`orchestrator/state/freeze_run_cue.py run` ran the 4 pre-registered commands in parallel. They are
the same arguments in a different order, and each log is in `EXP-0011/<name>.log`. Start
10:57:19Z, end 10:58:58Z. All exited 0, with 0 receiver errors and 0 parse failures.

| Run | Runs | Model reported by the CLI | Mean input tokens | Mean output tokens | Wall time | Cost USD |
|---|---|---|---|---|---|---|
| haiku, uncued | 6 | `claude-haiku-5-5` | 7028 | 3687 | 98.5 s | 0.0144 |
| sonnet, uncued | 4 | `claude-sonnet-5-5` | 7007 | 1003 | 39.8 s | 0.1003 |
| opus, uncued | 4 | `claude-opus-5-5` | 7004 | 892 | 36.4 s | 0.1915 |
| haiku, cued control | 6 | `claude-haiku-5-5` | 7414 | 2432 | 67.6 s | 0.0082 |

## Results (real output of `python3 -m research.experiments.exp_0011`)

- **Gold check (uncued).** opus and sonnet answered all 40 questions as the gold does in every run:
  80 of 80 each. All 40 are confirmed, none is suspect, none was dropped. The rewrites kept every
  question answerable.
- **haiku, uncued: 1 wrong in 120 answers, an error rate of 0.0083.** The error was C02 q3 (days for
  one full regression pass, 6 evidence strings), answered `UNKNOWN` once in 3 runs. That is a
  false UNKNOWN; there were 0 fabrications.
- **Decision by the pre-registered rule: no-go.** 0.83% is below the 10% threshold. v3 is built
  with work-applying receivers.
- **Cued control (haiku, same batch): 0 wrong in 120.**
- Combine questions, uncued against cued: 1 of 72 against 0 of 72. Questions with more errors
  uncued: 1, fewer: 0. Sign test p = 1.0.
- **H-0006 is not supported.** Removing the input cue leaves haiku at the ceiling on these
  tasks.

## Exploratory (not pre-registered)

- EXP-0009's combine errors (4 of 24) were therefore not mainly a cue effect. Several things
  remain possible, and none can be tested on spent data:
  - something specific to those tasks: half-year date counting, a percentage of a count, and a
    scope list changed in three places;
  - question wording beyond the cue;
  - noise (EXP-0009 against EXP-0010 over all questions: 4 of 120 against 0 of 120, p = 0.12).
- Clarification picks (exploratory; the labels are single-author and not blind-relabelled):
  - haiku again picked none: required-ask recall 0 of 12, both uncued and cued;
  - opus uncued 6 of 8, against 2 of 8 cued in EXP-0010;
  - sonnet uncued 1 of 8;
  - there were no unneeded asks.

  The labels need a blind relabel before this means anything. If two labellers confirm them,
  haiku's 0 of 24 over 12 runs would be the first off-ceiling signal on these long threads.

## Interpretation

Across EXP-0003, EXP-0004, EXP-0008, EXP-0009, EXP-0010 and EXP-0011, quiz answers about a
handoff are at the ceiling for current receivers. This holds for short and long threads, for
traps, superseded chains, multi-hop combination, cued and uncued questions, and even haiku. A
quiz cannot show whether a packet helps or hurts.

The next benchmark must make the receiver *use* the handoff:
- a work order, such as "write the launch config" or "write the release checklist";
- an artifact that a deterministic checker scores, field by field and constraint by constraint;
- or clarification behaviour against blind-confirmed gold.

## Limitations

- 2 dev tasks, 6 haiku runs per condition. The 10% threshold is arbitrary but was fixed in
  advance.
- The rewriter kept part of the clause in 3 of 24 questions.
- The tasks were also the EXP-0010 tasks, so they are not fresh. They are spent dev data.
- Cost: 20 receiver calls, $0.31. Rewriting: 1 subagent, 72k tokens.
