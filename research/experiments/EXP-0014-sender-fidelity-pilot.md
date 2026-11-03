# EXP-0014 (pilot): Do the needed facts survive when a blind sender condenses the thread?

- Date: 2026-11-03, runner session 7 of Cycle 1. This is a **pilot** on the two EXP-0013 dev tasks.
  It decides whether a sender-side benchmark is worth building. It tests no hypothesis.
- Why: receivers that get the whole thread are at the ceiling in every design tried (ADR-0002;
  EXP-0013: haiku had 0 real failures in 138). A real handoff is condensed, and the facts the
  work needs can be lost before any receiver reads them. TBS claims an advantage exactly there:
  the sender pins each piece of meaning down as an explicit concept.
- Code: `research/benchmarks/blind_sender.py` (briefs, budget, merge, fidelity; 7 tests).

## Pre-registration (written 2026-11-03T11:59Z, before any sender output existed)

**Tasks.** The frozen EXP-0013 file (`research/benchmarks/work_order_pilot/tasks.json`, sha256
`77d5c430944362b6...`): W01 has 13 required checks, W02 has 14.

**Senders.**
- Fresh general-purpose subagents, one per task, form and sender model: 2 tasks x 2 forms x 2
  models = 8 senders.
- Sender models: the default (opus) and `haiku`.
- Forms:
  - `nl`, a plain-prose note (`BRIEF_NL`);
  - `tbs`, a Concept Packet as `{intent, concepts}` (`BRIEF_TBS`).
- Both briefs carry the same budget: at most **300 words** (`BUDGET_WORDS`). A packet counts its
  content words: intent, names, text fields and attribute values.
- Each sender reads only its brief and its task's materials (the thread and the work order).
  It never sees checks, reference artifacts or any receiver output. It runs no command, and
  writes exactly one file, `orchestrator/state/sender_pilot/<model>/<task id>.<form>`.
- No repair round: what a sender writes is the measurement.

**Scoring** (`python3 -m research.experiments.exp_0014`, written before any sender output was
read).
- `blind_sender merge`, then `check`, per sender model.
- Fidelity is the number of required values a handoff states, by the work-order checks' own
  patterns. For `tbs` it is measured on the Composer's `tbs_md` rendering.
- A packet that fails validation (it cannot be rendered) scores 0 and is reported.

**Decision rule.**
- **Go: build a sender-side benchmark** (condensed handoffs, then receivers on them) if either:
  - either form states fewer than **90%** of required values on average over the 4 task-sender
    pairs; or
  - on at least one task-sender pair the two forms differ by **2 or more** required values.
- **No-go** otherwise. Then the sender side is also at the ceiling for these tasks under a
  300-word budget.

Reported, not decisive: forbidden values mentioned, words and content words, budget overruns,
validation failures, and which values each form misses.

Power: 8 handoffs on 2 dev tasks whose last message lists the artifact's contents. That list
helps a sender too. A go means "worth building", nothing more.

**Registered code.** `blind_sender prepare` wrote the materials at 11:58Z with `blind_sender.py`
`04c4b2c5982a...`:
- `BRIEF_NL.md` `485547c45840...`;
- `BRIEF_TBS.md` `6a63710e0478...`;
- the 2 task materials `ef5122fb005d...` and `878b8c56dd25...`.

**Amendment (12:00Z, before any sender output was read or scored).** A unit test written for
`exp_0014` failed, and showed that the packet's content hash in the rendering (`sha256:<hex>`)
can match bare-number patterns by coincidence: `...a6b...` holds a standalone 6, and `sha256`
holds 256. That would credit the TBS form with values it never stated. Fidelity for `tbs` is
therefore measured on the rendering with the hash token replaced by `[hash]` (`scrub_hashes`).
The briefs and materials are unchanged. Scoring code: `blind_sender.py` `5902f7a6e3ab...`,
`exp_0014.py` `6a7e16bc83bd...`.

## Senders (real)

- All 8 senders were launched together at about 11:59Z. Each wrote its file with no repair round.
  - haiku senders took 20 to 91 s (29k to 49k tokens).
  - opus senders took 175 to 897 s (44k to 138k tokens). The last file was written at 12:13:40Z.
- `exp_0014` merged and checked the files: 0 merge problems, 0 validation issues, 0 budget
  overruns.

## Results (real output of `python3 -m research.experiments.exp_0014`)

| Sender | Task | Note: words, required stated | Packet: concepts, content words (rendered words), required stated | Forbidden values mentioned: note / packet |
|---|---|---|---|---|
| opus | W01 (13 required) | 247, **12** (lost k13) | 9, 240 (376), **12** (lost k13) | 0 / 8 |
| opus | W02 (14 required) | 295, **14** | 11, 293 (415), **14** | 0 / 0 |
| haiku | W01 | 240, **12** (lost k11) | 10, 244 (346), **13** | 3 / 7 |
| haiku | W02 | 299, **14** | 13, 278 (400), **14** | 0 / 5 |

- Mean share of required values stated: note **0.962**, packet **0.981**. The largest
  difference on any task-sender pair is 1 value.
- **Decision by the pre-registered rule: no-go.** Both forms are at or above 90%, and no pair
  differs by 2 or more. Under a 300-word budget, the sender side is at the ceiling on these
  tasks too.

## Exploratory (not pre-registered)

- **What was lost.** W01 k13 is a derived value: us-east-1 max replicas, 8,400 sends/s ÷ 350
  per pod = 24. W01 k11 is the us-east-1 minimum, 13, after a typo correction from 18. A
  literal check made after the results:
  - opus's note has neither 24 nor its inputs, so the fact is lost.
  - opus's packet has both inputs (8,400 and 350) but not 24, so the value can be derived.
  - haiku's note has no 13, so the minimum is lost.
  - haiku's packet has every value.
  
  Counting derivable values, both W01 notes lose one value and neither W01 packet loses any.
  That is 2 of 2 pairs in the same direction, on one task. It is far too little to mean
  anything, but it is the first non-ceiling handoff difference in this programme. It points
  where to look: corrections and derived values.
- **Packets carry traps as counterexamples.** BRIEF_TBS invites `counterexamples` ("what it is
  NOT, e.g. a superseded or look-alike value"). Packets mention forbidden values 20 times over
  the 4 pairs; notes mention them 3 times. For example, opus W01: "4.12.1: superseded, APNs
  double-send bug", "c7g.xlarge: postponed, SMS library lacks arm64", "p99 500 ms:
  superseded". Whether naming a trap protects a receiver or plants it is a receiver question,
  and only a condensed handoff can test it. With the whole thread, receivers already avoid the
  traps (EXP-0013).
- Packets render to 1.42x to 1.57x their content words (346 to 415 rendered words): headings,
  ids, kinds and relation lines. That is consistent with EXP-0008's structure cost.

## Interpretation

On these two dev tasks, condensing a 2,100-word thread into 300 words keeps 96% to 98% of the
required values in both forms. Sender fidelity is not the bottleneck at this budget, or the
thread's final checklist made it easy. Two levers remain untested and are cheap:
- a **tighter budget**, for example 150 words, where loss must occur;
- **threads without a final content list**.

The trap-as-counterexample difference is the most distinctive behaviour of the TBS form seen
so far. It deserves a receiver test on condensed handoffs.

## Limitations

- 1 sender per task, form and model, on 2 dev tasks whose last message lists the artifact's
  contents. No repeats.
- Fidelity counts literal values. A handoff that passes on a rule's inputs instead of its result
  is undercounted (see Exploratory).
- Cost: 8 sender subagents, about 480k tokens. No receiver calls.
