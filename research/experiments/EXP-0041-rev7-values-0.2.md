# EXP-0041: REV-0007's committed batch on values 0.2, and batch scorer version 3

- Session: runner session 48, Cycle 3, 2026-11-04 (implementation phase, from 12:58Z).
- Candidate: `tbs/candidates/render02_values_0_2.py` (pool `render02_values_0_2`), sha256
  `03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6`, frozen in session 47.
- Batch: `research/review/batches/REV-0007-render02-values-0.2.json`, sha256
  `d1f9edb96570b5ec689c0cae8f03c12d3939cfbe8f344787a8e2e8f90abeb515`, committed in
  `442e3d0ff461eba80c6d014c6e3aeca8c8a28c7b` (session 47's commit); `python3 -m research.review
  check --git` gave `ok: 7 records, 0 problems` at 12:58:22Z with that commit named in
  `research/review/records/REV-0007.json`.
- Scorer used for the result: `research/review/render_batch_v3.py`, sha256
  `7177a25de004b901ced665b4c9a2f7293235f541c6274d4ba478c52056831dea` (version 3, this record).
  Version 2, `research/review/render_batch.py`, sha256
  `80eee7f27ac41e3fe214eb1b92de286f6f4540a330ff57c353f8357b0bf4e2d2`, is unchanged.

## 1. The first run stopped in the scorer, not in the candidate

At 12:58:26Z the session ran the command the handoff gave:

```
python3 -m research.review.render_batch research/review/batches/REV-0007-render02-values-0.2.json \
    --render tbs.candidates.render02_values_0_2:render_values --out research/review/batches/REV-0007-result.json
```

It stopped with a traceback and printed nothing else; no result file was written:

```
  File "/Users/user/Think_Before_Speak/research/review/render_batch.py", line 128, in score_item
    control = packet02.render_markdown(doc, packages)
  File "/Users/user/Think_Before_Speak/tbs/packet02.py", line 705, in render_markdown
    lines += _concept_lines(c, label in chosen, label, text=texts.get(i, _same))
  File "/Users/user/Think_Before_Speak/tbs/packet02.py", line 748, in _concept_lines
    for k, v in c["attributes"].items():
AttributeError: 'str' object has no attribute 'items'
```

Reading: version 2 renders the **control** (`packet02.render_markdown`) on every valid item that
did not fault (line 128), and the control raises on a concept whose `attributes` value is a
string. The candidate had already rendered that item (a candidate exception is caught at line 119
and recorded as a fault, so the run would not reach line 128). The brief's pass rule
(`research/review/briefs/REV-0007.md`, "The pass rule") says the control is "reported apart, not
part of the rule". The batch writer had reported that the control raises on its B44 (attributes a
string) and B45 (attributes null), and believed the scorer renders the control only for misses and
leaks; version 2 renders it on every item.

A counts-only probe (`orchestrator/state/s48_make_count.py`, which prints no text or id) gave, at
13:02:03Z:

```
strings with a lone surrogate: 0
items with a non-object attributes value: 2
```

A side finding for the product, not fixed here: `packet02.load` accepts a concept whose
`attributes` is a string or null, and `render_markdown`, the markdown control, then raises.

## 2. Scorer version 3

`research/review/render_batch_v3.py` is a copy of version 2 with one change in the control's
path. The whole diff (`git diff --no-index -U0 research/review/render_batch.py
research/review/render_batch_v3.py`, 56 lines) changes the docstring and these lines:

```
-    control = packet02.render_markdown(doc, packages)
+    try:
+        control: str | None = packet02.render_markdown(doc, packages)
+    except Exception as e:  # noqa: BLE001 - the control is a diagnostic, not part of the pass rule
+        control = None
+        row["control_error"] = f"{type(e).__name__}: {e}"
     (misses and leaks: "control_has" is None when control is None, else as in version 2)
+               "control_errors": [r["id"] for r in valid if r.get("control_error")]}
+        if r.get("control_error"):
+            print(f"  control error {r['id']}: {r['control_error']}")
```

Misses, leaks, faults, invalid items and the outcome are computed by the same code as in version 2
(`kept(text, k)`, `d in text`, the 1 s limit, and `failed = false_readings or
contract_violations or faults`). `tests/test_render_batch_v3.py` (7 tests, all passing with the 7
tests of version 2 at 13:01:24Z, `Ran 14 tests ... OK`) checks:
- on REV-0005's batch (committed, run in session 47), for values 0.1, values 0.2 and the markdown
  control as the rendering, version 3's result equals version 2's apart from the scorer, the time,
  each row's measured seconds and the empty `control_errors` list;
- on the toy items of `tests/test_render_batch.py`, the rows are equal;
- version 2 raises `AttributeError` on a toy item whose `attributes` is a string; version 3 scores
  the candidate on it, records `control_error`, gives `control_has: null` for its misses and
  leaks, and the outcome still follows the pass rule (passed with no miss or leak, failed with a
  leak);
- the review validator's result checks (`research.review._result_problems`) accept a version 3
  result.

Version 3 was written without opening REV-0007's batch. It is listed in `research/frozen.json`
(kind `evaluator`) before its first run on the batch.

**Limits.** Version 3 was written by the Developer after the batch existed and after one failed
run; version 2 was written before the batch existed. No candidate output on the batch had been
seen when version 3 was frozen (the failed run printed only the traceback). Version 3 is
committed only when session 48 ends, after its first run, so its committed tier is weaker than
version 2's. The diff has not had an independent review.

## 3. Result: values 0.2 passes REV-0007's batch

`python3 -m unittest tests.test_frozen_registry` gave OK, then at 13:02:55Z:

```
python3 -m research.review.render_batch_v3 research/review/batches/REV-0007-render02-values-0.2.json \
    --render tbs.candidates.render02_values_0_2:render_values --out research/review/batches/REV-0007-result.json
passed: 46 of 46 items valid; misses 0 in 0 items, leaks 0 in 0 items, faults 0; invalid none
  control error B44: AttributeError: 'str' object has no attribute 'items'
  control error B45: AttributeError: 'NoneType' object has no attribute 'items'
```

The result file `research/review/batches/REV-0007-result.json` (`scored_at` 13:02:55Z) states the
batch's, the candidate's and version 3's sha256 as above. By the rule REV-0007's brief fixed
before the batch existed, **values 0.2 passes: 46 of 46 items valid, 0 misses of 149 keep texts
(143 with `under`), 0 leaks of 141 drop texts, 0 faults.** The record
(`research/review/records/REV-0007.json`) now holds `first_run_at` 12:58:26Z (the version 2
attempt), `outcome` passed and the result; `python3 -m research.review check --git` gave `ok: 7
records, 0 problems` at 13:04:21Z. The pool step `batch_passed` was added at 13:04:44Z, and
`python3 -m research.pool check` gave `ok: 7 candidates, 0 problems` at 13:04:55Z.

## 4. Cross-check with version 2's own code

`python3 -m research.experiments.exp_0041_rev7 --json research/experiments/EXP-0041/rev7.json`
(13:03:58Z) scores the batch with version 3, then runs version 2's frozen `score_item` on each item
by itself, catching what it raises:

```
v3: passed; 46 of 46 items valid; keep 149, drop 141; misses 0, leaks 0, faults 0; control errors B44, B45
v2 score_item ran on 44 items, rows equal to v3's on 44; raised on B44 (AttributeError), B45 (AttributeError); on those, misses 0 and leaks 0 by v2's kept
batch d1f9edb96570, candidate 03492bb4d79f, scorer v3 7177a25de004, v2 80eee7f27ac4
```

So on the 44 items where the control renders, version 2's own rows (seconds aside) equal version
3's, and on B44 and B45 version 2's `kept` finds no miss and no leak in the candidate's text.
`research/experiments/EXP-0041/rev7.json` holds no times or seconds; the reproduction harness case
`EXP-0041/rev7` matched it at 13:05:33Z (`2 cases: 2 match`, with `EXP-0040/sizes`).
`tests/test_exp_0041_rev7.py` (5 tests) pins the printed lines and the committed file.

**How much the batch tests.** After the result, the Developer opened the batch for the first time
(`orchestrator/state/s48_make_power.py`, 13:04:36Z): 45 of 46 items have keep texts (B03, the empty
packet, has 4 drop texts and none to keep, and renders empty); 45 have drop texts (B25 has 6 keep
texts with `under` and none to drop). The largest items are B31 (item 7's punctuation, control,
format and separator characters in keys: 14 keep, 9 drop) and B30 (reserved words: 10 keep, 6
drop).

## 5. What it means, and what it does not

- Values 0.2 is the first rendering candidate to pass a committed held-back batch (0.1 failed
  REV-0005's on one leak). The pool status is `batch_passed`.
- It is not a proof that 0.2 is sound. REV-0006's ten false readings stand (F1 high: a line
  separator inside a marked key or JSON value forges a line), and REV-0007's writer covered
  U+2028 in values and keys only where the expected text was clear to it. None of REV-0006's
  conditions occurs on EXP-0039's 62 packets (EXP-0040).
- ADR-0005 §6 allows a receiver test only for a version that has passed a committed batch; 0.2
  now has. That test still needs its own pre-registration.
- Side finding: `packet02.load` accepts a concept whose `attributes` is a string or null, and the
  markdown control then raises. That is a product defect in `tbs/packet02.py`, which EXP-0034
  pins by sha256, so it is not fixed here.

## Files

- `research/review/render_batch_v3.py` (frozen), `tests/test_render_batch_v3.py`
- `research/experiments/exp_0041_rev7.py`, `tests/test_exp_0041_rev7.py`,
  `research/experiments/EXP-0041/rev7.json`
- `research/review/batches/REV-0007-result.json`, `research/review/records/REV-0007.json`
- `research/candidates/pool.json` (0.2: `batch_passed`; `preregistered` later in session 48 by
  EXP-0042), `research/frozen.json` (144 entries with scorer version 3; 156 at session 48's end),
  `tests/test_frozen_registry.py` updated, and `research/reproduce/__init__.py` (case
  `EXP-0041/rev7`)
