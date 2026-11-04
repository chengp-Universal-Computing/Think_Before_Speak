# EXP-0007: Fresh held-out elicitation set (v3): does H-0005 replicate, and does a deterministic v2 beat det_v1?

- Date: 2026-11-03, runner session 4 of Cycle 1.
- Tests: H-0005 (replication on new texts, new authors, new labellers) and a new deterministic
  candidate, `det_v2` (`tbs/candidates/elicitation_det_v2.py`).
- Code: `research/experiments/exp_0007.py` (prepare, predict), harness
  `research/benchmarks/elicitation_v2_bench.py` (unchanged), data in `research/benchmarks/elicitation_v3/`.

## Pre-registration (written 2026-11-03T08:36Z, before this session read any v3 text and before any v3 label or prediction existed)

**Data.** Two fresh subagents wrote the texts from briefs that describe only how real requests
leave things open. They saw no guideline, no elicitor and no benchmark data, and were told not to
read any file:

- author C (default model, opus) wrote `y01`-`y30`, requests to a colleague software engineer or a
  coding assistant;
- author D (`sonnet`) wrote `y31`-`y60`, chat requests to an assistant, 15 software and 15
  general work.

Both briefs asked for 15 clear and 15 unclear requests by the author's own intent, and for 10
one-sentence, 12 two-to-three-sentence and 8 four-to-seven-sentence requests. Authors returned
only counts, so no v3 text entered this session's context before `det_v2` was frozen.

Two fresh blind labellers then label every text against the unchanged guideline
(`research/benchmarks/elicitation_v2/GUIDELINE.md`, sha256 `1af12c03e4a5...`): labeller A on the
default model (opus), labeller B on `sonnet`. Each gets a private directory holding only the
guideline and the texts, without `author_intent`. Neither sees the other's labels or any
prediction. Gold comes from the unchanged `build-gold`: agreed issues are gold, issues only one
labeller flagged are disputed and ignored, and readiness is gold only where both agree.

**Systems (all frozen before any v3 text was read):**

| System | What | Frozen as |
|---|---|---|
| `det_v1` | champion, `tbs/elicitation.py` (baseline) | sha256 `25a68ff2f327...` |
| `det_v0` | frozen control, `tbs/controls/elicitation_v0.py` | sha256 `080ea979c320...` |
| `det_v2` | new deterministic candidate | sha256 `8c542b06854cbb4e...`, frozen 2026-11-03T08:34:39Z |
| `model:haiku`, `model:opus` | `tbs/model_elicitor.py`, unchanged since EXP-0005 | prompt hash `sha256:8b800473cb7acebf`, module sha256 `f2c0966720d1...` |

`det_v2` was developed against the failure analysis of `det_v1` on v2 (EXP-0005). v2 is its
development set, so its v2 score is in-sample and is not evidence. During development it was
checked on v2 and v1 dev only, never on v1 holdout or on v3.

**Harness (unchanged):** `research/benchmarks/elicitation_v2_bench.py`, sha256 `9280aa0d928a...`.
This is the same file EXP-0005 froze. The same lenient one-to-one span matcher and gold
derivation are used, and the scoring and bootstrap are unchanged.

**Primary metric.** Issue-level F1 on agreed v3 gold, as in EXP-0005.

**Primary comparisons**, each against `det_v1`: a paired bootstrap over items of the F1
difference (2000 resamples, seed 0, 95% percentile CI), plus McNemar's exact test on readiness.

1. **H-0005 replication.** H-0005 replicates for a model if its F1 difference against `det_v1`
   is positive and the 95% CI excludes 0.
2. **det_v2 vs det_v1.** `det_v2` wins if its F1 difference against `det_v1` is positive and
   the 95% CI excludes 0. This is the rule from the session 3 handoff.

**Decision rule.** Even if `det_v2` wins, `tbs/elicitation.py` is not replaced in this
session. `det_v2` scores lower than `det_v1` on v1 dev (development check: F1 0.70 vs 0.94),
mostly on recall of bare vague words that v1 gold labels and the v2 guideline does not require.
So the v1 non-regression gate would reject it, and only the owner can change that gate. A win
makes `det_v2` the recommended replacement, pending the owner's decision on the gate.

**Secondary analyses** (reported, not used for decisions):

- `det_v2` vs `model:haiku`: paired bootstrap of the F1 difference, to see how much of the model
  gap a rule system closes;
- per-author F1;
- recall by agreed kind;
- false positives by kind;
- `det_v2` on v1 dev and holdout with the lenient matcher;
- `det_v2` on v2, labelled as in-sample;
- labeller agreement against EXP-0005.

If a frozen component has to change after scores are seen, the run is repeated as a new
experiment.

## Data collection (real)

- **Texts.** Both authors were launched at 08:25Z.
  - Author D (`sonnet`) wrote `texts_d.jsonl` by 08:26:06Z: 42 s, 1 tool use, 25.3k tokens.
  - Author C (opus) wrote `texts_c.jsonl` by 08:33:39Z: 502 s, 1 tool use, 76.6k tokens.
  - Each reported 30 lines, 15 clear and 15 unclear, and 10 one-sentence, 12
    two-to-three-sentence and 8 four-to-seven-sentence requests, as briefed. D also reported 15
    software and 15 general. These are self-reports; only the line count and intent split were
    checked by script.
  - The two raw files were on disk before `det_v2` was frozen (08:34:39Z). This session did not
    open them until `python3 -m research.experiments.exp_0007 prepare` at 08:35:42Z, which
    printed only counts and hashes.
  - `prepare` validated and merged them into `research/benchmarks/elicitation_v3/texts.jsonl`:
    60 items, 6/31/82 words (min/median/max), 30 clear and 30 unclear by author intent, sha256
    `1456a9f504e84aebdc54bd38ae69e73887e768c117abcdabb0716f3ebbcfb1cf`.
  - The v3 texts are shorter than v2's (median 31 vs 42 words).
- **Predictions.** `python3 -m research.experiments.exp_0007 predict` ran from 08:36:00Z to
  08:38:14Z.
  - `det_v1`, `det_v0` and `det_v2` are deterministic: 0 errors.
  - `model:haiku`: 60 calls, 0 errors, 0 retries, 0 non-verbatim spans; 66.9 s wall at 4 parallel
    calls, 4.41 s per call; 140,950 input and 26,799 output tokens; $0.0416. The CLI reported
    `claude-haiku-5-5`.
  - `model:opus`: 60 calls, 0 errors, 0 retries, 0 non-verbatim spans; 66.3 s wall, 4.12 s per call; 139,439
    input and 8,829 output tokens; $1.2916. The CLI reported `claude-opus-5-5`.
  - Both runs used prompt hash `sha256:8b800473cb7acebf`, as registered.
  - Labeller B's file (08:36:31Z) existed before the model runs finished. No system could read
    it: the deterministic systems are frozen code, and each model call runs with no tools in an
    empty temporary directory.
- **Blind labelling.** Both labellers were launched at 08:35:50Z, each with a private directory
  (`orchestrator/state/label_v3_a/`, `label_v3_b/`, git-ignored).
  - Labeller B (`sonnet`) took 37 s, 4 tool uses and 32.3k tokens. Its tool permission
    request to run a format check was denied, so it did not check its own file. It reported 37
    requests with no issues and 30 issues, but the file has 34 and 33: its self-tally was wrong.
    Script validation of the file (`validate_labels`: 60 lines in input order, verbatim spans,
    valid kinds) found no problems.
  - Labeller A (opus) took 841 s, 11 tool uses and 121.6k tokens. It reported 35 requests with
    no issues and 36 issues, which matches the file (written 08:49:29Z). Script validation found
    no problems.
- **Gold.** `python3 -m research.experiments.exp_0007 gold` (08:49:56Z) validated both files,
  copied them unchanged to `elicitation_v3/labels_a.jsonl` (sha256 `1bba10fda159...`) and
  `labels_b.jsonl` (sha256 `1b020efa57cb...`), and derived `gold.jsonl` (sha256 `507d36d2cf60...`)
  with the unchanged `build-gold`.

## Labeller agreement (real output of `build-gold`)

| | Labeller A (opus) | Labeller B (sonnet) | Agreed |
|---|---|---|---|
| Requests with no issues | 35 | 34 | 32 ready, 23 not ready, 5 disputed (y01, y07, y10, y16, y41) |
| Issues | 36 | 33 | 24 agreed, 21 disputed |

- Readiness: kappa 0.830 (55 of 60 requests agree). Issue F1 between the labellers: 0.696.
  Kinds agree on 21 of 24 matched issues (0.875).
- Agreement is lower than on v2 (kappa 0.900, issue F1 0.812), so the agreed gold is a smaller
  core: 24 agreed issues against 21 disputed (v2: 28 against 13).
- Unlike v2, the agreed gold has one `contradiction`: y25, "zero deprecation warnings" against
  "keep the diff as small as you can".
- Of the 21 disputed issues, 12 came from A and 9 from B:
  - 9 are unnamed referents that only one labeller flagged ("the team", "the hotel", "the
    offsite", "the Henderson contract");
  - 2 are contradictions only A flagged (y07, y16);
  - the rest are vague or missing-information calls.

## Primary results (pre-registered; real output)

```
python3 -m research.experiments.exp_0007 score   # writes EXP-0007/v3/scores.json and secondary.json
```

Gold: 60 requests, 24 agreed issues. Readiness is scored on 55 requests.

| System | Issues predicted | TP | FP | FN | Ignored (disputed) | Precision | Recall | **F1** | Readiness acc. | False ready | False not-ready | Kind acc. | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| det_v1 (champion) | 37 | 4 | 29 | 20 | 4 | 0.121 | 0.167 | **0.140** | 0.582 | 11 | 12 | 0.75 (3/4) | 0 |
| det_v0 (control) | 39 | 4 | 31 | 20 | 4 | 0.114 | 0.167 | **0.136** | 0.545 | 12 | 13 | 0.75 (3/4) | 0 |
| det_v2 (candidate) | 12 | 5 | 5 | 19 | 2 | 0.500 | 0.208 | **0.294** | 0.654 | 17 | 2 | 0.80 (4/5) | 0 |
| model:haiku | 67 | 23 | 24 | 1 | 20 | 0.489 | 0.958 | **0.648** | 0.909 | 0 | 5 | 0.80 (16/20) | $0.0416 |
| model:opus | 67 | 24 | 25 | 0 | 18 | 0.490 | 1.000 | **0.657** | 0.927 | 0 | 4 | 1.00 (21/21) | $1.2916 |

Paired against `det_v1` (2000 resamples, seed 0):

| Candidate | F1 difference | 95% bootstrap CI | Share of resamples <= 0 | Readiness: only candidate right / only det_v1 right | McNemar exact p |
|---|---|---|---|---|---|
| model:haiku | +0.507 | [+0.341, +0.650] | 0.000 | 21 / 3 | 0.0003 |
| model:opus | +0.517 | [+0.364, +0.658] | 0.000 | 22 / 3 | 0.0002 |
| det_v2 | +0.154 | [-0.075, +0.353] | 0.097 | 13 / 9 | 0.52 |
| det_v0 (control) | -0.005 | [-0.019, +0.008] | 0.850 | 0 / 2 | 0.50 |

**Decisions, by the pre-registered rules.**

1. **H-0005 replicates.** On new texts, new authors and new labellers, both model elicitors beat
   `det_v1`, and both CIs exclude 0: haiku +0.51 and opus +0.52. They also beat it on readiness
   (McNemar p = 0.0003 and 0.0002).
2. **`det_v2` does not win.** Its F1 is about double `det_v1`'s (0.294 vs 0.140) and its precision
   rose from 0.12 to 0.50, but the 95% CI of the difference includes 0 ([-0.075, +0.353]).
   `tbs/elicitation.py` stays as is, and `det_v2` stays a candidate.

## Secondary and exploratory analyses (`EXP-0007/v3/secondary.json`)

**Overfitting of hand-written rules, now seen twice.**

| System | Development data | F1 there | Fresh independent data | F1 there |
|---|---|---|---|---|
| det_v1 | v1 (its author's own labels) | 0.939 | v2 (EXP-0005) | 0.286 |
| det_v2 | v2 (in-sample) | 0.897 | v3 (this experiment) | 0.294 |

On `det_v2`'s development set, the paired difference against `det_v1` was +0.611
[+0.496, +0.731]. On fresh data it shrinks to +0.154, and the CI includes 0.

**Where `det_v2` fails on v3.** It finds 5 of 24 agreed issues:

- "the usual restrictions";
- "the retention window", twice;
- "the new index we talked about";
- "faster".

It misses 19:

- unnamed things the receiver cannot look up: "the schedule change", "the party",
  "the Q3 numbers", "the standard vendor review", "last week's ablation";
- a reference whose verb is not on its list: "the palette Dana showed" (the list has
  "suggested" and "gave us", not "showed");
- vague criteria written as ordinary noun phrases: "engaged users", "the important columns",
  "good venues", "not crazy expensive", "enough detail", "short";
- missing information: "deploy", "archive", "test accounts";
- the contradiction.

Its 5 false positives:

- three abbreviations not on its list: DDL, EXIF, OSS;
- "and so on" after an explicit pattern ("`_1`, `_2` and so on");
- "optimize".

It also splits "noticeably better" into two spans, a defect visible only after freezing.
Its 17 false-ready verdicts are the cost of its precision.

**Recall by agreed gold kind** (kind-agnostic match):

| Kind | Agreed | det_v1 | det_v2 | haiku | opus |
|---|---|---|---|---|---|
| vague | 9 | 3 | 1 | 8 | 9 |
| dangling_reference | 7 | 1 | 2 | 7 | 7 |
| unquantified | 2 | 0 | 2 | 2 | 2 |
| missing_information | 2 | 0 | 0 | 2 | 2 |
| contradiction | 1 | 0 | 0 | 1 | 1 |
| kind disputed | 3 | 0 | 0 | 3 | 3 |

**False positives by predicted kind.**

- det_v1: undefined_acronym 13, vague 12, dangling_reference 2, placeholder 1, unquantified 1.
- det_v2: undefined_acronym 3, vague 2.
- haiku: missing_information 10, vague 8, dangling_reference 5, unquantified 1.
- opus: vague 12, missing_information 8, dangling_reference 4, contradiction 1.

Several of the models' false positives look like defensible asks that neither labeller made,
for example "the server", "my proposal", "venues" and "throws an error". That is this
session's reading, not a label.

**Second comparison against the models** (paired bootstrap, model as base):

- `det_v2` vs haiku: -0.354 [-0.556, -0.167];
- `det_v2` vs opus: -0.363 [-0.558, -0.182].

`det_v2` closes about 30% of the F1 gap between `det_v1` and either model.

**Same-model check.** Each system scored against one labeller alone, as in EXP-0005:

| System | F1 vs labeller A (opus) | F1 vs labeller B (sonnet) |
|---|---|---|
| det_v1 | 0.137 | 0.171 |
| det_v2 | 0.208 | 0.267 |
| model:haiku | 0.680 | 0.620 |
| model:opus | 0.699 | 0.600 |
| the other labeller (reference) | 0.696 | 0.696 |

The opus elicitor again agrees more with the opus labeller (+0.10; on v2 it was +0.12). Both
model elicitors are about as close to each labeller (0.60-0.70) as the labellers are to each
other (0.70).

**By author:**

| System | Author C (opus), software | Author D (sonnet), chat |
|---|---|---|
| det_v1 | 0.118 | 0.174 |
| det_v2 | 0.235 | 0.353 |
| model:haiku | 0.667 | 0.632 |
| model:opus | 0.786 | 0.578 |

**`det_v2` on v1** (lenient matcher, gold by `det_v1`'s author):

- dev: F1 0.700 vs 0.939, difference -0.239 [-0.434, -0.080];
- holdout: F1 0.526 vs 0.963, difference -0.437 [-0.792, -0.197].

Precision stays at 0.93 and 1.00; recall drops to 0.56 and 0.36. On v1 dev the misses are
mostly bare vague words ("fast", "simple", "clean", "a few", "soon", "large") that v1 gold
labels and the v2 guideline does not require. The holdout misses were not inspected. So the v1 non-regression gate would have rejected `det_v2` even if it had won on v3.
This run is the first time `det_v2` was scored on the v1 holdout.

## Interpretation

1. **H-0005 holds on a second independent set.** Model-backed elicitation beats the
   deterministic baseline by about +0.5 F1 on two sets that share no texts, authors or
   labellers. The models' remaining errors are mostly asks the labellers did not make, not
   misses: recall is 0.96 and 1.00.
2. **Hand-written rules did not generalise.** Each rule set looked strong on the data it was
   written against (0.94 and 0.90) and scored about 0.29 on the next independent set. Fixing
   the observed failure modes raised precision. But most of v3's open meaning is semantic:
   - which "schedule change" or which "party" is meant;
   - when "good" or "short" is a criterion and when it is decoration;
   - a deliverable with no destination ("deploy", "archive").

   Word lists and regular expressions do not capture these, and each new author brings new
   surface forms ("showed" instead of "suggested").
3. **What a deterministic elicitor is still good for:** high-precision checks that need no
   judgment, such as unfilled template slots, references to past decisions and unquantified
   limits. On v3, 5 of the 10 non-disputed issues `det_v2` raised were right, against 4 of 33 for
   `det_v1`. That makes it usable as a cheap pre-filter. It cannot say whether a request is
   ready: it called 17 of the 23 not-ready requests ready.
4. **Recommendation (for the owner; not adopted in this session):**
   - stop investing in deterministic recall;
   - make the model elicitor the recommended interactive check, with haiku as the cheap
     default (about $0.0007 per request);
   - keep a deterministic elicitor as the offline gate baseline;
   - decide whether the gate should track model-elicitor quality on pinned v2/v3 data
     instead of `det_v1` F1 on v1.

## Dogfooding observation (anecdote, not evidence)

Before sending, the prose handoff went through `model:haiku` twice:

```
python3 -m tbs --ws orchestrator/state/elic_v3_work/dogfood_ws.json elicit --model haiku --json \
    < orchestrator/state/handoff.md
```

Outputs are in `EXP-0007/dogfood/`.

- **Pass 1** found 2 issues, both real and both fixed:
  - "tidy prose summary" had no criterion;
  - "a new file" had no path.
- **Pass 2** found 3 issues:
  - "TBS packet": judged a false positive, because CLAUDE.md defines it;
  - "optional": no condition was given; fixed;
  - "revised once after": the H-0004 design did not say who answers the elicitor's questions,
    or from what. This was real and fixed.

As in session 3, each pass found something a receiver would have had to guess. This is n=1 and
was not compared against anything.

## Limitations

- No human labels. Authors, labellers and elicitors are all Claude models, and the model
  elicitors read the labellers' guideline.
- Labeller agreement on v3 is lower than on v2 (issue F1 0.70). The agreed gold is a 24-issue
  core, and 21 disputed issues are ignored in scoring. That favours systems that flag a lot,
  because extra flags on disputed spans cost nothing.
- One run per model, no repeats. Model outputs are not deterministic.
- The `det_v2` comparison has little power: 24 agreed issues and 13 vs 9 discordant readiness
  pairs. A larger fresh set could move the CI either way.
- Labeller B's tool permission request to run a format check was denied, so a script validated
  its file instead.
- v3 is unpinned and needs a person's review before it can back a gate.
