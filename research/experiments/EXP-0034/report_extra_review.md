# Review of `research/experiments/exp_0034_report_extra.py` (session 44, Reviewer)

Inputs: `orchestrator/state/s44_rx_a.py` (output `s44_rx_a.txt`), on a held-out-like directory
from `tests/test_exp_0034_report_review.build` (dev tasks renamed `H` + id, temp dir). No model
call. No held-out file opened.

Checked with no defect found: Q4's labels form (`{"labels": {...}}`) and elicitor file
(`elicit_heldout.json` `rows`) match `exp_0024_report.main`, and the labels `haiku`/`opus` match
`MODELS`. The flip list uses haiku, `called` rows, counted (`keep`) required checks, v1 against
v2 0.2. The strict flag lines stay lenient flags. An empty text, a `None` text and dropping every
suspect raise nothing. The output passes `json.dumps(..., allow_nan=False)` and has no `cost_usd`.

## X1 (high): `skipped_jobs` / `q4_part`: elicitor jobs the cap stopped are not counted, and Q4 still decides
- **Input:** the build directory, plus `labels.json` = `{"labels": {"HD11": [], "HD12": []}}` and
  `elicit_heldout.json` = `{"rows": [haiku rows for HD11, HD12], "skipped": [opus HD11 and HD12, "error": "cost_cap"]}`.
  The driver's `run_elicitors` puts cap stops in `skipped`, not in `rows`.
- **Observed:** `complete: true`, every `skipped_jobs` count is 0, and `q4.run: true`, with
  `decision: {"beats_surface_rules": false, "clears_model_bar": false}` worked out from haiku
  only. `model_rows_left_out.opus` = both tasks.
- **Required:** EXP-0024's assembly (`analyse`, lines 372-376 and 431-433) counts elicitor
  cost-cap jobs as stopped jobs, and adds a pending item when a model elicitor has no row
  without an error. Either one means no decision. Amendment 2, item 13 says the record reports
  the total. Here the opus model bar is dropped from Q4's decision without any notice.

## X2 (medium): `skipped_jobs`: gold jobs the cap stopped are not counted
- **Input:** the build directory with `gold/opus.json` `skipped` =
  `[{"task": "HD11", "arm": "2", "key": "gold-x", "error": "cost_cap"}]` (verdicts present).
- **Observed:** `final: true`, `complete: true`, and `skipped_jobs` lists only receiver chunks.
- **Required:** EXP-0024's `analyse` counts `gold_skipped` that are not missing-material as
  stopped jobs, so no decision is made. The count of jobs the cost cap stopped leaves these out.

## X3 (medium): `lenient_outcomes`: lines that are not flags are still removed from the value body
- **Input:** a task with defined `r1` (check `30 days`, `flag_any_of` `retention`, value `\d+ days`)
  and gap `g1` (`flag_any_of` `approver`, value `alice`). The artifact is one-line JSON:
  `{"keep": "45 days", "approved_by": "alice", "note": "UNRESOLVED: budget owner"}`.
- **Observed:** strict gives `r1: wrong` and `g1: fabricated`. Lenient gives `r1: omitted` and
  `g1: omitted`, although neither referent is flagged under either reading. `is_lenient_flag`
  ignores `flag_any_of`, so the whole line leaves the body. In a one-line JSON document that is
  the whole artifact. The same text over several lines gives the strict outcomes.
- **Required:** under Amendment 3, a flag is a line that contains `UNRESOLVED:` "and that
  `flag_any_of` matches". Only the flag definition changes. A line that no referent's
  `flag_any_of` matches is not a flag, so it should stay in the body, and an unflagged referent's
  outcome should not change. Here the lenient wrong and fabricated shares go down, and omitted
  goes up.

## X4 (low): `LENIENT_FLAG`: matches lines that do not contain `UNRESOLVED:`
- **Input:** `Owner: **UNRESOLVED**: not stated`, `the vendor is unresolved : ask Ops`,
  `- note \`UNRESOLVED\`: x`.
- **Observed:** `is_lenient_flag` gives True for each. None of them contains `UNRESOLVED:`, and
  none is a strict flag line.
- **Required:** Amendment 3 says "any line that contains `UNRESOLVED:` anywhere,
  case-insensitively". The strict lines are already kept through `FLAG_LINE.match`. Allowing
  emphasis marks and spaces before the colon anywhere on the line goes beyond the text, so the
  lenient-only flag counts can be too high.

## X6 (high): `q4_part`: Q4 decides when the labels file holds no labels
- **Input (`s44_rx_b.py`):** the build directory, `labels.json` = `{"labels": {}}`, and an
  error-free haiku and opus elicitor row for each task.
- **Observed:** `q4.run: true` and `decision: {"beats_surface_rules": false, "clears_model_bar": false}`.
  Every gold entry has `labels: 0, matched: 0`, and the linker rate is `{"recall": null, "gold": 0}`.
  `complete: true`.
- **Required:** EXP-0024's `analyse` (lines 428-429) adds the pending item "no labels, so Q4 has
  no gold" when the labels are empty, so no decision is made. Here a Q4 verdict is printed with
  no gold.

## X5 (low): `artifact_format`: picks a format the work order rejects
- **Input:** `work_order` = `Write the config as JSONL lines, not YAML.`
- **Observed:** `yaml`. `\bJSON\b` does not match `JSONL`, so the first word that matches is the
  one in "not YAML".
- **Required:** no registered definition. This is the module's own rule ("named by the work
  order"). It is a weak rule for pass rates by format, not a breach of the registration.
