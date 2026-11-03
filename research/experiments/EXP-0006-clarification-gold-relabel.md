# EXP-0006: Blind relabelling of the paired-handoff v2 clarification gold

- Date: 2026-11-03, runner session 3 of Cycle 1.
- Re-tests: H-0002 (TBS handoffs reduce clarification overhead) on independently validated gold.
- Code: `research/benchmarks/clar_relabel.py`; data in
  `research/benchmarks/paired_handoff_v2_clar_relabel/`.
- Why: EXP-0004's clarification misses cluster on a few "required" items in every arm
  (T06 c2, T07 c4, T08 c5, T01 c2). The task authors labelled those items required by
  judgment, and no one else checked them.

## Pre-registration (written 2026-11-03T08:07Z, before any relabel existed)

**Materials.** `clar_relabel prepare` wrote, for each of the 10 tasks, the prose handoff and its
6 candidate clarifying questions, and nothing else: no gold, notes, evidence or receiver
output (`materials.jsonl`, sha256 `70454f00915a...`; task file sha256 `eedf2137ea95...`,
unchanged). Each labeller has a private copy in `orchestrator/state/clar_label_{a,b}/` with
`GUIDE.md`, which defines three labels: `answered`, `required` and `not_needed`.

**Labellers.** Two fresh subagents work independently: A on the default model (opus), B on
`sonnet`. They are told to read only their two files and to label by judgment, not by script.

**New gold (v2b).** A candidate is required when both labellers say `required`, not required
when neither does, and disputed otherwise. Disputed candidates are excluded. The original
task file and EXP-0004's numbers are not changed.

**Analysis (no new receiver calls).** The saved EXP-0004 rows (`EXP-0004/opus.json`,
`EXP-0004/haiku.json`, 20 runs per arm) are re-scored against v2b. For each model and arm:
clarification precision, recall, unneeded and missed asks. Paired sign test on per-run
clarification errors (unneeded + missed) for `tbs_md` vs `prose` and `tbs_json` vs `prose`.
Also reported: how many of the original 20 required items v2b confirms.

**Reading rule.** H-0002 gains support only if `tbs_md` has fewer clarification errors than
`prose` with sign-test p < 0.05 for at least one model, and no model shows the reverse at
p < 0.05. Otherwise it stays directional or unsupported. Module sha256 at registration:
`903ece599f1a...`.

## Labelling (real)

- Labeller B (`sonnet`): 20 s, 3 tool uses, 33.9k tokens. Totals: answered 40, required 7,
  not_needed 13.
- Labeller A (opus): 554 s, 3 tool uses, 91.8k tokens. Totals: answered 40, required 5,
  not_needed 15.
- Both label files were copied unchanged to `paired_handoff_v2_clar_relabel/labels_{a,b}.jsonl`
  (sha256 `20ec1f6322bd...` and `c05cafcac715...`).

## Results (real output)

```
python3 -m research.benchmarks.clar_relabel build
python3 -m research.benchmarks.clar_relabel rescore research/experiments/EXP-0004/opus.json \
    research/experiments/EXP-0004/haiku.json --out research/experiments/EXP-0006/rescore.json
```

**Agreement.** Over 60 candidates, the two labellers give the same three-way label to 96.7%.
On required vs not required, Cohen's kappa is 0.815. Gold v2b (sha256 `d6f9272c8796...`) has
5 required, 53 not required and 2 disputed candidates.

**Against the original gold:**

- All 40 originally *answered* candidates are labelled `answered` by both labellers, so the
  evidence-parity design holds.
- Of the 20 originally *required* candidates, both labellers confirm **5**: T05 c5, T07 c1,
  T08 c2, T09 c1 and T10 c2.
- Both labellers mark **13** of them `not_needed`. These include every item on which EXP-0004's
  misses clustered: T01 c2, T06 c2, T07 c4 and T08 c5.
- **2** are disputed (A `not_needed`, B `required`): T03 c5 and T04 c5.
- No originally answered candidate became required.

**EXP-0004 receivers re-scored on v2b** (20 runs per arm; 10 required asks per arm):

| Model | Arm | Required asked (recall) | Unneeded asks | Precision | F1 |
|---|---|---|---|---|---|
| opus | prose | 10/10 (1.00) | 19 | 0.345 | 0.513 |
| opus | tbs_md | 10/10 (1.00) | 20 | 0.333 | 0.500 |
| opus | tbs_json | 10/10 (1.00) | 19 | 0.345 | 0.513 |
| haiku | prose | 10/10 (1.00) | 11 | 0.476 | 0.645 |
| haiku | tbs_md | 10/10 (1.00) | 15 | 0.400 | 0.571 |
| haiku | tbs_json | 10/10 (1.00) | 13 | 0.435 | 0.606 |

Paired sign tests on clarification errors per run (wins/losses/ties for the TBS arm):

- opus tbs_md vs prose: 1/3/16, p=0.625;
- opus tbs_json vs prose: 1/1/18, p=1.0;
- haiku tbs_md vs prose: 2/5/13, p=0.453;
- haiku tbs_json vs prose: 1/3/16, p=0.625.

## Interpretation

1. **EXP-0004's directional support for H-0002 was an artifact of the gold.** Under the
   original gold, `tbs_md` seemed to miss fewer required clarifications (opus 6 vs 7, haiku 13
   vs 17). Under independently validated gold, no arm in either model misses a single required
   clarification. The original "misses" were mostly receivers correctly skipping questions that
   both new labellers judge unnecessary.
2. **On validated gold the only difference is unneeded asks, and there `tbs_md` is slightly
   worse.** It asks 1 more unneeded question than prose for opus and 4 more for haiku. The
   difference is not significant (p=0.625 and p=0.453). By the pre-registered rule, H-0002 is
   **not supported**, and there is no significant evidence of harm either.
3. **The menu design hides most of the signal.** Receivers asked every truly required question
   in every arm. With a fixed menu, the remaining variance is over-asking, not missing.
4. **This is a lesson for TBS's own benchmarks:** gold written by one author's judgment can
   create a result in either direction. EXP-0005 and EXP-0006 both show that a second blind
   labeller changes the conclusion. Make that the standard for any judgment-based gold.

## Limitations

- Both new labellers are Claude models, as were the original authors; no human has labelled.
- 10 tasks with 5 confirmed required items: very low power. The re-scoring reuses EXP-0004's
  receiver outputs (one run set, 2 repeats).
- "Unneeded" now includes unanswered-but-not-needed questions. The receiver prompt asked for
  "every candidate you would need answered before you could start, and only those", so
  over-asking counts as an error under that instruction. A more cautious receiver might
  reasonably be preferred in practice.
