# EXP-0005: Model-backed elicitor vs deterministic baseline on independently labelled data

- Date: 2026-11-03, runner session 3 of Cycle 1.
- Tests: H-0005 (a model-backed elicitor beats the deterministic baseline on independently
  labelled data).
- Code: `tbs/model_elicitor.py` (candidate), `research/benchmarks/elicitation_v2_bench.py`
  (harness), `research/benchmarks/elicitation_v2/` (guideline, texts, labels, derived gold).

## Pre-registration (written 2026-11-03T07:45Z, before any v2 label or v2 prediction existed)

**Data.** Two fresh subagents write the texts (x01-x30 software requests, x31-x60 chat
requests to an assistant). They do not see the guideline, the elicitor or its data. Two other
fresh subagents label every text independently against `GUIDELINE.md`: labeller A on the
default model (opus), labeller B on `sonnet`. Neither sees the other's labels, the authors'
intent field or any elicitor output. Gold is derived by `build-gold`: issues both labellers
flagged (spans match) are gold, issues one labeller flagged are *disputed* (ignored in
scoring), and readiness is gold only where both labellers agree.

**Systems.** `det_v1` (champion deterministic elicitor, the baseline), `det_v0` (frozen
control), `model:haiku` and `model:opus` (`tbs/model_elicitor.py`, prompt hash
`sha256:8b800473cb7acebf`, one call per text, at most 2 attempts).

**Frozen before predictions:** the guideline (sha256 `1af12c03e4a5...`), the prompt template
and system prompt, the span matcher and the gold derivation (harness sha256 `5df2e2ad0811...`).
None of these change after scores are seen. If one has to change, the run is repeated as a new
experiment.

**Primary metric.** Issue-level F1 on agreed gold: kinds not required to match, lenient
one-to-one span matching, disputed issues ignored.
**Secondary metrics.** Readiness accuracy on items with agreed readiness, precision, recall,
kind accuracy on matched issues with an agreed kind, cost and latency per item.

**Primary comparisons.** `model:haiku` vs `det_v1` and `model:opus` vs `det_v1`: a paired
bootstrap over items of the F1 difference (2000 resamples, seed 0, 95% percentile CI), and
McNemar's exact test on readiness correctness.

**Decision rule.** A model elicitor counts as better than the baseline on these labels only if
the 95% CI of its F1 difference excludes 0. Even then it is **not** adopted as the default
elicitor in this session, because the labels are unpinned and every author, labeller and
elicitor is from the same model family. At most it becomes an opt-in candidate. The
deterministic elicitor remains the gate baseline.

**Secondary analysis.** All four systems re-scored on v1 dev and holdout
(`research/benchmarks/data/`, read only) with the same lenient matcher.

**Change after pre-registration (07:50Z, before any v2 text existed).** In
`elicitation_v2_bench.predict`, the run metadata now records the effective number of parallel
calls and the mean seconds per call. Nothing else in the file changed: span matching, gold
derivation, scoring and comparisons are as registered. The new harness sha256 is
`9280aa0d928a...`.

**Smoke test (before pre-registration, pipeline check only).** Three v1 holdout items through
`model:haiku`: 3 calls, 0 errors, about 2.3k input tokens per call
(`EXP-0005/smoke_haiku.json`). Not used in any result.

## Data collection (real)

- **Texts.** Author A (fresh general-purpose subagent, default model) wrote `x01`-`x30`, software
  requests to a colleague or coding assistant. It took 638 s, 2 tool uses and 91.9k tokens.
  Author B wrote `x31`-`x60`, chat requests to an assistant: half software, half general work
  (627 s, 2 tool uses, 93.3k tokens). Each author reported 15 clear and 15 unclear by its
  own intent, and 10 single-sentence, 12 two-to-three-sentence and 8 four-to-seven-sentence
  requests. Neither author could run shell commands. The briefs told them not to read any
  repository file, and their 2 tool uses each are consistent with that.
  `python3 -m research.experiments.exp_0005_prepare` validated and merged them into
  `elicitation_v2/texts.jsonl`: 60 items, 17/42/128 words (min/median/max), sha256
  `0e801a04270ce6daaf084fd516e0a7084b97f6003805c52385bda8b25bf11fdf`. The texts were frozen at
  07:50:30Z, before any v2 prediction or label existed.
- **Blind labelling.** Each labeller got a private directory (`orchestrator/state/label_a/`
  or `label_b/`, git-ignored) holding only `GUIDELINE.md` and the texts, with `author_intent`
  removed. Labeller B (`sonnet`) took 39 s, 4 tool uses and 35.1k tokens. By its own tally it
  left 32 requests with no issues and flagged 31 issues. Its file was validated by script:
  60 lines in input order, all spans verbatim, all kinds valid.
- Labeller A (default model, `opus`) took 486 s, 5 tool uses and 85.9k tokens. It reports
  labelling by hand and running scripts only to check the file's format. Both label files
  were validated by script: 60 lines in input order, every span verbatim, every kind one of
  the seven. They were copied unchanged to `elicitation_v2/labels_a.jsonl` (sha256
  `798cc993cce9...`) and `labels_b.jsonl` (sha256 `bd82d6e84353...`).
  `python3 -m research.benchmarks.elicitation_v2_bench build-gold` derived `gold.jsonl`
  (sha256 `170cf1e44267...`).
- **Predictions.** `python3 -m research.experiments.exp_0005_v2predict` ran all four systems
  over the frozen texts between 07:50:30Z and 07:52:53Z. Labeller A's file appeared at
  07:58Z, so no prediction could have been influenced by a label. Both model runs: 60 calls,
  0 errors, 0 retries, 0 non-verbatim spans, prompt hash `sha256:8b800473cb7acebf` as
  registered.

## Labeller agreement (real output of `build-gold`)

| | Labeller A (opus) | Labeller B (sonnet) | Agreed |
|---|---|---|---|
| Requests with no issues | 29 | 32 | 29 ready, 28 not ready, 3 disputed (x07, x09, x34) |
| Issues | 38 | 31 | 28 agreed, 13 disputed |

Readiness: the labellers agree on 57 of 60 requests, Cohen's kappa 0.900. Issue-level F1
between the two labellers is 0.812. Kinds agree on 26 of 28 matched issues (0.929).

Of the 13 disputed issues, 10 came from A and 3 from B. **All 5 `contradiction` issues are
disputed**: A flagged them (x05, x07, x09, x34, x42) and B flagged none. The agreed gold
therefore contains no contradiction, and this experiment cannot say anything about
contradiction detection.

## Primary results (pre-registered; real output)

```
python3 -m research.benchmarks.elicitation_v2_bench score research/experiments/EXP-0005/v2/det_v1.json \
    research/experiments/EXP-0005/v2/det_v0.json research/experiments/EXP-0005/v2/model_haiku.json \
    research/experiments/EXP-0005/v2/model_opus.json --out research/experiments/EXP-0005/v2/scores.json
```

Gold: 60 requests, 28 agreed issues. Readiness is scored on 57 requests.

| System | Issues predicted | TP | FP | FN | Ignored (disputed) | Precision | Recall | **F1** | Readiness acc. | False ready | False not-ready | Kind acc. | Cost (CLI) | s/call |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| det_v1 (champion) | 71 | 14 | 56 | 14 | 1 | 0.200 | 0.500 | **0.286** | 0.544 | 9 | 17 | 0.69 (9/13) | 0 | 0 |
| det_v0 (control) | 66 | 13 | 52 | 15 | 1 | 0.200 | 0.464 | **0.280** | 0.456 | 12 | 19 | 0.67 (8/12) | 0 | 0 |
| model:haiku | 60 | 28 | 23 | 0 | 9 | 0.549 | 1.000 | **0.709** | 0.930 | 0 | 4 | 0.96 (25/26) | $0.044 | 4.69 |
| model:opus | 55 | 28 | 15 | 0 | 12 | 0.651 | 1.000 | **0.789** | 1.000 | 0 | 0 | 0.96 (25/26) | $1.284 | 3.68 |

Paired against `det_v1`:

| Candidate | F1 difference | 95% bootstrap CI | Readiness: only candidate right / only det_v1 right | McNemar exact p |
|---|---|---|---|---|
| model:haiku | +0.423 | [+0.284, +0.563] | 23 / 1 | 3.0e-6 |
| model:opus | +0.503 | [+0.352, +0.652] | 26 / 0 | 3.0e-8 |
| det_v0 (control) | -0.006 | [-0.052, +0.025] | 0 / 5 | 0.0625 |

**Decision, by the pre-registered rule.** Both model elicitors beat the deterministic baseline
on these labels: the CI of the F1 difference excludes 0 for each. As registered, neither is
adopted as the default elicitor. The model elicitor becomes an opt-in candidate
(`python -m tbs elicit --model haiku ...`), and the deterministic elicitor remains the gate
baseline.

## Exploratory analyses (not pre-registered; `python3 -m research.experiments.exp_0005_analyze`, output in `EXP-0005/v2_analysis.json`)

**Same-model bias check.** Each system was scored against each labeller alone (all of that
labeller's issues as gold):

| System | F1 vs labeller A (opus) | F1 vs labeller B (sonnet) |
|---|---|---|
| det_v1 | 0.275 | 0.275 |
| model:haiku | 0.694 | 0.659 |
| model:opus | 0.817 | 0.698 |
| the other labeller (reference) | 0.812 (B scored against A) | 0.812 (A scored against B) |

The opus elicitor agrees more with the opus labeller than with the sonnet labeller (0.82 vs
0.70), which is consistent with a same-model effect. But both model elicitors stay far ahead
of `det_v1` against the sonnet labeller alone (0.66 and 0.70 vs 0.27). For opus the effect
(0.12) is about a quarter of its gap to `det_v1` against labeller B (0.42). For haiku it is
0.03 against a gap of 0.38.

**Recall by agreed gold kind** (kind-agnostic match):

| Kind | Agreed issues | det_v1 | haiku | opus |
|---|---|---|---|---|
| unquantified | 6 | 2 | 6 | 6 |
| vague | 6 | 1 | 6 | 6 |
| placeholder | 5 | 4 | 5 | 5 |
| dangling_reference | 4 | 2 | 4 | 4 |
| undefined_acronym | 4 | 4 | 4 | 4 |
| missing_information | 1 | 0 | 1 | 1 |
| kind disputed | 2 | 1 | 2 | 2 |

`det_v1` misses are references to other people's decisions ("the doc Marta wrote", "the cap
Denise gave us", "whatever we agreed", "the pool size we landed on", "the way Marco
suggested", "the window change management approved"). It also misses vague phrases outside
its word lists ("dropped significantly", "somewhere people will actually see them", "backing
up"), vague words that it skips because the sentence contains some unrelated number ("fast
enough", "making it faster"), and a `{{start_date}}` template placeholder.

**False positives by predicted kind.** `det_v1` has 33 `undefined_acronym`, 10 `vague`,
9 `dangling_reference`, 2 `unquantified` and 2 `placeholder`. Its acronym rule fires on SQL
keywords (WHERE, CREATE, INDEX, NULL, NOT, IS, ALTER, SET, DESC), HTTP methods (GET, POST) and
widely known abbreviations (SHA, TTL, HMAC, RSA, CVE, UK), which realistic technical requests
are full of. The model elicitors' false positives are mostly `missing_information` (haiku 9,
opus 8) and `dangling_reference` (haiku 7, opus 2). In this session's reading (not a label),
several are defensible asks that the labellers did not make, such as "roll it out", "bump
the version", "ship it" and "Q1 2027". The 4 agreed acronym issues are all internal
abbreviations: DCL, CRP, RTS and CRT.

**By author:**

| System | Author A software F1 | Author B chat F1 |
|---|---|---|
| det_v1 | 0.264 | 0.311 |
| model:haiku | 0.619 | 0.811 |
| model:opus | 0.743 | 0.833 |

Models produce more false positives on software requests (haiku 16, opus 9) than on chat
requests (7 and 6).

## Interpretation

1. **The v1 benchmark badly overstates the deterministic elicitor.** The champion scores F1
   0.939 on v1 dev and 0.963 on holdout, but 0.286 on independently written, realistic
   requests: precision 0.20, recall 0.50, readiness 0.54, barely better than chance on a
   roughly balanced set. Its rules were written alongside its own test data; they do not
   transfer. The champion's gate (non-regression on v1) protects a number that does not
   reflect real performance.
2. **A model-backed elicitor that follows the written guideline matches two independent
   labellers far better.** Haiku and opus both find all 28 agreed issues. Opus also gets
   every agreed ready/not-ready verdict right (57/57). This supports H-0005 on these labels.
3. **The support is weaker than the numbers look.** The labellers and the model elicitor
   read the same guideline, and all of them are Claude models. The candidate is in effect a
   third labeller of the same kind, so high agreement is partly expected. The same-model
   check shows a real but smaller-than-gap effect. Without human labels this cannot tell
   apart "better elicitor" from "elicitor that shares the labellers' judgments".
4. **Cost and latency.** Haiku: about $0.0007 and 4.7 s per request. Opus: about $0.021 and
   3.7 s per request. Haiku writes about 4x more output tokens. Either is affordable for an
   opt-in "check before sending" step, and neither is free enough to run on every keystroke.

## Dogfooding observation (one anecdote, not evidence)

Before sending this session's prose handoff, session 3 ran it through the candidate:

```
python3 -m tbs --ws orchestrator/state/elic_v2_work/dogfood_ws.json elicit --model haiku --json \
    < orchestrator/state/handoff.md
```

Outputs are in `EXP-0005/dogfood/`. The first draft got 3 issues:

- "the last handoff" did not say what it referred to;
- "the owner" was not identified;
- a **contradiction**: the draft said "never change v2 gold" and also asked for the "v2
  clarification gold" to be relabelled.

The third issue was real. "v2" meant two different benchmarks, and the relabel has to produce a
new gold version rather than edit the old one. The next session could have acted wrongly on it.
After revision, a second pass found 2 new issues: the `prose_digest` arm was undefined, and a
"designed comparison" was vague. Both were fixed.

The EXP-0006 text was added later, and a third pass on the final version found 4 issues:

- "wins" had no criterion. This was real; it was fixed by stating the EXP-0005 decision rule.
- "trap facts" did not say where the facts are listed. This was real and fixed.
- "session 2's handoff" was reworded.
- "TBS packet" is a project term defined in CLAUDE.md, which the next session reads. Judged a
  false positive.

This is n=1 and was not compared against anything. It motivates the H-0004 test proposed in
the handoff, but it is not a result.

## Limitations

- No human labels. Authors, labellers and model elicitors are all Claude models; agreement
  between models is not correctness.
- The model elicitor was given the labellers' guideline; the deterministic elicitor predates
  it and supports only 5 of its 7 kinds. Those two kinds (contradiction, missing_information)
  contribute only 1 of the 28 agreed issues, so this does not explain the gap.
- Agreed gold drops what only one labeller saw (13 issues), including every contradiction.
  It is the "easy core" of the issues.
- The matcher counts partial overlaps as misses. For example, haiku's "get all their
  invoices" against A's "all their invoices back in one response" is a false positive. This
  is conservative for the model elicitors, which produce longer spans.
- 60 requests, one run per model, no repeats. Model runs are not deterministic.
- The data is not pinned. It must be reviewed and pinned by a person before it can be a gate.
- `det_v1`'s failures (acronym rule, vague-word coverage, references to people's decisions)
  are now known from this set. A rule fix tuned on it would be overfitted: any deterministic
  v2 must be scored on a fresh set.

## Secondary analysis: v1 data re-scored with the lenient matcher (real output)

```
python3 -m research.experiments.exp_0005_v1rescore          # 96 model calls, all exit 0
python3 -m research.experiments.exp_0005_v1rescore --score  # re-score from saved predictions
```

Raw predictions and scores are in `EXP-0005/v1rescore/<dataset>/`. Model runs made 96 calls
with 0 errors, 0 retries and 0 non-verbatim spans. The CLI reported `claude-haiku-5-5` and
`claude-opus-5-5`.

As a matcher check, the deterministic systems reproduce their exact-match v1 numbers under
lenient matching: `det_v1` scores dev F1 0.9388 and holdout 0.963, `det_v0` scores 0.8235 and
0.8148 (EXP-0001).

| Data (gold by the elicitor's author) | System | TP | FP | FN | Precision | Recall | F1 | Readiness acc. |
|---|---|---|---|---|---|---|---|---|
| v1 dev (32) | det_v1 | 23 | 1 | 2 | 0.958 | 0.920 | **0.939** | 0.938 |
| v1 dev | det_v0 | 21 | 5 | 4 | 0.808 | 0.840 | 0.824 | 0.750 |
| v1 dev | model:haiku | 24 | 21 | 1 | 0.533 | 0.960 | 0.686 | 0.719 |
| v1 dev | model:opus | 23 | 32 | 2 | 0.418 | 0.920 | 0.575 | 0.750 |
| v1 holdout (16) | det_v1 | 13 | 0 | 1 | 1.000 | 0.929 | **0.963** | 0.938 |
| v1 holdout | det_v0 | 11 | 2 | 3 | 0.846 | 0.786 | 0.815 | 0.750 |
| v1 holdout | model:haiku | 11 | 9 | 3 | 0.550 | 0.786 | 0.647 | 0.750 |
| v1 holdout | model:opus | 11 | 13 | 3 | 0.458 | 0.786 | 0.579 | 0.750 |

Paired against `det_v1` (bootstrap 95% CI of the F1 difference):

- dev: haiku -0.253 [-0.387, -0.129], opus -0.364 [-0.493, -0.256];
- holdout: haiku -0.316 [-0.478, -0.154], opus -0.384 [-0.589, -0.170].

Readiness, McNemar: dev haiku 2 vs 9 (p=0.065), opus 2 vs 8 (p=0.109); holdout 1 vs 4 for
both (p=0.375).

Cost per item: haiku about $0.0006 and 1.0 s per item at 4 parallel calls; opus about $0.0215
and 1.0 s per item at 4 parallel calls. Each call sent about 2.3k input tokens.

Reading: on labels written by the deterministic elicitor's own author, both model elicitors
lose clearly, and all of the loss is in precision. The "false positives" are mostly definite
references and verbs in one-line requests that v1 treats as clear. Examples: "the release" in
"Ship the release by Friday 17:00 UTC", "a client", "the reports table", "the summary",
"Support". Whether a careful receiver would ask about these is exactly the question v1 cannot
settle, because its labels share the elicitor's conventions. The models' misses are "secure"
(h14), "for now" (h08), and "CDN" (opus) or "RC" (haiku). The guideline treats widely used
abbreviations as known.
