# EXP-0001: Elicitor v1 rule changes vs frozen v0 control

- Date: 2026-11-03 (interactive bootstrap session)
- Reproduce: `python3 -m research.experiments.exp_0001_compare` (raw output: `EXP-0001-results.json`)
- Control: `tbs/controls/elicitation_v0.py` (frozen before the change)
- Candidate: `tbs/elicitation.py` at the commit that adds this record

## Change

1. Treat widely known formats, units and standards (CSV, PDF, UTC, USD, GB, MiB ...) as known acronyms.
2. In the opening sentence, flag a pronoun among the first three words as a dangling reference (was: first word only).
3. Flag phrases that assume shared history ("the same", "as before", "last time", "as discussed").

## Results (measured)

| Set | Version | P | R | F1 | Readiness acc. |
|---|---|---|---|---|---|
| dev (32 items) | v0 control | 0.808 | 0.840 | 0.824 | 0.750 |
| dev (32 items) | v1 | 0.958 | 0.920 | 0.939 | 0.938 |
| holdout (16 items) | v0 control | 0.846 | 0.786 | 0.815 | 0.750 |
| holdout (16 items) | v1 | 1.000 | 0.929 | 0.963 | 0.938 |

Remaining v1 errors: dev e17 misses "the team" (an unnamed group), dev e27 misses "improve" (no success criterion), dev e30 also reports "last time" (an extra span the gold set does not list), holdout h11 misses "personal".

## Interpretation

Status: **supported on author-written data, not independently verified.**

- The rules were tuned on the dev set, so the dev gain is expected and is not evidence.
- The holdout set was written after the change, without running the elicitor on it first, but by the same agent that wrote the rules. Phrases like "as discussed" were in the new rule list when the holdout was written, so the holdout is biased toward the change.
- 16 holdout items is too small to separate a 0.15 F1 gain from noise with confidence.
- Next: an independently labelled set (separate reviewer session, labels written before seeing elicitor output), pinned as protected data by a human.

Adopted as the working elicitor because it did not regress on either set and the changes are general (known units, shared-history phrases), not item-specific. v0 stays as the control.
