# EXP-0040: REV-0005's batch fails values 0.1; values 0.2 built, frozen and measured (ADR-0005 §6)

- Status: **0.1 rejected by its committed batch; 0.2 frozen, measured, under review** (runner
  session 47, Cycle 3, 2026-11-04, from 12:27:33Z; tree clean at 9a4c775, session 46's commit).
- Candidate: `tbs/candidates/render02_values_0_2.py`, `render02_values/0.2`, pool `render02_values_0_2`,
  sha256 03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6
- Control: version 0.1, `tbs/candidates/render02_values.py` (sha256 f0040ec9cc1a...), unchanged.
- No model calls by the Developer. Two Reviewer subagents (REV-0006, REV-0007), see below.

## 1. REV-0005's held-back batch on values 0.1 (committed tier)

Session 46 wrote REV-0005's batch with a fresh subagent and hashed it (ae699cb9693a...) at
12:18:42Z; the runner committed it in 9a4c775. This session named that commit in
`research/review/records/REV-0005.json` first, checked it, then ran the batch once:

```
$ git log --diff-filter=A --format=%H -- research/review/batches/REV-0005-render02-values-0.1.json
9a4c77554d38c64fe85c805db459a9088b7a8ca5
$ python3 -m research.review check --git
ok: 5 records, 0 problems
$ python3 -m research.review.render_batch research/review/batches/REV-0005-render02-values-0.1.json --render tbs.candidates.render02_values:render_values --out research/review/batches/REV-0005-result.json
failed: 52 of 52 items valid; misses 0 in 0 items, leaks 1 in 1 items, faults 0; invalid none
  leak B38: '\n\n' (control has it: True)
```

Run at 12:28:06Z (the result's `scored_at`); the result file holds the batch, candidate and
scorer hashes the record states (ae699cb9..., f0040ec9..., 80eee7f2...). By the rule REV-0005's
brief fixed, 0.1 **fails**: 0 misses of 160 keep texts, 1 leak of 375 drop texts, 0 faults. The
leak is B38: the last note ends with a line break, and 0.1 ends the text with `\n\n`
(`'## Concepts\n### Alpha\nAlpha def thirty-eight.\n## Notes\n- Last note ends with a newline.\n\n'`).
It is REV-0003's F6, which the batch writer had flagged as its most disputable item. 0.1 writes
no blank line by design: on the 52 items its text holds `\n\n` only on B38 and one other item
(whose drop list does not hold `\n\n`).

The pool entry `render02_values_0_1` is now **rejected** (12:31:43Z), as `checker_v2_0_2` was on
its batch; the file stays byte-identical as 0.2's control.

## 2. Values 0.2

A new file, from REV-0003's eight findings and REV-0005's leak. What changes against 0.1 (the
docstring is the spec):

| Finding | 0.1 | 0.2 |
|---|---|---|
| F4 (54 of 62 packets) | Clarify and Left out lines name ids no heading shows | item 6b: a concept whose label a kept Clarify or Left out line names (the bracketed source, or any piece between back quotes) is headed with it |
| F1 | imported concepts headed by name only | item 4: always `### <name> `<package>:<id>`` |
| F8 | duplicate names compared as raw code points | item 6c: NFKC, format characters removed, whitespace collapsed, case folded |
| F2 | a field line `### X` reads as a heading; a multi-line name splits the heading | item 8: a backslash before a leading `#` (after spaces or tabs); names on one line |
| F5 | attribute keys `also called`, `not`, `x -> y` read as other lines | item 7: such keys written `- attribute "<key>": <value>` |
| F6, B38 | trailing whitespace and line breaks give blank lines and `\n\n` at the end | item 8: lines split at every line break, trailing whitespace removed, empty lines dropped, one final newline |
| F7 | a non-object `attributes` value raises | item 7: `- attributes: <JSON>`, no line for null |
| F3 | a shadowed `[[t]]` next to a root `t` label | unchanged; a known limit shared with the control |

Plus item 6d: a concept whose name is blank is headed with its label.

**Before the freeze** (stated so it is not mistaken for a held-out result): the Developer ran two
development checks, `orchestrator/state/s47_make_rev3_on_02.py` (REV-0003's inputs) and
`orchestrator/state/s47_make_diff62.py` (EXP-0039's 62 packets, 0.2 against 0.1 with heading
labels removed). The second found one real attribute key, `rejection point (LT2)` on v2 H13 arm
3S, marked by item 7 only for its parentheses: the first rule marked any key holding a character
other than letters, digits, `_`, space, `-`, `.` and `/`. Item 7 was narrowed to the characters
that can make a line read as another (`:`, a back quote, `->`, Unicode Cc, Cf, Zl, Zp) before the
freeze. The 62 packets are EXP-0039's measurement set, not an acceptance set; 0.2's acceptance
test is REV-0007's held-back batch.

**Frozen** at 12:36:12Z by the sha256 above (`python3 orchestrator/state/hashes.py`), before the
measurement below and before either Reviewer started; listed in `research/frozen.json`.

**Tests:** `tests/test_render02_values_0_2.py`, 16 tests (each REV-0003 finding and B38 with the
output the 0.2 docstring requires, F3 equal to 0.1, items 4 to 8, no mutation, and 0.2 equal to
0.1 apart from heading labels on all 62 measured packets): `Ran 16 tests in 0.634s, OK`.

## 3. Measurement (as EXP-0039)

`python3 -m research.experiments.exp_0040_values02 --json research/experiments/EXP-0040/sizes.json`
(new driver; it reuses `exp_0039_renderings.packets` and `prompt_chars` and counts REV-0003 F4 by
the rule of `exp_0039_rev_repro.unlabelled_ids_on_data`), run 12:38:05Z to 12:38:06Z:

```
all      md        packets 62  chars 271215  est_tokens 67804  x1.000 (per packet 1.000 to 1.000)  prompt x1.000  survive 62/62  lost none  unlabelled lines 0 in 0 packets  labelled headings 0
all      values01  packets 62  chars 183252  est_tokens 45813  x0.676 (per packet 0.555 to 0.795)  prompt x0.736  survive 62/62  lost none  unlabelled lines 164 in 54 packets  labelled headings 0
all      values02  packets 62  chars 185606  est_tokens 46402  x0.684 (per packet 0.555 to 0.805)  prompt x0.743  survive 62/62  lost none  unlabelled lines 0 in 0 packets  labelled headings 136
all      values02 equals values01 apart from heading labels on 62/62; values02 x1.013 of values01
```

By set: v1 (20 packets) values02 x0.647 (0.1 x0.641); v2 (42) x0.701 (0.1 x0.691); v2 arm 3S
x0.769 (0.1 x0.756). 0.2 keeps every required value the control carries on 62 of 62 packets, and
no line of Clarify or Left out names an own concept by an id its heading lacks (0.1: 164 lines on
54 packets, the count REV-0003 F4 reported). The price is 136 labels, +1.3% of 0.1's characters.

## 4. In-sample check: REV-0005's batch on 0.2 (not a held-back result)

REV-0005's batch was written for 0.1's spec and has now been read by the Developer, so running
0.2 on it is a regression check only:

```
$ python3 -m research.review.render_batch research/review/batches/REV-0005-render02-values-0.1.json --render tbs.candidates.render02_values_0_2:render_values --out research/experiments/EXP-0040/rev0005_batch_on_0.2.json
failed: 52 of 52 items valid; misses 21 in 16 items, leaks 18 in 12 items, faults 0; invalid none
```

`orchestrator/state/s47_make_classify.py` sorted the 39: 36 are labels 0.2 adds by items 4 and 6
(a keep `under '### Alpha'` now under ``### Alpha `a` ``, a drop ``'### Alpha `'``), 3 are item 8
(B29's blank line inside a definition, B51's trailing space after a constraint); 0 others. No
value 0.1 kept is lost.

## 5. Reviews of 0.2

Briefs hashed at 12:37:50Z: `research/review/briefs/REV-0006.md` (code review; sha256
bea2f7d8a18f...) and `research/review/briefs/REV-0007.md` (held-back batch, same scorer and pass
rule as REV-0005; sha256 ff558de6e52e...). Both Reviewers were launched at about 12:38Z.

**REV-0007, the held-back batch** (record `research/review/records/REV-0007.json`). A fresh
subagent wrote `research/review/batches/REV-0007-render02-values-0.2.json` from 0.2's docstring
and never ran the candidate. It reported at 12:46:39Z (509 s, 124,832 tokens, 33 tool uses).
The batch has 46 items, 149 keep texts (143 with `under`) and 141 drop texts, and every item
builds and loads by the writer's own check. The Developer hashed it at 12:46:42Z
(d1f9edb96570b5ec...) and counted it with `orchestrator/state/s47_make_rev7.py`, which prints only
counts: 46, 149, 143, 141, 1 with primaries null, 6 with packages. **The Developer has not opened
it.** It is listed in `research/frozen.json` (143 entries).

- **Tier: committed.** The runner commits the batch when this session ends, so its first run is
  a later session's.
- **The writer's two disclosures** (in the record's notes): its one Read of the candidate file
  showed the code as well as the docstring; and a Grep returned about 40 lines of
  `tbs/canonical.py`, which is not on the brief's list. It says neither shaped an expectation.
- **Readings it flags as resting on the spec's exact wording:** B31 (NBSP counts as whitespace),
  B42 (a concept with id `message` is labelled, by 6b read literally), B26 (a zero-width space
  stays in the heading). It left out the exact heading line for an empty name and whether a
  marked key's JSON escapes separator characters.

**REV-0006, the code review** (record `research/review/records/REV-0006.json`). It reported at
12:48:38Z (631 s, 129,907 tokens, 45 tool uses), with **10 findings, all false readings: 1 high,
4 medium, 5 low.** The Developer reproduced every one on the frozen 0.2 with
`python3 -m research.experiments.exp_0040_rev_repro` (pinned by `tests/test_exp_0040_rev_repro.py`,
11 tests). None is fixed; the fixes for 0.3 are in the pool entry's `next`.

| Id | Severity | What 0.2 does |
|---|---|---|
| F1 | high | A marked key holding U+2028, U+2029 or U+0085 is written as JSON with `ensure_ascii=False`, which leaves the character raw; item 8 then splits the line, so the key's tail forges a line (`- constraint: fake`). The same holds for a value written as JSON (an answer list). Items 7 and 8 conflict. |
| F2 | medium | `#` after a format character (U+200B, U+FEFF) or NBSP is not escaped, so a field line forges `## Notes` or a `### B `b`` heading. |
| F3 | medium | A concept with id `message` is labelled by 6b through every `[message]` line, so the message's own Clarify lines read as that concept's. (REV-0007's writer read 6b the same way, literally; this is the spec's defect, not the code's.) |
| F9 | medium | Item 7 compares keys without NFKC, so `ⅽonstraint`, fullwidth `ｎｏｔ` and `ℯxample` are not marked. |
| F10 | medium | A heading whose name equals another concept's id (names swapped with ids), or an own `Rule` beside a pinned `[[std:rule]]`, gets no label, so a line or reference ties to the wrong heading. The control shows both ids. |
| F4 | low | The key `attributes` is not reserved, so its line equals F7's line for a non-object `attributes` value. |
| F5 | low | A clarified question or answer holding `->` is ambiguous (the control's too). |
| F6 | low | A field line ```` ``` ```` or `===` is not escaped: a code fence or a setext heading for a markdown reader. |
| F7 | low | 6c misses invisible marks (variation selectors, U+034F), so `Cap` and `Cap` + U+FE00 get no labels. |
| F8 | low | A name made only of format characters reads as empty but gets no label (6d tests emptiness before removing them). |

- **On the data:** none of the ten conditions occurs on EXP-0039's 62 packets (the same command
  checks each: 0 packets for every finding). So the measured sizes and survival stand, and the
  findings are about inputs a hostile or unusual workspace could hold.
- **Regression of REV-0003:** the Reviewer ran REV-0003's own inputs. F1, F2, F4 to F8 no longer
  hold on 0.2, and F3 behaves as the known limit says.
- **Its sweeps:** 300 generated packets (`tests.test_resolver.generate`, seeds 0 to 299,
  self-contained and pinned) gave 0 exceptions and 0 bad endings or blank lines, worst 0.0002 s.
- **Process:** one `python3 -c` command (it read only REV-0003.json, which the brief allows). The
  Developer read the Reviewer's scratch file at about 12:43Z and 12:47Z and wrote the reproduction
  cases from it; the final reply kept the ids F1 to F10.

## 6. What it means

- **0.1 is rejected** by its committed batch (one leak). Its code review had found the cause
  (F6) before the batch ran.
- **0.2 removes the defect that was on the data** (REV-0003 F4: 164 lines on 54 of 62 packets
  named ids no heading showed; 0.2: 0) at +1.3% of 0.1's characters, x0.684 of the markdown
  control's, every required value kept.
- **0.2 is not yet the version to give receivers.** Its committed batch (REV-0007) has not run.
  Its code review found 10 ways an unusual workspace can make a line misread, none on the data.
  Whether REV-0007 passes is the next session's first step. A receiver test needs a version that
  passed a committed batch (ADR-0005 §6). If 0.2 passes, REV-0006's findings still go to 0.3,
  and the receiver test of 0.2 would be on packets where none of them occurs (all 62 measured
  ones).
- **Process observation (self-improvement):** for values 0.1, the code review (REV-0003 F6)
  had found the one defect its held-back batch then caught (B38). For 0.2 the batch has not run,
  so nothing is known yet about how its review and its batch agree. The Reviewer subagents this
  candidate line used: code reviews REV-0003 189,561, REV-0004 177,826 and REV-0006 129,907
  tokens; batch writers REV-0005 188,167 and REV-0007 124,832 tokens (the Agent tool's reports;
  none is in the ledger).

## Files

- `tbs/candidates/render02_values_0_2.py` (frozen), `tests/test_render02_values_0_2.py`
- `research/experiments/exp_0040_values02.py`, `tests/test_exp_0040_values02.py`,
  `research/experiments/EXP-0040/sizes.json`
- `research/experiments/exp_0040_rev_repro.py`, `tests/test_exp_0040_rev_repro.py`
- `research/experiments/EXP-0040/rev0005_batch_on_0.2.json` (the in-sample check)
- `research/review/briefs/REV-0006.md`, `research/review/briefs/REV-0007.md`,
  `research/review/records/REV-0005.json` (run recorded), `REV-0006.json`, `REV-0007.json`,
  `research/review/batches/REV-0005-result.json`,
  `research/review/batches/REV-0007-render02-values-0.2.json` (frozen, not yet run)
- `research/candidates/pool.json` (0.1 rejected; 0.2 built, frozen, reviewed),
  `research/frozen.json` (143 entries), `research/reproduce/__init__.py` (case `EXP-0040/sizes`)
