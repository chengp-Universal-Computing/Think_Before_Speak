# Multi-artifact pilot task (dev data, EXP-0018)

`tasks.json` (schema `tbs.work-order-tasks/0.1`) holds one merged task,
`M01-four-artifact-pilot`. It is built deterministically from the four frozen dev work-order
tasks by `python3 -m research.benchmarks.multi_artifact --build FILE`; validate it with
`--validate FILE`. Do not edit it by hand. A test checks that a rebuild is byte-identical.

- **Sources**, in this order:
  - W01 (herald-dispatch rollout config, YAML) and W02 (invoices-db cutover runbook, markdown),
    from `work_order_pilot/`;
  - W03 (cardauth paging policy, YAML) and W04 (geocoding rate-limit policy, JSON), from
    `work_order_pilot2/`.

  The source files' sha256 values are stored in the task file.
- **Thread**: each source thread without its own last message, concatenated, then one 25-word
  final request that states no required value. 8,453 words in all.
- **Checks**: all 88 (49 required, 39 forbidden), unchanged, under prefixed ids (`W01.k13`).
  Each is tagged with its `source` and `artifact`. Scoring is per artifact block
  (`multi_artifact.check_reply`).
- **Added**: `inputs` on W01 k13-k16 and W02 k9-k11 (`multi_artifact.ADDED_INPUTS`), which
  follow the author's derivation path; fresh work orders for W01 and W02, which keep only the
  format rules of their cut last messages; and `spans`, each source's span of the thread.
- **Fidelity scope**: `fidelity_excluded` lists 12 required checks whose value or input patterns
  match another source's thread or reference block. A whole-handoff fidelity measure cannot
  attribute them, so 37 are scored.
- Frozen 2026-11-03T13:51Z, before any model output, sha256
  `f5c642c9d1647561db32728e775a63daf9dcdda5cffd1e8ccbe53bd1d3a3c439`.

**Dev data.** A synthetic merge of heavily used dev tasks, made for one pilot
(`research/experiments/EXP-0018-large-content-pilot.md`). Never use it as held-out data.
Unpinned.
