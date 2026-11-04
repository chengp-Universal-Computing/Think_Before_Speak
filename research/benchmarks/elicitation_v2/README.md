# Elicitation benchmark v2 data (independent texts, two blind labellers)

Status: **unpinned candidate data.** Nothing here is protected by the integrity gate yet. To
make it a trusted benchmark, a person should review it, move `texts.jsonl`, `labels_a.jsonl`,
`labels_b.jsonl` and `gold.jsonl` into `research/benchmarks/data/` (for example as
`elicitation_v2_*.jsonl`), add them to `PROTECTED` in `gates/gates.py`, and re-pin with
`python -m gates pin`.

| File | What | Written by |
|---|---|---|
| `GUIDELINE.md` | Task definition for labellers and elicitors (7 kinds, span rules) | Session 3, before any text existed |
| `texts.jsonl` | 60 requests: `x01`-`x30` software requests (author A), `x31`-`x60` chat requests to an assistant, half software and half general work (author B). `author_intent` is the author's own clear/unclear intention: metadata, not a label | Two fresh subagents. They saw neither the guideline nor the elicitor or its data |
| `labels_a.jsonl` | Labeller A's issues per request | Fresh subagent on the default model (opus) |
| `labels_b.jsonl` | Labeller B's issues per request | Fresh subagent on `sonnet` |
| `gold.jsonl` | Derived by `python -m research.benchmarks.elicitation_v2_bench build-gold`; never hand-edited (a test re-derives it) | Script |

Labellers read only `GUIDELINE.md` and the texts without `author_intent`. They did not see
each other's labels or any elicitor output. Gold keeps what the two labellers agree on; see
the docstring of `research/benchmarks/elicitation_v2_bench.py` for the scoring rules.

Known limitations: all authors, labellers and model elicitors are Claude models; there is
no human label. Agreement between two models is not the same as correctness.

Frozen hashes (sha256):

- `GUIDELINE.md`: `1af12c03e4a542313bb1b5a8b438b1e853b32e08f57e73ff934beac24d22b845`
  (identical to `tbs/prompts/elicitation_v2.md`; a test enforces it)
- `texts.jsonl`: `0e801a04270ce6daaf084fd516e0a7084b97f6003805c52385bda8b25bf11fdf`
  (frozen 2026-11-03T07:50:30Z, before any v2 label or prediction)
- `labels_a.jsonl`: `798cc993cce9053ba37737ce3cf8d56efacf79c0b391fa9197f29744d0aadbd9`
- `labels_b.jsonl`: `bd82d6e8435335094e9d77fcbe7da9264eebe2bc4bce34c411ff028cffea6d56`
- `gold.jsonl`: `170cf1e442679adea6e284eb525ccb8e95f0d44c24f0ee27b94432d0caa81979`

Agreement: readiness agrees on 57 of 60 requests (Cohen's kappa 0.900). Issues: A flagged 38,
B flagged 31, 28 agreed (issue F1 0.812), 13 disputed. Gold: 29 ready, 28 not ready,
3 readiness-disputed. All 5 contradictions that A flagged are disputed, because B flagged
none.

Experiment record: `research/experiments/EXP-0005-model-elicitor-independent-labels.md`.
