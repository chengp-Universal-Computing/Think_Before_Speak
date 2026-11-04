# Paired-handoff v3 pilot tasks (dev data, EXP-0009)

`tasks.json` holds two long Slack-style hand-off threads in task schema 0.2:

- P01: orders pipeline, cron on Redshift to Airflow on Snowflake, 2,332 words;
- P02: payouts API staged rollout, 2,382 words.

Each has 20 questions (3 direct, 6 superseded, 4 distractor, 4 combine, 3 unknown) and 4
clarification candidates. Neither task has concepts, so only the `prose` arm exists.

- Written by one fresh general-purpose subagent working blind: it opened no repository file
  other than its output and ran only the benchmark's `--check`.
- Frozen 2026-11-03T10:04:01Z, sha256
  `f08c1f639122bba0da61fc574cf17c597b80532b007a320953e40634af862e92`.

**Dev data.** These tasks exist to decide the v3 design. Never use them as held-out v3 tasks.
Unpinned. Record: `research/experiments/EXP-0009-long-thread-ceiling-pilot.md`.
