# Elicitation benchmark v3 data (fresh held-out set; same pipeline as v2)

Status: **unpinned candidate data.** Nothing here is protected by the integrity gate. To make it
trusted, a person should review it, move it into `research/benchmarks/data/`, add it to
`PROTECTED` in `gates/gates.py`, and re-pin with `python -m gates pin`.

v3 was built because `det_v2` (`tbs/candidates/elicitation_det_v2.py`) was developed against the
failure analysis of `det_v1` on v2, so v2 can no longer score it fairly. v3 uses the same
guideline, the same blind-labelling setup and the same harness as v2, with new authors and
new labellers.

| File | What | Written by |
|---|---|---|
| `texts.jsonl` | 60 requests. `y01`-`y30` are software requests to a colleague or coding assistant (author C). `y31`-`y60` are chat requests to an assistant, 15 software and 15 general work (author D). `author_intent` is the author's own clear/unclear intention: metadata, not a label | Author C: fresh subagent on the default model (opus). Author D: fresh subagent on `sonnet`. Neither saw the guideline, any elicitor or any benchmark data |
| `labels_a.jsonl` | Labeller A's issues per request | Fresh subagent, default model (opus) |
| `labels_b.jsonl` | Labeller B's issues per request | Fresh subagent, `sonnet` |
| `gold.jsonl` | Derived by `build-gold`, never hand-edited | Script |

The guideline is `research/benchmarks/elicitation_v2/GUIDELINE.md` (sha256
`1af12c03e4a542313bb1b5a8b438b1e853b32e08f57e73ff934beac24d22b845`), unchanged. Each labeller had a
private directory holding only that guideline and the texts without `author_intent`.

Reproduce the derived files and scores:

```bash
python3 -m research.benchmarks.elicitation_v2_bench build-gold --texts research/benchmarks/elicitation_v3/texts.jsonl \
    --a research/benchmarks/elicitation_v3/labels_a.jsonl --b research/benchmarks/elicitation_v3/labels_b.jsonl \
    --out research/benchmarks/elicitation_v3/gold.jsonl
python3 -m research.experiments.exp_0007 score
```

Frozen hashes (sha256):

- `texts.jsonl`: `1456a9f504e84aebdc54bd38ae69e73887e768c117abcdabb0716f3ebbcfb1cf`
  (frozen 2026-11-03T08:35:42Z, before any v3 label or prediction)
- `labels_a.jsonl`: `1bba10fda159bf563f7e841c27139c038800f801ed1a0b3934aca0663f95881b`
- `labels_b.jsonl`: `1b020efa57cbf6f69dbe5fdcd68709be8fa58e104bf0b0dadd665b9d36b9083c`
- `gold.jsonl`: `507d36d2cf60dc74f5abe999575f81ac721367eb38719b33c89211a99c9d909d`

Agreement:

- Readiness agrees on 55 of 60 requests (Cohen's kappa 0.830).
- Issues: A flagged 36 and B flagged 33; 24 are agreed (issue F1 0.696) and 21 disputed.
- Gold: 32 ready, 23 not ready, 5 readiness-disputed.
- Agreement is lower than on v2 (kappa 0.900, issue F1 0.812).

Experiment record: `research/experiments/EXP-0007-fresh-heldout-elicitation-v3.md`.
