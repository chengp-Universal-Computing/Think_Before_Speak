# Long-thread clarification gold, blind relabel (v3b, EXP-0012)

A second, independent labelling of the 8 clarification candidates in the EXP-0010 dev tasks
(`research/benchmarks/paired_handoff_v3_combine_pilot/tasks.json`, which also serve EXP-0011's
cue-ablation file). Neither task file is modified, and the EXP-0010 and EXP-0011 numbers stand
as recorded.

| File | What |
|---|---|
| `GUIDE.md` | Label definitions given to the labellers (`answered`, `required`, `not_needed`); EXP-0006's guide with one sentence added to `answered` |
| `materials.jsonl` | Exactly what labellers saw: each task's thread and its 4 candidate questions. No labels, evidence, quiz questions or receiver output |
| `labels_a.jsonl` | Labeller A, a fresh subagent on the default model (opus), with a note per candidate |
| `labels_b.jsonl` | Labeller B, a fresh subagent on `sonnet`, with a note per candidate |
| `gold_v3b.json` | Derived by `python -m research.benchmarks.clar_relabel --set v3pilot build`: required if both labellers say required, not required if neither does, disputed otherwise |

Result: the labellers agree on all 8. 1 of the authors' 4 required candidates is confirmed
(C01 c1); the other 3 are `not_needed`.

Status: **dev data**, unpinned. Never use it as held-out data. Record:
`research/experiments/EXP-0012-long-thread-clarification-relabel.md`.
