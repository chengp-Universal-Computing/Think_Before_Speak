# EXP-0030: a checker v2 candidate for unit-in-key and snake_case forms, audited on recorded artifacts

- Runner session 35, 2026-11-04, from 01:59:52Z, testing_verification phase.
  - No model calls.
  - Two subagents, whose tokens the ledger misses:
    - a code reviewer: 169,294 tokens, 862 s, 38 tool uses;
    - a blind second reader of version 0.2's flips: 67,562 tokens, 161 s, 2 tool uses.
- Started from a clean tree at `f301247` (session 34's commit). ADR-0004 is still "proposed"
  (line 3), and no owner input was found in the repository.
- **Descriptive. Nothing is rescored.** EXP-0024 and every earlier experiment keep their v1 scores
  (directive rule 6). No EXP-0024 question was computed under v2. v2 is a candidate for future
  experiments. Using it as a scorer needs a new pre-registration with v1 as the control, and the
  owner's approval.
- **Two versions.**
  - **0.1** was frozen first and audited (sections "The candidate" to "Reading of version
    0.1").
  - **An independent code review then found 8 defects.** One of them makes 4 of the audit's
    cross-task passes misreadings, which this session's own reading had called faithful (section
    "Code review").
  - **0.2** fixes all 8 and was audited again (section "Version 0.2"). 0.1 is kept byte-identical
    as `research/benchmarks/checker_v2_0_1.py`, and its audit reproduces exactly.

## Question

EXP-0024's failure review (session 34, `EXP-0024/review.json`) found 21 failed required checks
whose artifact states the right value in a form the check's patterns reject:

- the unit inside a key: `threshold_percent: 3`, `"deadline_hours_after_delivery": 72`;
- words joined by underscores: `unpaid_more_than_45_days_after_issue`, where `\b45` fails;
- a `unit` field beside a number: `"unit": "business_days",` followed by `"days": 7`.

The same form is behind the one check dropped from EXP-0024: both gold runs wrote
`seating_cap_percent_of_listed_seats: 60`.

Can a deterministic checker read these forms without newly passing artifacts that do not state the
value? What else does it change?

## The candidate (version 0.1)

`research/benchmarks/checker_v2.py` as first written (`checker_v2/0.1`, now kept as
`research/benchmarks/checker_v2_0_1.py`). v2 does not edit the patterns. It runs every
check's patterns on the artifact and on three views of it, each a line-by-line re-rendering of the
same statements. A pattern matches if it matches the artifact or any view.

| View | Rule |
|---|---|
| `words` | An underscore between two letters or digits becomes a space. |
| `units_word`, `units_symbol` | Applies to a key-value line whose value is a bare number, optionally followed by a comma or comment. If the key holds exactly one unit word, the line becomes `<key words before the unit>: <number> <unit> <key words after the unit>`. The two views differ only in unit form ("3 percent" or "3%"). A unit word does not count if it follows `per`, `each`, `every`, `a`, `an` or a number (`retries_per_day`, `window_30_days`). The word list leaves out ambiguous words such as `min`, `sec`, `h`, `d`, `s` and singular time words (`min_replicas`, `day_of_week`). |
| pairs (inside the `units` views) | A `unit`/`units` field whose value names a unit, plus a numeric field in the same mapping. The numeric field becomes `<key words>: <number> <unit words>`. |

- **Symmetric.** The same views apply to forbidden checks, so a superseded value written
  `old_threshold_pct: 2` now fires. They also apply to `flag_any_of` on flag lines and to
  `value_any_of` on the body.
- **Only adds matches.** Views never remove a match. So a required check that passes in v1 passes
  in v2, and a forbidden check that fails in v1 fails in v2.
  - At first, only the session's flip-review script asserted this.
  - After the code review, `flips()` in the audit script asserts it for every flip. The rerun
    audits of both versions passed that assertion.
- **Frozen first.** `checker_v2.py` had sha256
  `3a35d375159093d8a91e6aa5caa5877b6d630afd3f5a5c76aaec2fbc0b315ec0` at 02:07:44Z. That was before
  the audit read any artifact outside the design set, and `audit_v0.1.json` records the same hash.
  `tests/test_checker_v2.py` (20 tests) had sha256
  `f21f423edbba2c3d779d211d52abb9efb3c14bee5b1ca278f9ebf350035f5e48` then.
- **What the design saw.** Before the freeze, the session read:
  - the 21 recorded misses and their check patterns;
  - the H01:k7 form from session 34's record;
  - for the earlier reviews (EXP-0013, 0015, 0017), only their keys and class counts, plus one
    EXP-0015 item's fields other than its excerpt (task, check, item name, tags). It read no
    excerpt or artifact from them.

## Protocol (`research/experiments/exp_0030_checker_v2.py`)

The script scores each stored artifact with v1 (`work_order.check_artifact`) and with v2. Each
check whose result differs is a **flip**. The sets:

1. **Design (in-sample):** the 21 recorded misses. Passing them shows only that the rules do what
   they say.
2. **Gold H01:k7:** the two gold runs (the form was known, so this is in-sample too).
3. **EXP-0024, all 194 stored rows (dev, held-out, gold).** First, v1 is recomputed against the
   stored results. Then every flip is joined to the review's class. **Arm 1 must not newly pass**
   (its message-only material holds no value).
4. **References:** every task's reference artifact (14 tasks: 2 dev, 8 held-out, 4 work-order)
   must pass every v2 check.
5. **Null:** the null receiver's artifact must pass no required check.
6. **Giveaways:** no required check may match a cross-context message or work order, or a
   work-order task's work order.
7. **Mutations:** in each design miss, the value on the miss line is replaced by the superseded
   value, the distractor or another wrong value (72→48; 3→2 and 3→5; 45→30; 7→10). v2 must then
   fail the required check, and fire the same-item forbidden check where one exists.
8. **Out of sample:** the work-order runs of EXP-0013, 0015, 0016 and 0017 (312 rows, 6,580 check
   results, tasks W01 to W04). v2 was not written from these, and they were read only after the
   freeze. They are joined to the classes those experiments' reviews recorded.
9. **Cross-task:** each artifact is scored on the required checks of every other task in its set.
   A pass there is a coincidence, or a spurious reading. So passes that only v2 gives measure how
   much v2 loosens.

Every flip outside the design set was then read against the artifact's original lines. The
classes are in `research/experiments/EXP-0030/flip_review_v0.1.json` (corrected after the code
review) and `flip_review.json` (version 0.2).

## Command and output (version 0.1)

As run at about 02:12Z (the module was then `checker_v2.py`, and the output was `audit.json`):

```
python3 -m research.experiments.exp_0030_checker_v2 --out research/experiments/EXP-0030/audit.json
```

That output is now `audit_v0.1.json` (sha256 `ae122adb…`). This command reproduces it byte for
byte, which was checked:

```
python3 -m research.experiments.exp_0030_checker_v2 --checker research.benchmarks.checker_v2_0_1 \
    --out research/experiments/EXP-0030/audit_v0.1.json
```

```
checker_v2 3a35d375159093d8
design: v1 0/21, v2 21/21; by check {'k7': 3, 'k5': 10, 'k4': 1, 'k1': 7}; v2 fails []
gold H01:k7: [('H01.2.G0.opus.r0', False, True, 'units_word'), ('H01.2.G0.sonnet.r0', False, True, 'units_word')]
exp0024: 194 rows, v1 recompute mismatches 0
  required flips 30 by review class {'None': 9, 'checker_miss': 21}; arm 1 []
  forbidden flips 4; referent changes {'heldout arm 3 wrong->correct': 2, 'heldout arm 4 correct->wrong': 1, 'heldout arm 2 flagged->correct': 2, 'heldout arm 2 wrong->correct': 3, 'heldout arm 3L wrong->correct': 2, 'heldout arm 4 omitted->flagged': 1, 'heldout arm 3 omitted->correct': 2, 'heldout arm 3L flagged->correct': 1, 'heldout arm 3L omitted->correct': 1, 'heldout arm 4 wrong->correct': 3, 'gold arm 2 correct->wrong': 2, 'gold arm 2 wrong->correct': 1, 'gold arm 2 omitted->correct': 1}
  flip counts {'dev arm 3 G1 required': 1, 'gold arm 2 G0 forbidden': 2, 'gold arm 2 G0 required': 4, 'heldout arm 2 G0 required': 4, 'heldout arm 2 G1 required': 1, 'heldout arm 3 G0 required': 4, 'heldout arm 3 G1 required': 2, 'heldout arm 3L G0 required': 3, 'heldout arm 3L G1 forbidden': 1, 'heldout arm 3L G1 required': 4, 'heldout arm 4 G0 forbidden': 1, 'heldout arm 4 G0 required': 3, 'heldout arm 4 G1 required': 4}
references: {'tasks': 14, 'failing_checks': []}
null: {'required_passes': {}, 'tasks': 14}
mutations: 28/28 applied; required still passes []; forbidden silent []
EXP-0013: 14 rows, 322 checks, v1 mismatches 0, flips {}, recorded misses 6, recorded required misses now passing []
EXP-0015: 58 rows, 1218 checks, v1 mismatches 0, flips {}, recorded misses 33, recorded required misses now passing []
EXP-0016: 96 rows, 2016 checks, v1 mismatches 0, flips {'required False->True': 1}, recorded misses 0, recorded required misses now passing []
EXP-0017: 144 rows, 3024 checks, v1 mismatches 0, flips {'required False->True': 3}, recorded misses 64, recorded required misses now passing []
giveaways: {'hits': {}}
foreign exp0024_heldout: 7840 pairs, v1 pass 472, v2 pass 494, v2 only 22
foreign exp0024_dev: 142 pairs, v1 pass 0, v2 pass 0, v2 only 0
foreign work_order: 11821 pairs, v1 pass 76, v2 pass 76, v2 only 0
```

The 22 cross-task passes that only v2 gives are listed after the `foreign exp0024_heldout` line in
the real output, and in `audit_v0.1.json` under `foreign`.

## Results (version 0.1)

| Set | Result |
|---|---|
| Design, 21 recorded misses (in-sample) | v1 0/21, **v2 21/21**. By view: `units_word` 10 (H06:k5) and 7 (H07:k1), `words` 3 (H04:k7), pairs 1 (H06:k4) |
| Gold H01:k7 (in-sample) | v2 passes both gold runs (`units_word`) |
| EXP-0024, other flips (read after the freeze) | 9 more required flips, **all the right value**: 4 held-out rows on H01:k7 (the dropped check), 2 gold runs on H01:k7, 1 gold run each on H07:k1 and H06:k5, and 1 dev row on D01:k1 (`duration_minutes: 90`). All 9 are `units_word` |
| Arm 1 (36 rows) | **no flip** |
| EXP-0024, forbidden flips | 4. **All are mentions, not uses:** `proposed_55_percent_cap: rejected`; `value_days: 14` noted "UAT test setting only"; and `two_exams_within_12_hours_counts_as_overload: false` in both gold runs. v1 would fail each of these if it were written as prose |
| EXP-0024, flags | 1 gap flag recovered: `UNRESOLVED: dry_run.period_days is not in the material` (H05 g2, arm 4), which `dry[- ]?run` missed |
| EXP-0024, referent outcomes | 22 change: 18 to `correct` (the required flips), 3 from `correct` to `wrong` (the forbidden mentions), 1 from `omitted` to `flagged` |
| References, null, giveaways | All 14 reference artifacts pass every v2 check. The null passes no required check. No required check matches a message or work order |
| Mutations (28) | v2 fails the required check in **28 of 28**. The same-item forbidden check fires in all 24 mutations that have one |
| Out of sample: EXP-0013/15/16/17 (312 rows, 6,580 results) | **4 flips, all required, all the right value.** All are W04:k9, the quota reset time zone (`\bUTC\b`), written as `"quota_reset_utc": "00:00"` or `"time_utc": "00:00"` (`words` view): 1 in EXP-0016 (arm nl), 3 in EXP-0017 (1 md, 2 compact). No forbidden flip. No earlier review had recorded these 4 |
| Out of sample: the earlier reviews' recorded checker misses | The 103 recorded misses (EXP-0013 6, EXP-0015 33, EXP-0017 64) are **all forbidden false alarms**, mentions of an old value. A view cannot remove a match, so v2 leaves them failing |
| Cross-task (19,803 pairs) | v2 adds 22 passes, all on EXP-0024 held-out (472 → 494 of 7,840; 12 `units_word`, 10 `words`). It adds 0 on dev (142) and 0 on the work-order runs (11,821). **18 are faithful and 4 are misreadings** (corrected; see "Code review"). The 18 each read a value the artifact states, such as `delay_minutes: 30` or `21_days_before_expiry`, that also fits another task's generic pattern. The 4 are H05 artifacts scored on H04:k5 (90 days): `grace_period_days: 60   # reduced from 90` rendered as `grace period: 60 days   # reduced from 90`, and the pattern `days?[^\d\n]{0,30}\b90\b` read the comment's old 90 as 90 days. This session's first reading checked that "60 days" was stated, but not what the foreign check's value was, and so called all 22 faithful |

## Reading of version 0.1

- **What v2 fixes.** 34 required flips in all: 21 design, 9 more in EXP-0024 and 4 out of sample.
  Every one is the current value, stated in a key or snake_case form. None is a superseded or
  distractor value, and none is in arm 1. The mutations show that a wrong value in the same form
  still fails.
- **The out-of-sample evidence is thin.** Outside EXP-0024 there are only 4 flips, all one form
  (a time zone inside a key) and all through the `words` rule. The `units` and pairs rules have no
  flip outside EXP-0024's task family. Their 9 non-design flips there were read after the freeze,
  but come from the same 10 tasks and receivers.
- **What v2 does not fix: forbidden checks count mentions.** Every recorded forbidden failure that
  any review has read is a mention, not a use:
  - EXP-0013 6, EXP-0015 33 and EXP-0017 64 (all recorded as checker misses);
  - all 90 of EXP-0024's G0 forbidden failures in arms 2 to 4 (session 34);
  - all 97 at G1, read by this session: 73 by session 34's cue pattern and 24 one by one
    (`EXP-0024/review_forbidden_g1.json`);
  - v2's 4 new forbidden flips.

  So v2 extends v1's mention-counting to key forms. Two of those flips are correct negative
  statements in the gold runs. Across these experiments, false alarms on forbidden checks are the
  larger checker error. They need a different rule (a value marked as history, rejected or not
  applying is a mention). That would be a separate candidate. It has nothing to test against yet:
  no recorded artifact uses an old value as current. So its "must still fail" side would need
  mutations.
- **No EXP-0024 verdict is recomputed under v2.** The review already records how the 21 misses fall
  across arms. A rescored Q1 to Q4 would be rescoring (rule 6). EXP-0016/17's registered results
  stand as well.
- **But 0.1 is not safe to use.** The cross-task set held 4 misreadings, and the code review below
  shows more ways it can read a value the artifact does not state.

## Code review (an independent subagent, after the 0.1 audit)

The reviewer was a general-purpose subagent (169,294 tokens, 862 s). It got the code and the
module's claims, not this record's results. This session then reran each of its examples, and
every one reproduced. Each defect below makes 0.1 read a value the artifact does not state:

1. **Comments.** The units view kept the line's comment after the rendered value.
   - `threshold_days: 30   # previously 45` passes a 45-days check.
   - The 4 cross-task misreadings above are this defect, in recorded artifacts.
2. **Pairing scope.** A `unit` field paired with every same-width line. Headings, blank lines and
   `[section]` lines did not end a mapping, the first unit line claimed the whole run, a `- ` list
   item counted as the same mapping, and a tab counted as one column.
   - `unit: hours … ## Data retention / retention: 48` read "48 hours".
3. **Pairs override a key's own unit.** In `{"unit": "days", "window": 7, "grace_hours": 48,
   "max_claims": 3}`, every number became days.
4. **Digit separators.** `45_000` became `45 000`.
5. **Key heuristics.**
   - `samplesLast30Days: 3` slipped past the number rule.
   - A unit word inside a compound noun was read as the value's unit (`business_hours_start: 9`
     read "9h").
   - Any unit field containing a unit word paired (`unit: Day Surgery`).
6. **Backtracking.** `_KV_UNIT` was cubic on runs of spaces: a 612-character line took 3.5 s.
7. **CRLF.** Lines kept `\r`, and lost their unit reading.
8. **Inline unit text inside a string** (`{"note": "unit: hours", "retries": 3}`) paired, and an
   unknown `--task` raised `StopIteration`.

The reviewer also noted three things about the audit:
- It did not itself assert that views only add matches. The property held in all 9,020 results
  the reviewer checked, and the assertion is now in `flips()`.
- The out-of-sample join fields are empty by construction, because every recorded earlier miss is
  forbidden. The reviewer checked that all 103 keys resolve.
- `_mutate` changes the first hit on the recorded line or the two after it. All 28 hit the
  intended line.

## Version 0.2

`research/benchmarks/checker_v2.py` is now `checker_v2/0.2` (sha256
`d07b335560b21d88a814afb74b3b7777f65af6714574199b6e6a2cea7c9b2b28`). 0.1 is kept byte-identical as
`research/benchmarks/checker_v2_0_1.py`, and a test pins its hash. The fixes, by defect:

1. Rendered lines drop the comment and keep only a trailing comma.
2. A unit pairs only inside a **run**: consecutive key-value lines with identical leading
   whitespace before the key. A blank or other line, a different indent and a new `- ` item end
   it. The run must hold exactly one unit field.
3. The run must hold exactly one numeric field. That field pairs only if its key has no unit word,
   or the same one as the unit's last word (`"days": 7` with `"business_days"`).
4. No underscore between two digits is joined.
5. Keys are split at letter-digit boundaries. A unit word must end the key or come before a
   relation word (`RELATIONS`: after, of, per, from, …). A unit field's value must end in a unit
   word.
6. All regexes are possessive (Python 3.11).
7. Text is split with `splitlines()`.
8. Inline objects use a quote-aware field split with the same one-unit, one-number rule, and an
   unknown `--task` exits with status 2.

`tests/test_checker_v2.py` now has 29 tests (sha256 `e2ceb668…`), including each review case as a
regression test. Run against 0.1 (`orchestrator/state/s35_regress_v01.py`), 6 of the 7 regression
tests fail. The seventh, the long-line test, ran for over 2 minutes before it was stopped.
`tests/test_exp_0030.py` (5 tests) covers the audit helpers and pins the cue review's totals.

**The audit of 0.2:** `python3 -m research.experiments.exp_0030_checker_v2 --out
research/experiments/EXP-0030/audit.json` (sha256 `7544ce9d…`, script `a7242af2…`).
- Every line of the output equals 0.1's except the cross-task one: `foreign exp0024_heldout: 7840
  pairs, v1 pass 472, v2 pass 489, v2 only 17`.
- Design 21/21, 30 required and 4 forbidden flips, the same 22 referent changes, no arm-1 flip,
  references, null, giveaways, 28/28 mutations, and the same 4 out-of-sample flips.
- 0.2 drops 5 cross-task passes: the 4 misreadings, plus one faithful reading that the stricter
  key rule now refuses (`unpaid_days_threshold: 45`).
- The 17 left were each checked by printing the exact matched text next to the foreign check's
  value (`orchestrator/state/s35_foreign_exact.py`). All are faithful:
  - `delay: 30 minutes` from `delay_minutes: 30`;
  - `21 days before expiry`;
  - `45 days after issue`;
  - `30 days after approval`;
  - `days: 30`;
  - a bare `55` from `proposed_55_percent_cap`, against H08:k10's `\b55\b`.
- Classes: `research/experiments/EXP-0030/flip_review.json` (0.2) and `flip_review_v0.1.json`
  (0.1, with the 4 misreadings).

**0.2's audit is not out of sample.** The fixes came from the reviewer's synthetic cases and from
the 4 misreadings in EXP-0024's artifacts. The EXP-0013 to 0017 artifacts had been read by then,
so 0.2's only genuine test is fresh data.

**Blind second reading of 0.2's flips.** A fresh subagent ran for 161 s and used 67,562 tokens,
which the ledger misses.
- **Input:** `research/experiments/EXP-0030/blind_input.json` (sha256 `4d2dd99e…`, built by
  `orchestrator/state/s35_blind_input.py`). It holds one item for each of 0.2's 55 flips: the 30
  required, 4 forbidden, 4 out-of-sample and 17 cross-task. Each item gives the check's patterns,
  the exact matched text, the rendered line and the numbered original lines around it.
- **Not given:** this session's classes. The one flag change was left out.
- **Task:** classify each item strictly from the original lines, being skeptical of the
  rendering.
- **Its classes** (`blind_review.json`, sha256 `25241bcd…`, each with a reason quoting the
  original): 34 `stated_current`, 4 `mention` and 17 `stated`; none `not_stated`,
  `stated_not_current` or `use`.
- **Agreement with this session's classes:** 55 of 55 (`orchestrator/state/s35_blind_compare.py`).
- **Caveat:** both readers are Claude models, so complete agreement may be shared bias. The
  reading also rests on the exact match, which the first reading of 0.1 did not use.

## Limits

- This session (a Claude model) classed every flip. Its first reading missed the 4 misreadings,
  which the independent review found. That is direct evidence that a single reader's classes are
  not enough. For 0.2:
  - this session's classes rest on the exact match and the foreign check's value;
  - a blind second reader agreed on all 55 flips;
  - both readers are Claude models.
- The design set is in-sample, and the out-of-sample flips are few and of one form (4 time zones
  in keys). 0.2 has no out-of-sample test at all.
- The cross-task test only catches misreadings that happen to hit a foreign pattern. It caught
  4 here.

## Files

- `research/benchmarks/checker_v2.py`: the candidate, version 0.2 (hash above).
- `research/benchmarks/checker_v2_0_1.py`: version 0.1, byte-identical, kept to reproduce the first
  audit. Do not use.
- `tests/test_checker_v2.py` (29 tests) and `tests/test_exp_0030.py` (5 tests).
- `research/experiments/exp_0030_checker_v2.py`: the audit (deterministic, stdlib only;
  `--checker` picks the module).
- `research/experiments/EXP-0030/audit_v0.1.json` and `audit.json`: the two audits' outputs.
- `research/experiments/EXP-0030/flip_review_v0.1.json` and `flip_review.json`: every flip
  outside the design set, with its class and a note.
- `research/experiments/EXP-0030/blind_input.json` and `blind_review.json`: the blind second
  reading of 0.2's 55 flips.

## Next

- **To adopt v2 (0.2),** pre-register it as a second scorer for the next experiment on fresh data,
  with v1 as the primary score and control. Review every flip as here, against the exact matched
  text and the check's value, ideally with a blind second reader. The owner decides whether it
  ever replaces v1. It must never rescore EXP-0024.
- **Any further fix is a new version** (0.3) with a new hash and a rerun audit. 0.1 and 0.2 stay as
  they are.
- **A forbidden-use candidate** (mentions pass, uses fail) would address the larger error. It needs
  its own design and mutation tests.
