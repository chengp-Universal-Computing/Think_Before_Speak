# Work-order pilot tasks (dev data, EXP-0013)

`tasks.json` (schema `tbs.work-order-tasks/0.1`, scored by `research/benchmarks/work_order.py`)
holds two long Slack-style handoff threads. Each has a work order, the author's reference
artifact and 23 value checks:

- W01: a production rollout config for a notification fan-out service, as YAML. 2,054 words,
  13 required and 10 forbidden checks. By author A.
- W02: a cutover runbook for a Postgres 12 to 16 move, as a markdown checklist. 2,151 words,
  14 required and 9 forbidden checks. By author B.

About the tasks:
- The authors were two fresh general-purpose subagents working blind. Each opened no repository
  file other than its own output and ran only `work_order --check`.
- The check passes: the reference artifacts pass every check, and every forbidden check matches
  its own trap text.
- Both threads end with a request that lists the artifact's contents (see the EXP-0013
  limitations).
- Frozen 2026-11-03T11:48:16Z, sha256
  `77d5c430944362b639d49befc66c047fc53bf5f3cccb30a38d3e74c9a0fd2640`.

**Dev data.** These tasks decided the v3 design (no-go). Never use them as held-out data. They
can be used to develop sender-side fidelity measures (`research/benchmarks/blind_sender.py`).
Unpinned. Record: `research/experiments/EXP-0013-work-order-pilot.md`.
