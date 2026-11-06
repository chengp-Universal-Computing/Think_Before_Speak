# Review brief: the governance package and the Linker v2 registry correction (topic `governance`)

Read `research/review/c05/BRIEF_COMMON.md` first; it is binding. Topic name for paths: `governance`.
Taskbook `docs/directives/v3.1-cycle05.md` §7 and §9, decisions D-03 and D-06
(`governance/FOUNDER_DECISIONS_C05.md`), acceptance gates G08 and G09. **Final reply due by 07:35Z.**

## Under review (at bf3ad7f)

- `governance/PIN_PROPOSAL_C05.md`, `governance/PROTOCOL_D1_D8_REVIEW.md`,
  `governance/GATES_AND_DATA_INVENTORY.md`, `governance/dataset_inventory_c05.json`,
  `research/experiments/C05/governance_inventory.py`.
- `research/candidates/AUDIT-0001-linker-v2.md` and `research/candidates/pool.json`.
- Their sources: `docs/protocol/tbs-0.2.md` (§11 and the sections it cites), `research/decisions/`
  (ADR-0004 to ADR-0006), `gates/` and `gates/TRUSTED_MANIFEST.json`, the EXP-0044 and EXP-0045
  records under `research/experiments/`.

## Checks

- **G1 D1 to D8.** Each item's "original wording" is verbatim from its source (compare the quotes
  with the source text by script); each item has the six fields taskbook §7 requires (original
  wording, practical meaning, alternatives, compatibility impact, risks, recommended decision);
  nothing is presented as approved; the status is PENDING.
- **G2 Pin proposal.** It describes what `python -m gates pin` actually does (read the code; **do not
  run pin**); the files and hashes it lists match the files at bf3ad7f (recompute sha256); it is
  marked PENDING and asks for a human decision.
- **G3 Inventory.** Dataset hashes recompute; gate definitions and trusted evaluator entrypoints match
  `gates/`; the benchmark registration history matches the records it cites.
- **G4 Linker v2.** In your clone, compare `research/candidates/pool.json` between `dde1634` and
  `bf3ad7f`: only appended steps (`scored`, `rejected`) with evidence links, earlier entries
  unchanged. AUDIT-0001 has the six items of taskbook §9 (candidate identity, original registered
  criteria, measured outcomes, failed criteria, historical decision, current status SCORED, REJECTED
  FOR PROMOTION). EXP-0044's and EXP-0045's results and thresholds are unchanged since `dde1634`
  (`git diff --stat dde1634 bf3ad7f -- <their files>`).
- **G5 No impersonated approval.** Search `governance/`, `reports/` and `research/` for wording that
  presents a proposed rule, D1 to D8, a pin, a promotion or a plan as approved; check each hit.
- **G6 Registry checks.** In your clone: `python3 -m research.pool check` and
  `python3 -m research.frozen check` (they need `.git` for ancestry checks).
