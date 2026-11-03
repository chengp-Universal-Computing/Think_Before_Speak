# Work-order pilot 2 tasks (dev data, EXP-0015)

`tasks.json` (schema `tbs.work-order-tasks/0.1`, valid under `work_order --check --spec v2`) holds
two long Slack-style handoff threads for the condensed-handoff pilot. Each has a work order, the
author's reference artifact and value checks. Every derived check carries `inputs`, so a handoff
that states a derived value's inputs can be credited for carrying it.

- W03: an alerting and paging policy for one backend service, as one YAML document. By author A.
- W04: a rate-limit and quota policy for one public API, as one JSON document. By author B.

About the tasks:
- The authors were two fresh general-purpose subagents working blind under
  `research/experiments/EXP-0015/author_brief_template.md`. Each opened no repository file other
  than its own output and ran only `work_order --check --spec v2`.
- Unlike the EXP-0013 tasks, each thread ends with a request of at most 40 words that lists no
  contents and states no required value (checked by `--spec v2`).

- W03-cardauth-paging-policy: 2,183 words, 11 required (3 direct, 5 changed, 3 derived) and 10
  forbidden checks.
- W04-geocoding-api-rate-limits: 2,206 words, 11 required (2 direct, 5 changed, 4 derived) and
  10 forbidden checks.
- Frozen 2026-11-03T12:53:50Z, sha256
  `4198287c4a602c049a46997019f32ad4b27f10cbb5b5c8a50bdd63b18fedadef`.

Known measurement limits, found after the runs. The checks were not edited.
- W03 k5 and k8 reject hyphenated units ("12-minute"). EXP-0016 normalises those for fidelity.
- W04 k9 (`\bUTC\b`) rejects "00:00UTC".
- Derived `inputs` credit only the author's derivation path. W04 k6 can also be derived as
  435 x 3.

**Dev data.** Used by EXP-0015 and EXP-0016. Never use these tasks as held-out data. Unpinned.
Records:
- `research/experiments/EXP-0015-condensed-handoff-pilot.md`
- `research/experiments/EXP-0016-budget-sweep-pilot.md`
