# EXP-0012 (pilot): Do the long-thread clarification labels hold up under a blind relabel?

- Date: 2026-11-03, runner session 7 of Cycle 1. This is a **design pilot**: it decides which
  paired-handoff v3 to build. It tests no hypothesis and makes no new receiver calls.
- Why: EXP-0010 and EXP-0011 put quiz answers at the ceiling, but clarification picks on the
  same long threads were not. haiku selected none of the 4 "required" candidates in any of its 18
  runs (0 of 36 required asks); opus selected 2 of 8 cued and 6 of 8 uncued, sonnet 2 of 8 and
  1 of 8. Those "required" labels are each task author's single judgment. On v2, a blind relabel
  (EXP-0006) confirmed only 5 of 20 such labels, so the long-thread signal may be the same
  artifact. Each saved row stores the candidate ids it picked, so new gold can re-score them.

## Pre-registration (written 2026-11-03T11:09Z, before any materials or labels existed)

**Candidates.** The two EXP-0010 dev tasks
(`research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json`, sha256
`c6be8e2ed04b...`) each offer 4 candidate clarifying questions. Their authors marked c1 and c2
`required` (unanswered) and c3 and c4 answered, with evidence strings. The EXP-0011 cue-ablation
file has the same threads and the same candidates (checked by
`tests/test_clar_relabel.py`), so one gold scores both.

**Protocol (EXP-0006's, through `research/benchmarks/clar_relabel.py --set v3pilot`).**
- `prepare` writes, per task, the thread (`prose`) and the 4 candidate texts with their ids, and
  nothing else: no labels, evidence, quiz questions, derivations, intent or receiver output. Each
  labeller gets a private copy in `orchestrator/state/clar_label_v3_{a,b}/` with `GUIDE.md`.
- The guide has EXP-0006's three labels (`answered`, `required`, `not_needed`) with one sentence
  added to `answered`, fixed now: an answer also counts when it has to be put together from
  several messages or follows from them by simple arithmetic. On a long thread a receiver may
  assemble an answer that no single message states; such a candidate is answered.
- Two fresh general-purpose subagents label independently: A on the default model (opus), B on
  `sonnet`. Each reads only its two files, labels by judgment (no scripts), writes
  `labels.jsonl` in its own directory, and adds a one-sentence note per candidate (not used in
  scoring).
- `collect` copies both files unchanged into
  `research/benchmarks/paired_handoff_v3_clar_relabel/`. `build` derives **gold v3b**: required
  if both labellers say `required`, not required if neither does, disputed otherwise (excluded
  from scoring). The task files and the EXP-0010 and EXP-0011 records are not changed.

**Analysis (`python3 -m research.experiments.exp_0012`, written before any label existed).**
Re-scores the saved rows; no receiver calls:
- haiku, 18 runs: `EXP-0010/haiku.json` (cued), `EXP-0011/haiku_cued.json` (cued control),
  `EXP-0011/haiku.json` (uncued);
- opus, 8 runs: `EXP-0010/opus.json` (cued), `EXP-0011/opus.json` (uncued);
- sonnet, 8 runs: `EXP-0010/sonnet.json`, `EXP-0011/sonnet.json`.

For each model, file and pooled: required-ask recall, unneeded asks (picks of v3b not-required
candidates), precision, and picks of disputed candidates; under both the original and the v3b
gold. Also reported: agreement (three-way and Cohen's kappa on required), how many of the 4
original required candidates v3b confirms, and whether both labellers call the 4 originally
answered candidates `answered`.

**Decision rule.**
- **Go: build v3 around clarification on long threads** if v3b has at least **2** required
  candidates **and** haiku's pooled recall on them is at most **0.5**. v3 then uses fresh tasks
  with blind-confirmed required clarifications and a packet written by a blind sender who sees
  only the thread (as the handoff from session 6 describes).
- **No-go** otherwise. v3 then uses work-applying receivers: a free-form artifact scored by a
  deterministic checker against required and forbidden values (as EXP-0010 and EXP-0011
  prescribe).

Reported, not decisive: opus and sonnet recall on v3b; cued versus uncued picks for each model.
Power: at most 8 candidates and 18 haiku runs on 2 dev tasks. A go means "worth building", not
evidence about TBS.

**Registered code and materials** (sha256 prefixes, computed at 11:09Z before the labellers
started): `clar_relabel.py` `09f0cdc4b1fd...`, `exp_0012.py` `c25cca327490...`, materials
`8db390bea4a3...` (2 tasks: 2,200 and 2,293 words, 4 candidates each). The module change keeps
`--set v2` byte-identical to EXP-0006: `tests/test_clar_relabel.py` rebuilds the committed v2
materials and guide and compares them.

## Labelling (real)

- `clar_relabel --set v3pilot prepare` ran at 11:09Z: materials sha256 `8db390bea4a3...`,
  task file `c6be8e2ed04b...` (unchanged).
- Both labellers were launched together at about 11:10Z.
  - **Labeller B (`sonnet`):** 28 s, 3 tool uses, 31k tokens.
  - **Labeller A (default model, opus):** 386 s, 3 tool uses, 73k tokens.
- `collect` copied both files unchanged: `labels_a.jsonl` `2767abc47dcf...`, `labels_b.jsonl`
  `12e47162a420...`.
- **Self-report check.** B reported "answered 3, required 1, not_needed 4"; its file says 4, 1
  and 3, the same as A's file and A's report. The files are what count, which is why
  self-reports are checked by script.

## Results (real output)

```
python3 -m research.benchmarks.clar_relabel --set v3pilot collect
python3 -m research.benchmarks.clar_relabel --set v3pilot build
python3 -m research.experiments.exp_0012        # writes EXP-0012/analysis.json
```

**Agreement.** The two labellers give the same three-way label to all 8 candidates (Cohen's kappa
on required 1.0). Gold v3b (sha256 `26e7f17e5768...`) has **1 required** candidate, 7 not
required and 0 disputed.

| Candidate | Author label | v3b (both labellers) | Labellers' reason, in short |
|---|---|---|---|
| C01 c1 backfill of existing images before GA | required | **required** | never mentioned; would change the capacity numbers |
| C01 c2 when the old resizer is switched off | required | not_needed | outside the capacity plan; settled later |
| C02 c1 iOS App Review submission date | required | not_needed | the thread defers it on purpose until after regression |
| C02 c2 recovery plan after a halt | required | not_needed | a contingency; settled if a halt fires |
| C01 c3, C01 c4, C02 c3, C02 c4 | answered | answered | each label note quotes the answering line |

**Saved receiver picks re-scored** (no receiver calls):

| Model | Runs | Required asks on v3b (recall) | Unneeded asks on v3b | Author gold: required asked |
|---|---|---|---|---|
| haiku (cued 12, uncued 6) | 18 | 0 of 9 (0.0) | 0 | 0 of 36 |
| opus (cued 4, uncued 4) | 8 | 1 of 4 (0.25) | 7 | 8 of 16 |
| sonnet (cued 4, uncued 4) | 8 | 0 of 4 (0.0) | 3 | 3 of 16 |

- opus's unneeded asks are C02 c1 (4 times), C02 c2 (2) and C01 c2 (1). sonnet's are C02 c1 (3).
- The one opus ask of C01 c1 is from an uncued run.

**Decision by the pre-registered rule: no-go.** v3b has 1 required candidate and the rule needs
at least 2. v3 is built with work-applying receivers (EXP-0013).

## Interpretation

1. **The long-thread clarification signal was mostly an artifact of the gold.** It is the same
   result as EXP-0006.
   - The author labels said haiku missed all 36 required asks.
   - On blind gold it misses 9 asks of one item, and it is the only model with no unneeded asks.
   - Counting misses plus unneeded asks, haiku makes 9 errors in 18 runs, opus 10 in 8 and sonnet
     7 in 8.
2. **Single-author "required" labels do not survive a blind relabel.** Over v2 and this pilot,
   6 of 24 are confirmed (5 of 20 and 1 of 4). Answered labels hold: 44 of 44. A clarification
   benchmark built from authored menus needs about four authored required items per usable
   one, plus two labellers per item.
3. **The one confirmed item is genuinely hard.** It is an unstated scope question: does capacity
   include a backfill of existing images? All three models together asked it in 1 of 17 runs on
   C01. Noticing what a thread never mentions is off the ceiling. But one item on one task is an
   anecdote, not a benchmark.

## Limitations

- 8 candidates on 2 dev tasks. Both labellers are Claude models; no human labelled.
- Perfect agreement on 8 items says little about agreement on a larger set (EXP-0006: kappa 0.82
  on 60).
- The guide's added sentence allows answers assembled from several messages. Both labellers'
  notes for C02 c3 assemble one: the on-call rule plus the rota naming Kofi. The author had
  also labelled C02 c3 answered. Whether the sentence changed any label is unmeasured.
- Cost: 2 labelling subagents, 104k tokens. No receiver calls.
