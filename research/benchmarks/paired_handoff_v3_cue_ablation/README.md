# Cue-ablated copy of the combine-heavy pilot tasks (dev data, EXP-0011)

`tasks.json` is `../paired_handoff_v3_combine_pilot/tasks.json` with one change: the `text` of the
24 combine questions is rewritten so it no longer names which facts to combine. For example,
"Using Marcus's peak upload rate ..., how many workers does eu-west-1 need at peak?" becomes
"How many workers does eu-west-1 need at peak?".

- Everything else is unchanged, as `research/benchmarks/cue_ablation.py` verifies: the prose,
  gold, evidence, kinds, the other question texts, clarifications and every answer-format
  ending.
- Rewritten by one fresh general-purpose subagent. It kept part of the original clause in 3
  questions (C01 q12, C02 q10, C02 q14) so that the answer stays unique.
- Frozen 2026-11-03T10:57:19Z, sha256
  `daa72bbdf2ce1a1defafbff14a87e03491dd305b5aad85d2e715c3bfb697a811`.

**Dev data.** Never use it as held-out data. Unpinned. Record:
`research/experiments/EXP-0011-cue-ablation.md`.
