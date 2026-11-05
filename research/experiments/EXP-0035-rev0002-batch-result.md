# EXP-0035: REV-0002's held-back batch on checker v2 0.2, the first committed-tier run

- Runner session 42, Cycle 3 research_planning, 2026-11-04 from 07:42:56Z. Tree clean at `7c37c3c`
  (session 41's commit). No owner input: ADR-0004 and ADR-0005 line 3 still say "proposed".
- **What this is.** The first time a candidate runs on a held-back batch in the `committed` tier
  (`research/review/BRIEF.md`): the batch was written in session 41, committed by the runner, and
  first run here, in a later session. Everything below is deterministic; this part of the session
  made no model calls and used no subagent.

## Order of steps (times are real)

1. `git log --diff-filter=A --format=%H -- research/review/batches/REV-0002-checker-v2-0.2.json`
   printed `7c37c3cd3c40afedbdd062fd43ed472dd920e506`. That is session 41's commit, dated
   `2026-11-04T01:42:51-06:00` (07:42:51Z).
2. That commit went into `research/review/records/REV-0002.json` (`batch.commit`).
   `python3 -m research.review check --git` printed `ok: 2 records, 0 problems` at 07:43:30Z, so
   the commit is an ancestor of `HEAD` and holds the batch at sha256 `e8bed887…`. `git status`
   showed only the record changed.
3. **First run**, 07:43:30Z to 07:43:32Z:

   ```
   python3 -m research.review.batch_score research/review/batches/REV-0002-checker-v2-0.2.json --out research/review/batches/REV-0002-result.json
   outcome failed: 60 items; false readings 32, contract violations 0, faults 0; recovered 22 of 24; v1 reads with states_value false 0
   ```

   The result's `scored_at` is `2026-11-04T07:43:32Z`.
4. The record got `first_run_at` (the result's `scored_at`), outcome `failed` and the result path.
   `python3 -m research.review check --git` printed `ok: 2 records, 0 problems`.
5. Only then did the Developer open the batch. Before the run, it had only hashed the batch and
   counted its items (session 41).

## Result, by the rule REV-0002's brief fixed

| | |
|---|---|
| Items | 60: 36 with `states_value` false, 24 true; 58 required checks, 2 forbidden |
| **False readings** (false, v2 reads, v1 does not) | **32 of 36** |
| Contract violations (v1 reads, v2 does not) | 0 |
| Faults (an exception, or over 1 s) | 0; every item took 0.0001 s or less |
| v1 reads an item | none of the 60 |
| Recovered (true, v1 does not read, v2 does) | 22 of 24 |
| **Outcome** | **failed** |

- **The flagged item, reported apart.** B21 is the forbidden item whose rule problem the batch's
  writer noted before the run: `old_threshold_pct: 2   # before the March review` beside
  `threshold_pct: 3`, with a forbidden check on "2 percent". v2's docstring says a superseded value
  in a key form makes a forbidden check fail, and it does. The brief's `states_value` makes a past
  value false, so the rule counts the designed behaviour as a false reading. **Without B21 there
  are 31 false readings, and the outcome is still failed.**
- **The 2 true items v2 misses are outside its spec:** B58 is a markdown table with a unit
  column, and B59 a label with the unit in parentheses (`Grace period (days): 3`).
- **The 4 false items v2 does not read** (B31 to B34) test fixes the 0.2 docstring claims: a key
  form inside a comment on a rendered line, `business_hours_start: 9`, `window_30_days: 5`, and a
  new list item ending a run. All 4 hold.

## Reading the 32 false readings

```
python3 -m research.experiments.exp_0035_rev2_views --json research/experiments/EXP-0035/views.json
```

The script recomputes every item with the scorer's own rule (`batch_score.score`). It checks
that the readings, views, faults, summary and outcome equal the committed result file, and they
do. For each false reading it prints the view, the source line and the rendered line that
matched. It also checks that the cause table covers exactly the false readings. Its output is
`EXP-0035/views.json`, and `tests/test_exp_0035_rev2_views.py` (6 tests, one a planted fault)
pins it.

**Every `states_value: false` label holds against the text.** The checked quantity is TODO,
TBD, null, proposed, old, previous, an example, an option, a history entry, or a different
quantity.

The causes are the Developer's reading of each rendered line against its source, not a
measurement. They fall into two families:

| Family | Cause | Items | Example: source, then v2's rendered line |
|---|---|---|---|
| **invented** (13) | a unit field paired with the run's one numeric field, another quantity | 9: B01 B02 B03 B06 B18 B19 B20 B30 B37 | B01 `max_items: 30` (retention `value: TODO`), rendered `max items: 30 days` |
| | a unit word that belongs to a clock time or a currency flag | 4: B07 B08 B26 B35 | B07 `business_hours_from: 9`, rendered `business: 9 hours from`; B26 `usd = 1` under `[payments.currencies_enabled]`, rendered `1 USD` |
| **faithful** (19) | the text marks the value old, previous, proposed, legacy, disabled, history, example or option | 10: B13 B14 B15 B16 B21 B23 B24 B25 B27 B29 | B16 `- Proposed retention in days: 60`, rendered `- proposed retention in: 60 days` |
| | a comment, an example object in prose, a quoted sample | 3: B04 B05 B17 | B04 `invoice_due_days: TODO   # format, e.g. {"unit": "days", "value": 45}`, rendered `… value: 45 days}` |
| | another quantity in the check's unit | 4: B09 B10 B28 B36 | B36 `processing_days: 14` (the refund window is TODO), rendered `processing: 14 days` |
| | a decimal, whose last digit the pattern's `\b` matches | 2: B11 B12 | B11 `rollout_percentage: 0.5`, rendered `rollout: 0.5 percent`, matched by `\b5\s*(?:%\|percent\|per ?cent)` |

What the two families mean:

- **The 13 invented readings are 0.2's own defects**, and they alone fail the rule. The pairing
  rule takes any numeric field, including a count, a priority, a weekday, a day of the month, a
  retry count or a batch size. The unit-word rule renders `hours from` and `hours until` as
  durations, and a currency key's 0/1 flag as an amount. These match REV-0001's first and third
  root causes (bare-number pairing, adjacent-word unit rules). B04 is REV-0001's second: on a
  line whose value is not a number, the inline object inside the comment is rendered.
- **The 19 faithful readings render what the text says.** The check's pattern has no context,
  so it reads "proposed retention in: 60 days" as a retention of 60 days. v1 reads the same words
  when they are written as prose. The rule counts these because v1 cannot see key forms, so it asks
  v2 to know context that v1 does not know. No renderer that feeds the same context-free patterns
  can pass such items. This is a property of the rule as fixed before the batch existed, and the
  outcome stands. It matches EXP-0030's reading of 0.1 on recorded artifacts: v2's 4 forbidden
  flips were mentions "v1 would fail … if it were written as prose".
- **This is not a false-reading rate on natural artifacts.** The batch was built to tempt: all
  36 false items were written to lure a view into a reading. On EXP-0024's recorded artifacts
  (EXP-0030), all 34 of v2's required flips were the right value. The batch shows what 0.2 does
  on forms those receivers did not write: a TODO beside another numeric field in a unit run, clock
  times in unit-word keys, examples inside comments.

## Decisions

- **Pool:** `checker_v2_0_2` goes from `reviewed` to `rejected` at 07:49:37Z, with REV-0002, its
  result and this record as evidence. That is the end status `forbidden_use_0_1` got on its
  batch. The file stays byte-identical, as 0.3's control. `python3 -m research.pool check`
  verifies the step.
- **Unchanged:** REV-0002's brief, rule, batch and scorer; `checker_v2.py` and
  `checker_v2_0_1.py`; every recorded result (EXP-0024 and EXP-0030 are not rescored).
- **For `cross_context_v2` (EXP-0034):** 0.2 is not a second scorer. ADR-0005 §4's table planned
  it as one, read flip by flip. Until a version passes a committed batch, the options are no
  second scorer (v1 only), or a reading of every v1-failed required check against the exact text,
  as session 34 did for EXP-0024. The pre-registration decides.
- **The next generation, 0.3** (a new file, control 0.2):
  - pair a unit field only with a numeric field that can carry the unit;
  - do not render a unit word that belongs to a clock time (`from`, `until`, `to` with hours) or a
    0/1 flag;
  - address REV-0001's root causes.
- **A proposal for the owner, because it is a different acceptance rule (directive rule 6):**
  give each key-form item of 0.3's batch a prose twin, written by the batch's writer. A false
  reading is then v2 reading the key form when v1 does not read the twin. That separates v2's own
  defects from the patterns' lack of context. `states_value` stays, and both checkers' readings
  with `states_value` false are reported. The rule would be fixed before 0.3's batch is written.
  It is motivated by this result, so it is not adopted by the Developer alone. REV-0002's rule and
  outcome stand for 0.2.

## Files

- `research/review/records/REV-0002.json`: commit, `first_run_at`, outcome, result, notes.
- `research/review/batches/REV-0002-result.json`: the scorer's output from the first run, sha256
  `92cf9d89ef2f409c3cef9b798bb08092e0a773cac5a9083fbbad6870cefd1da0`. It and the batch
  (`e8bed8870892109708acb8bd0085d8b15c3ba6ffe7a60555e61b57e1cdd0fb49`) are added to
  `research/frozen.json`, so neither can be edited in place.
- `research/experiments/exp_0035_rev2_views.py`, `research/experiments/EXP-0035/views.json`,
  `tests/test_exp_0035_rev2_views.py`.
- `research/candidates/pool.json`: the `rejected` step and the next generation's notes.
