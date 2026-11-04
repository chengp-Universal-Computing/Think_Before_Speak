# EXP-0008: Prose-digest control arm. Is the packet's effect structure or distillation?

- Date: 2026-11-03, runner session 5 of Cycle 1.
- Tests: H-0003 (tokens, first half), H-0002 (clarification overhead, on the v2b gold),
  H-0001 (accuracy, expected at a ceiling).
- Code: `research/benchmarks/paired_handoff.py` (new optional arm `prose_digest`; the other
  arms render byte-identically, which `tests/test_prose_digest.py` checks by hash),
  `research/benchmarks/prose_digest.py` (writer materials and the deterministic digest
  validator), and `research/experiments/exp_0008.py` (analysis).
- Data: `research/benchmarks/paired_handoff_prose_digest_v2.json` (digests),
  `research/experiments/EXP-0008/` (rows, logs, analysis).

## Pre-registration (written 2026-11-03T09:05Z, before any digest or receiver output existed)

**Why.** In EXP-0004 the `tbs_md` packet cost 2.5% fewer input tokens than the chat-thread
prose. But the packet is also a distillation of the thread: it drops chit-chat and marks
superseded decisions. A `prose_digest` arm carries the packet's facts as plain paragraphs. It
separates *structure* (tbs_md vs prose_digest) from *distillation* (prose_digest vs prose).

**Digests.**
- `python -m research.benchmarks.prose_digest prepare` writes the writer's materials to
  `orchestrator/state/digest_work/`: the 10 tbs_md renderings, each task's length bounds, and
  `BRIEF.md`. The materials contain no thread, questions, gold, evidence strings or receiver
  output.
- One fresh general-purpose subagent (default model) writes all 10 digests from those
  materials.
- The digests must pass `python -m research.benchmarks.prose_digest check`:
  - format: no headings, bullets, numbered lines, `key: value` lines, concept ids or hash;
  - parity: every evidence and trap-evidence string appears;
  - facts: the fact tokens (numbers and identifiers) equal the packet's;
  - length: within the length bounds below.
- If a check fails, the writer may get a repair round. The repair round names only the failing
  rule or the packet phrase to restore, and the experiment record lists every repair.
- The digest file's sha256 is recorded here before any receiver call. After that the digests
  are frozen.

**Deviation from the session-4 plan (length bounds).** The plan said "within 20% of the tbs_md
word count". Measured before writing: the packet's fact content (intent, definitions,
attributes, constraints, counterexamples) is only 0.60 to 0.67 of the tbs_md word count. The
rest is headings, concept ids, kinds, relation lines and metadata. A plain concatenation of
the content passes every other check at 0.646 of the tbs_md words. The band's lower bound
(0.8) would therefore force padding on every task and bias the token comparison toward TBS.
The bounds used instead:
- at most 1.2x tbs_md words, as planned, so the digest cannot win by being more explicit;
- at least 0.8x the packet's content words, so it cannot save tokens by dropping facts.

The parity and fact-token checks enforce completeness.

**Runs.** Arms prose, tbs_md and prose_digest; 10 tasks; 3 repeats; two receivers. That is
90 calls per model.

```
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \
    --receiver claude --arms prose,tbs_md,prose_digest --repeats 3 --out research/experiments/EXP-0008/opus.json
python3 -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \
    --receiver claude --model haiku --arms prose,tbs_md,prose_digest --repeats 3 --out research/experiments/EXP-0008/haiku.json
```

tbs_json is left out: EXP-0004 measured it at +71% tokens with no accuracy or clarification
benefit. Expected cost from EXP-0004 per-call costs is about $1.3 (opus) and $0.07 (haiku).

**Outcomes and reading rules.** Each rule applies per model.

1. *Structure cost (H-0003).* For each task, take the mean receiver input tokens over its
   repeats. "Structure costs tokens" holds if tbs_md > prose_digest on at least 9 of 10 tasks
   (two-sided sign test p < 0.05) for both models. Also reported: mean absolute and relative
   differences.
2. *Distillation (H-0003).* "Distillation explains the EXP-0004 saving" holds if prose_digest
   < prose on at least 9 of 10 tasks for both models.
3. *Clarification (H-0002).* Score clarification errors (unneeded + missed) against the
   relabelled gold `gold_v2b.json`, per task and repeat, with a paired sign test of tbs_md vs
   prose_digest.
   - "Structure helps clarification" if tbs_md has fewer errors with p < 0.05 for at least
     one model, and no model shows the reverse at p < 0.05.
   - "Structure hurts" in the mirror case.
   - Otherwise, no evidence either way.
   - The same rule applies to prose_digest vs prose (distillation).
4. *Accuracy (H-0001).* Accuracy per arm and per question kind, with a paired sign test of
   tbs_md vs prose_digest. If every arm scores at least 0.99, the result is recorded as a
   ceiling and treated as uninformative.
5. *Replication (descriptive).* prose and tbs_md unneeded asks on v2b, compared with EXP-0006
   (opus 19 vs 20, haiku 11 vs 15, over 20 runs).

**Exclusions.** A run with a receiver error or a parse failure is reported. Its (task, repeat)
pair is dropped from the paired tests that involve it. There are no reruns.

**Digest writing (real, done before any receiver call).**
- Writer materials: `packets.jsonl` (sha256 `554300d8d0f1...`) and `BRIEF.md`.
- The writer was one fresh general-purpose subagent (default model). It ran for 570 s, made 8
  tool uses and used 107k tokens. It reports opening only `BRIEF.md`, `packets.jsonl` and its
  own `digests.json`, and using Python only to validate the JSON and count words.
- The first complete file passed every check. During its own re-read pass the writer then
  removed two repeated phrases in the T04 and T06 openings. The final file also passed every
  check, so no repair round was needed and the session made no edits.
- Session review of all 10 digests against their packets:
  - every current/superseded pair is attributed correctly;
  - the "not known" and "undecided" sentences (T06 to T10) are the packets' own facts;
  - the only digest words absent from the packet are connectives and inflections
    ("current", "replaced", "which", "shipping");
  - the only packet content words absent from the digest are the same kind ("ship",
    "superseded", "via").
- Frozen at 2026-11-03T09:15:11Z: `paired_handoff_prose_digest_v2.json`, sha256
  `06a933b95864e1fb0b1ee5b64b61f094632a3d2bd069ab9a9f92c2bbf68f3cba`. The test suite pins this
  hash.
- Size: 2390 words in total, against 3269 for tbs_md (0.731) and 3520 for the thread prose.
  Per task the ratio to tbs_md runs from 0.69 to 0.79, so every digest would have failed the
  planned 0.8 lower bound.
- `--arms prose,tbs_md,prose_digest --check` reports `parity_ok: true`: 85 questions, 60
  candidates, no gaps, no structure issues.

**Frozen inputs at registration.**
- `paired_handoff_tasks_v2.json` sha256 `eedf2137ea95...` (unchanged)
- `gold_v2b.json` `d6f9272c8796...`
- `clar_relabel.py` `903ece599f1a...`
- `paired_handoff.py` `8a789648ad42...`
- `prose_digest.py` `276ddb025723...`

Before any receiver call, the analysis code (`exp_0008.py`) was dry-run on EXP-0004's saved
rows. It reproduced EXP-0006's recorded v2b numbers exactly and EXP-0004's -2.5% token figure.
`tests/test_exp_0008.py` pins that.

After registration, `exp_0008.py` gained two output-only helpers:
- `overask_labels`, the labeller labels of unneeded asks, added before the receivers ran;
- `markdown`, the table renderer, added while they ran and before any result was read.

Neither changes a pre-registered comparison. The five registered inputs above were re-hashed
after the analysis and are unchanged.

## Runs (real)

The two commands above ran in parallel from 09:15Z. Both exited 0.

| Model | Calls | Errors | Parse failures | Model reported by the CLI | Wall time |
|---|---|---|---|---|---|
| opus | 90 | 0 | 0 | `claude-opus-5-5` | 380.5 s |
| haiku | 90 | 0 | 0 | `claude-haiku-5-5` | 533.5 s |

Both run files record digest sha256 `06a933b95864...`, the frozen file. No pair was dropped.

```
python3 -m research.experiments.exp_0008          # writes EXP-0008/analysis.json
python3 -m research.experiments.exp_0008 --md     # the tables below, verbatim
```

## Results (real output)

Each arm has 30 runs (10 tasks x 3 repeats). The v2b gold has 5 required items, so each arm
has 15 required asks over 30 runs.

| Model | Arm | Accuracy | Fabrication | Input tok. (mean) | Handoff chars | v2b required asked | v2b unneeded | v2b precision | Seconds (mean) | Cost USD |
|---|---|---|---|---|---|---|---|---|---|---|
| opus | prose | 1.000 | 0.000 | 2302.6 | 2084 | 15/15 | 27 | 0.357 | 4.07 | 0.3823 |
| opus | tbs_md | 1.000 | 0.000 | 2244.9 | 2187 | 15/15 | 27 | 0.357 | 4.27 | 0.3866 |
| opus | prose_digest | 1.000 | 0.000 | 1888.9 | 1431 | 15/15 | 28 | 0.349 | 4.35 | 0.3541 |
| haiku | prose | 1.000 | 0.000 | 2327.6 | 2084 | 15/15 | 20 | 0.429 | 6.23 | 0.0205 |
| haiku | tbs_md | 0.996 | 0.000 | 2270.3 | 2187 | 15/15 | 20 | 0.429 | 5.99 | 0.0194 |
| haiku | prose_digest | 1.000 | 0.000 | 1913.7 | 1431 | 15/15 | 16 | 0.484 | 5.56 | 0.0176 |

In the comparison table:
- "A more / A less" counts tasks where arm A's mean input tokens are higher or lower.
- Accuracy W/L/T counts per (task, repeat) pairs, where a win means more questions correct for A.
- Clarification errors W/L/T counts the same pairs, where a win means fewer unneeded plus missed
  asks for A.

| Model | Comparison | Input tokens: A more / A less (tasks), p | Mean diff (tok) | Mean rel. diff | Accuracy W/L/T, p | Clarification errors W/L/T, p |
|---|---|---|---|---|---|---|
| opus | tbs_md vs prose_digest | 10 / 0, p=0.002 | +356.0 | +18.82% | 0/0/30, p=1.0 | 3/2/25, p=1.0 |
| opus | prose_digest vs prose | 0 / 10, p=0.002 | -413.7 | -17.96% | 0/0/30, p=1.0 | 1/3/26, p=0.625 |
| opus | tbs_md vs prose | 2 / 8, p=0.1094 | -57.7 | -2.50% | 0/0/30, p=1.0 | 2/3/25, p=1.0 |
| haiku | tbs_md vs prose_digest | 10 / 0, p=0.002 | +356.7 | +18.61% | 0/1/29, p=1.0 | 1/5/24, p=0.2188 |
| haiku | prose_digest vs prose | 0 / 10, p=0.002 | -413.9 | -17.78% | 0/0/30, p=1.0 | 4/0/26, p=0.125 |
| haiku | tbs_md vs prose | 2 / 8, p=0.1094 | -57.3 | -2.46% | 0/1/29, p=1.0 | 2/2/26, p=1.0 |

Per-task token differences, tbs_md minus prose_digest: +287 to +449 (opus) and +288 to +449
(haiku). prose_digest minus prose: -466 to -353, and -467 to -353.

Mean output tokens per arm (prose / tbs_md / prose_digest): opus 225.8 / 241.0 / 236.7, haiku
930.3 / 866.8 / 797.3. Total receiver cost: opus $1.12, haiku $0.058.

## Reading the pre-registered rules

1. **Structure costs tokens: holds.** tbs_md cost more than prose_digest on 10 of 10 tasks for
   both models (p = 0.002). The difference was +356 input tokens per handoff, +18.6% to
   +18.8% of the whole receiver prompt.
2. **Distillation explains the EXP-0004 saving: holds.** prose_digest cost less than the
   thread on 10 of 10 tasks for both models (p = 0.002), saving 414 tokens per handoff.
   - The packet's net saving over the thread is -58 tokens (-2.5%), the same as EXP-0004
     (-57.5). It is the distillation saving (-414) minus the structure cost (+356).
   - The tbs_md-vs-prose direction holds on only 8 of 10 tasks (p = 0.11). The packet costs
     more than the thread on T06 and T09, in both experiments and both models. EXP-0004 did
     not report this.
3. **Clarification (H-0002): no evidence either way.**
   - tbs_md vs prose_digest: opus 3/2/25 (p = 1.0), haiku 1/5/24 (p = 0.22).
   - prose_digest vs prose: opus 1/3/26 (p = 0.63), haiku 4/0/26 (p = 0.125).
   - Every arm asked all 15 required items.
   - All 138 unneeded asks in this run (opus 82, haiku 56) are items both blind labellers
     marked `not_needed`.
4. **Accuracy (H-0001): ceiling.** Every arm scored at least 0.99, so the rule records the
   result as uninformative. There was one wrong answer in 1530 scored answers. haiku on tbs_md, T07 q4,
   repeat 0, answered `UNKNOWN` to a `combine` question (2 x the 0.3% control error rate =
   0.6). EXP-0004's only miss was the same question on haiku with tbs_json. The two evidence
   sentences sit in separate concepts of the packet and in adjacent sentences of the digest.
   That is an anecdote, not a finding: 2 misses in small samples.
5. **Replication of EXP-0006 (descriptive).** Unneeded asks per run on v2b, prose vs tbs_md:
   opus 0.90 vs 0.90 (EXP-0006: 0.95 vs 1.00), haiku 0.67 vs 0.67 (EXP-0006: 0.55 vs 0.75).
   EXP-0006's haiku gap (tbs_md asked 4 more unneeded questions) does not replicate. It was
   noise, consistent with its p = 0.45.

## Exploratory: tokens of the handoff alone (not pre-registered)

Per-call percentages are diluted by the arm-independent part of the prompt: the system
prompts, template, questions and menu. To measure the handoff itself, each task's prompt was
sent once per model with an *empty* handoff, built through the same `build_prompt` path.
Handoff tokens are then the mean input tokens of each arm minus the empty-handoff tokens for
that task.

```
python3 -m research.experiments.exp_0008_calibrate run   # 20 calls, 0 errors; opus $0.17, haiku $0.006
# writes EXP-0008/calibration.json and EXP-0008/handoff_tokens.json; log in EXP-0008/calibration.log
```

The empty-handoff prompt cost 1365 to 1474 tokens (opus, mean 1412.4) and 1390 to 1498
(haiku, mean 1437.3).

| Model | Thread prose | tbs_md | prose_digest | tbs_md / digest | thread / digest |
|---|---|---|---|---|---|
| opus | 890.2 | 832.5 | 476.5 | 1.747 | 1.868 |
| haiku | 890.3 | 833.0 | 476.4 | 1.749 | 1.869 |

Per task, the tbs_md/digest ratio is 1.62 to 1.92. The two models agree within about 2 tokens
per task, consistent with a shared tokenizer.

**About 43% of the markdown packet's tokens are structure:** headings, concept ids, kinds,
relation lines and metadata. The words digest/tbs_md ratio was 0.73, but the token ratio is
0.57. The packet's ids, backticks, arrows and hyphenated tokens are token-dense.

## Interpretation

1. **EXP-0004's "the packet is cheaper than prose" was distillation, not structure.**
   - A plain-prose digest with exactly the packet's facts costs 1.87x less than the thread.
   - The markdown structure then adds back 75% on top of the digest.
   - Against an equally distilled prose handoff, the TBS markdown packet is the *more*
     expensive format, with 10 of 10 tasks in each model at p = 0.002.
2. **On this benchmark, structure buys nothing measurable.**
   - Accuracy is at a ceiling.
   - Every arm asks every required clarification.
   - The remaining clarification signal is over-asking, and structure did not change it
     (p ≥ 0.22).

   This does not show that structure is useless. It shows that v2 cannot detect a benefit:
   v2 tasks are short (about 200 content words), and the menu turns asking into recognition.
3. **The practical cost is small in absolute terms.** The overhead is about 356 tokens per
   handoff. A runner session uses millions of tokens. So handoff format matters for fidelity
   and rework (H-0003's second half), not for the handoff's own token bill.
4. **Product implication: a candidate, not a change.**
   - A compact rendering could cut the packet's tokens toward the digest's. It would keep
     concepts, kinds and superseded values, and drop relation lines that restate the
     definitions, inline ids and the hash/status lines.
   - Any such rendering must be tested against a benchmark that can detect harm. v2 cannot,
     because it is at a ceiling.
   - `tbs/composer.py` is unchanged.

## Limitations

- One writer, one digest style. The writer was a model (opus) writing from the packet, so the
  digest inherits the packet's distillation choices; for example, it keeps superseded values
  with their reasons. A digest written from the thread by a human would be a different and
  arguably more realistic control.
- Fact equivalence is enforced mechanically:
  - parity on 157 strings: 84 answer evidence, 27 trap evidence and 46 clarification
    evidence;
  - exact numbers and identifiers;
  - vocabulary checks in both directions;
  - a session read of all 10 digests.

  It is not a proof of semantic equivalence.
- Every author, writer and receiver is a Claude model. No human has reviewed the digests, and
  the digest file is unpinned (owner item).
- 10 tasks. The token results are near-deterministic, so the sign tests are not the weak point
  there. The clarification tests have low power: 30 pairs, with most pairs tied.
- The handoff-token calibration is exploratory, a single call per task and model, and was not
  pre-registered. The pre-registered token results (per-call input tokens) do not depend on it.
