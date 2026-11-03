# Paired-handoff v3 combine-heavy pilot tasks (dev data, EXP-0010)

`tasks.json` holds two long Slack-style hand-off threads in task schema 0.2. Most questions require
combining facts that are stated far apart:

- C01: capacity plan and rollout of an image-thumbnail service, 2,200 words, by author A;
- C02: a mobile app release train, 2,293 words, by author B.

Each task has 20 questions (12 combine, 2 direct, 2 superseded, 2 distractor, 2 unknown) and 4
clarification candidates. Combine questions carry a `derivation` field, which the benchmark
ignores.

- Neither task has concepts, so only the `prose` arm exists.
- `research/benchmarks/combine_check.py` passes with no issues and no warnings. Every combine
  question has 3 to 8 evidence strings spread over at least 655 words.
- The authors were two fresh general-purpose subagents working blind. Each opened no repository
  file other than its own output and ran only the two checks.
- Frozen 2026-11-03T10:46:31Z, sha256
  `c6be8e2ed04bff1585d794dbf80bcd62c081e5ea4096db854796c04d15b72d3c`.
- The "required" clarification labels are each author's single judgment and have not been
  blind-relabelled.

**Dev data.** These tasks exist to decide the v3 design. Never use them as held-out v3 tasks.
Unpinned. Record: `research/experiments/EXP-0010-combine-heavy-pilot.md`.
