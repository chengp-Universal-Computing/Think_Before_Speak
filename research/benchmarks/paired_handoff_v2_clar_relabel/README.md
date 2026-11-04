# Paired-handoff v2 clarification gold, blind relabel (v2b)

A second, independent labelling of the clarification gold in
`research/benchmarks/paired_handoff_tasks_v2.json`. That file is **not** modified, and the
EXP-0004 numbers computed with the original gold stand as recorded.

| File | What |
|---|---|
| `GUIDE.md` | Label definitions given to the labellers (`answered`, `required`, `not_needed`) |
| `materials.jsonl` | Exactly what labellers saw: each task's prose handoff and its 6 candidate questions. No gold, notes, evidence or receiver output |
| `labels_a.jsonl` | Labeller A, a fresh subagent on the default model (opus) |
| `labels_b.jsonl` | Labeller B, a fresh subagent on `sonnet` |
| `gold_v2b.json` | Derived by `python -m research.benchmarks.clar_relabel build`: required if both labellers say required, not required if neither does, disputed otherwise |

Status: unpinned candidate data, like everything else outside `research/benchmarks/data/`.
Record: `research/experiments/EXP-0006-clarification-gold-relabel.md`.
