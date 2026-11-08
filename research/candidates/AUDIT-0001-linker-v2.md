# AUDIT-0001: Linker v2's candidate status (Cycle 05)

**Kind:** correction record (taskbook v3.1 §9; founder decision D-03). Written 2026-11-06 by the
attended Cycle 05 preflight session. It adds the missing pool steps for `linker_v2` and states the
founder's decision. It changes no measurement, threshold, record or result: every source below is
cited at the commit and line it already has.

## Candidate identity

| Field | Value | Source |
|---|---|---|
| Pool id | `linker_v2` (kind `linker`, role `component`, version `linker-v2`) | `research/candidates/pool.json`, entry at lines 118–167 before this correction |
| Code | `tbs/candidates/linker_v2.py`, sha256 `1b2dfc92bc384a11522b5fdcd31921a7b892fcb77973ab26dd47c1ec2f20851d`; compile function `tbs/candidates/packet02_linker_v2.py`, sha256 `91718f184b4b33b3ff85de448a49579e26d98ce2be398a1979c29e5de022f32d` | `research/frozen.json` (linker v2 entries), re-hashed in Cycle 05 and equal |
| Control | linker v1, `tbs/linker.py`, sha256 `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d` | the pool entry's `control` |
| Built and frozen | 2026-11-04T20:21:46Z and 20:23:31Z, runner session 57, commit `fa72285eb9daf05d077dcde660d142aa2b5a3c50` (the only commit touching `linker_v2.py`) | `research/experiments/EXP-0045-linker-v2.md` §2 |
| Reviews | REV-0008 (code review: 11 findings, F1 and F2 high, none fixed in the frozen file); REV-0009 (held-back batch, committed tier, first run 20:51:02Z, `passed`: 38 of 38 valid, correct links 27 against v1's 16, wrong links 5 against 24) | `research/review/records/REV-0008.json`, `REV-0009.json` |
| Last pool step before this record | `preregistered`, 2026-11-04T20:54:25Z (EXP-0044 Amendment 4) | the pool entry's `history` |

## Originally registered criteria (EXP-0044 Q9)

From `research/experiments/EXP-0044/analysis_plan.md` lines 94–106, as amended by the
pre-registration record's Amendment 2 (P1, P3, P13, P19; record line 209: "Where this list and
the plan file differ, this list holds") and restated, unchanged, by Amendment 4 (record lines
262–333). Linker v2 (arm 3S2) is **better** than linker v1 (arm 3S) only if all four hold:

1. arm 3S2's pooled success exceeds arm 3S's by more than `EPS` (1e-9);
2. on no task is arm 3S2's success more than 0.20 below arm 3S's;
3. arm 3S2's packets stay within the size bound fixed in EXP-0045 before linker v2's first
   measurement: pooled rendered characters at most **1.25 times** linker v1's over the same tasks
   and sender workspaces;
4. the packets match **no more** forbidden checks' patterns than arm 3S's (pooled over tasks).

"Otherwise **not better**, with the failing conditions named. A 'better' verdict promotes
nothing: promotion is the owner's (ADR-0006 §2)." A verdict decides with at least 7 tasks (P19).

## Measured outcomes (unchanged)

From the EXP-0044 record line 825 and `research/experiments/EXP-0044/analysis_heldout.json`
(`q9_haiku`), runner session 63, commit `d550233`, run 2026-11-05T01:32:29Z to 01:41:22Z:

| Condition | Measured | Holds |
|---|---|---|
| 1 success | 0.597 against 0.287 (+0.310; bootstrap 95% 0.145 to 0.491) | yes |
| 2 no task worse by more than 0.20 | no task worse (7 compared) | yes |
| 3 size bound | 39,028 against 25,435 rendered characters, ratio **1.534 > 1.25** | **no** |
| 4 forbidden patterns | **26 against 14** | **no** |

`"Q9 better (haiku, decides)": {"value": false, "decided": true}`: **not better**, conditions 3
and 4 failing.

## Historical decision and the records that state it

- EXP-0044, lines 870–871: "Linker v2 is not better by the registered rule. Linker v1 stays the
  release's linker (ADR-0006 §2), and linker v2 stays a candidate. Promotion was the owner's in any
  case."
- `reports/CYCLE_04.md` lines 166–168 and `reports/FINAL_RESEARCH_REPORT.md` lines 346–349 and
  533–535 already noted that no pool step recorded the result: the pool stayed at `preregistered`.

Those records are historical and stay as written.

## The correction

Two steps are appended to `linker_v2`'s pool history (nothing earlier changes):

1. **`scored`**: the registered Q9 verdict above, with EXP-0044's record and analysis as evidence.
   It is the step the entry's own `next` named "once Q9 is decided".
2. **`rejected`**: **REJECTED FOR PROMOTION**, the founder's decision D-03 (taskbook v3.1, recorded
   in `governance/FOUNDER_DECISIONS_C05.md`). In this pool, `rejected` is an end status: no
   further step follows it, and a future linker v3 is a new candidate with new, independently
   specified criteria. The code, its freeze, REV-0008, REV-0009 and EXP-0044's measurements are
   kept; nothing is deleted.

**Current promotion status: SCORED, REJECTED FOR PROMOTION.**

One consequence, recorded rather than hidden: EXP-0044's frozen driver refuses a rejected linker
(`research/experiments/exp_0044.py`, `v2_problems`), so `exp_0044 pins` now reports
`linker_v2: status rejected`. EXP-0044 is never to be rerun, so this is the safe outcome. The
unfrozen test that asserted the driver may still run linker v2
(`tests/test_exp_0044_driver.py::test_linker_v2_may_run_on_this_tree`) is updated to assert the
refusal instead; the frozen driver and analysis, and the `EXP-0044/heldout` harness case (which
reads files, not the pool), are unchanged.

## Other candidates checked

No other status is misrecorded. `render02_values_0_2` is at `scored` with "PROPOSED FOR PROMOTION
(owner approval needed)" in its `next`, which is correct: it is not promoted, and D-02 now says it is
**not approved for promotion**. `render02_compact_0_1` is at `reviewed` (it never had a batch).
`render02_values_0_3` (Cycle 05, EXP-0049) is a new candidate on the branch
`candidate/values-0.3-f1`, not on this branch.
