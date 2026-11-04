# Fact-check of EXP-0034's written results (session 44), against the files

Checked from 10:45Z to about 10:53Z. No model call was made, and no file was edited except my scratch
files `orchestrator/state/s44_fc_{dump,struct,main,more,repro}.py` and their `.txt` outputs.

## Findings

**W1. Wrong.** Preregistration, "The analysis" > "What this means", the Q1 bullet:
"Pooled +0.012, and no task worse, on both receivers."
- **The files:** `analysis_heldout.json` `q1_sonnet.pooled_diff` is 0.0. Its `per_task_diff` has
  H11 −0.083333, H14 −0.071429 and H17 −0.05, so arm 3 is below arm 2 on three tasks for sonnet.
  The +0.012 and the "no task worse" hold only for haiku (`q1_haiku`). The same record's Q1s
  bullet states sonnet correctly (0.0, worst task H11 −0.083).
- **How:** I read `q1_haiku` and `q1_sonnet` in `s44_fc_dump.txt`; `s44_summary.txt` lines 7 and 16 agree.

**W2. Wrong.** Preregistration, "What this means": "the receivers pass 100% of what arm 3S carries."
- **The files:** `carried_haiku["3S"].passed.carried` is [62, 62], but `carried_sonnet["3S"].passed.carried`
  is [61, 62], which is 98.4%. Only haiku is at 100%. The record's own "Reported" bullet says
  "sonnet passes 61 of 62".
- **How:** `analysis_heldout.json` (`s44_fc_dump.txt`).

**W3. Wrong.** `reports/CYCLE_03.md`, "Runner session 44" > "What it shows": "The receivers pass all
of what they carry (62/62)".
- **The files:** sonnet passes 61 of 62 (`carried_sonnet["3S"]`). The claim is right for haiku only.
- **How:** same as W2.

**W4. Misleading.** Arm 3S's receivers are said to flag the values they lack rather than invent
them, in three places:
- CYCLE_03, "What it shows": "and flag rather than invent the rest";
- the preregistration's "Reported, not deciding": "So the receivers report the missing values
  rather than invent them";
- the preregistration's "What this means": "The receivers then fail those values honestly, by
  flagging them".

**The files:** `by_arm["haiku 3S"].defined` is correct 0.233, flagged 0.583, omitted 0.05 and wrong
0.133. `by_arm["sonnet 3S"].defined` is correct 0.2, flagged 0.667 and wrong 0.133. So on each
receiver, 16 of the 120 defined-referent outcomes give a wrong value, and haiku omits 6 more.
Flagging is the most common outcome, but it is not the only one.

**How:** `analysis_heldout.json` `by_arm` (`s44_fc_dump.txt`).

**W5. Misleading.** Preregistration, "What this means": "It leaks superseded values more often than
the closure: 64 against 33 of 144 on haiku."
- **The files:** the counts are right: 144 − 80 = 64 and 144 − 111 = 33. But the 144 forbidden
  results per arm are not all superseded values. `heldout.json` has 72 forbidden checks, 36 tagged
  `superseded` and 36 `distractor`, and each runs twice. Of haiku arm 5's 64 leaks, 38 are
  superseded and 26 are distractors. Of arm 3's 33, 19 are superseded and 14 are distractors. The
  "Reported" section and CYCLE_03 describe them correctly, as "superseded or distractor".
- **How:** `s44_fc_more.py` counts the failed forbidden checks in the held-out chunks, grouped by
  their `heldout.json` tags.

**W6. Wrong (minor).** Preregistration, "Reported, not deciding", dollars per job: "Sonnet is about 7
to 13 times that."
- **The files:** sonnet's `usd_mean` over haiku's, by arm: arm 2 6.7, arm 3 12.9, arm 3S 13.6,
  arm 5 13.3, arm 3L 12.1 and arm 1 13.5. The upper end is about 14, not 13.
- **How:** `by_arm` `usd_mean` in `analysis_heldout.json`.

**W7. Misleading (minor).** CYCLE_03, "What it shows": "All 12 are correct values, in nested JSON
keys that checker v1 misses: `"hold": {"duration_minutes": 10}` and
`"sweeper": {"interval_seconds": 45}`".
- **The files:** two of the six k1 flips write `"hold": {"duration_seconds": 600`. These are
  H13.3.G0.haiku.r1 and H13.3L.G0.haiku.r0. The two forms named cover 10 of the 12. The
  preregistration lists all three forms correctly.
- **How:** `s44_fc_main.py` prints the line under each `"hold"` and `"sweeper"` key in the
  flipped rows' raw text.

**W8. Unsupported (no data file holds them).** These session-process numbers come from tool reports
or the session log, not from the listed files:
- the labeller's "474.5 s, 5 tool uses and 140,473 subagent tokens";
- the Reviewers' 140,865, 122,761 and 99,476 tokens. Their sum, 363,102, is right, and both
  documents give the same figures;
- the phase clock times: gold 10:07:10Z to 10:08:28Z, receivers 10:18:52Z to 10:28:21Z, and
  elicitors 10:28:21Z to 10:31:06Z and 10:31:06Z to 10:31:25Z. The chunk files have no timestamps;
- the labeller's reply text ("7 for each of H11 to H21, and 6 for H22"). It is consistent with
  `labels.json`.

## Checked and right

- **The gold run:**
  - 24 calls, 12 rows per chunk, 0 errors, skipped, interrupted or missing.
  - Every call reported the model it was given; CLI 2.1.317.
  - USD 1.015928 + 0.46247 = 1.478398, and the running total after gold is 5.401647.
  - 83 required checks, 82 confirmed, 1 suspect.
- **The gold verdict:**
  - The view lists 1 suspect check on 1 task.
  - H17:req-kill-window: the item, the `direct` tag, referent r3, the evidence and all 5 patterns
    match `heldout.json`.
  - The reference has `"window_minutes": 15`.
  - Opus writes `"window": "rolling_15_minutes"` beside `"threshold_percent": 0.8`, and sonnet the
    same beside `"threshold_percent_above": 0.8`.
  - Rerun of the patterns: the gold line matches none, the reference line matches pattern 2 and
    the prose matches pattern 1.
  - `gold_verdicts.json` is as stated.
- **The held-out receivers:**
  - 12 chunks in the stated order, 24 rows each, 288 in all.
  - 288 calls, no rerun, 0 errors, 0 missing, 0 skipped, 0 interrupted.
  - Every model was as given.
  - All 12 per-chunk USD figures are right; the sums 0.252284, 2.828089 and 3.080373 are right,
    and the running total is 8.48202.
- **The elicitors:**
  - Held-out: 24 rows (12 haiku, 12 opus), 24 asks, 0 errors, 57,582 input and 20,872 output
    tokens, USD 0.37081.
  - Dev: 4 rows, 4 asks, 0 errors, USD 0.055911.
- **`spend.json`:**
  - The five phase sums are right (0.765296, 3.157953, 1.478398, 3.080373 and 0.426721), and the
    total is 8.908741.
  - Session 44's calls come to 4.985492.
  - The plan's USD 7.8 is in Amendment 2.
- **Run files:**
  - All 18 sha256 values match, and every file is under 182 KB (the largest is 181,484 bytes).
  - `labels.json` matches (sha 4f023b64…, 21,277 bytes), as do `labeller_brief.md` (02a0e23d…)
    and `labeller_view.json` (9775b991…).
- **Frozen registry and call costs:**
  - `research/frozen.json` has 137 entries, and `research.frozen check` gives ok with 0 problems.
    This agrees with 79 entries at HEAD, +34 +3 = 116, +18 = 134, +3 = 137.
  - `call_costs`: EXP-0034 has 393 calls, 1,176,160 input and 790,315 output tokens, USD 8.91, and
    the audit is clean.
- **The labels check:** 83 labels, 0 issues, 83 of 83 matched (60 defined, 23 gaps), 7 per task
  and 6 for H22.
- **The analysis:**
  - Both outputs reproduce byte-identically (rerun at about 10:51Z), and their sha256 values match.
  - The account is as stated: final, nothing pending, 0 skipped, 0 mismatches, `models_apart`
    empty, `referents_left_out` empty, pins empty, 288 rows.
  - S 11,913.2; S$ 0.1767; W$ 0.0864.
- **The Q1, Q5 and Q6 table and bullets:**
  - All the success rates, differences, worst tasks, ratios (0.5309 and net 0.422), the cost
    sums (3,883.7 against 2,491.1), M* (none, USD 1,965 and USD 3), the bootstrap intervals and
    the verdicts are right.
  - Q1s is right on both readings.
  - Sonnet's Q5 and Q6 are right.
  - The plan quotes are in `analysis_plan.md` lines 199 to 206, including EXP-0024's 0.482.
  - The 10,000 resamples and seed 34 are in plan line 213.
- **Q4:** the table, the decision arithmetic (0.405 and 0.95; 0.661), the linker detail
  (41/60, 15/23, 13, 10), and no rows left out or unplaced.
- **The reported table:** all required rates and input tokens are right. Haiku 3L's 2,534 is
  2534.5 in the file, a rounding choice. The forbidden counts reproduce exactly from the chunks'
  stored checks: haiku 107, 111, 119, 80, 107, 144; sonnet 118, 116, 114, 93, 116, 144.
- **Carried values and sizes:**
  - The carried split table is right; the 12 values arms 2 and 3 do not carry are 1 per task,
    which equals each task's 1 derived check.
  - Arm 3S carries 31 values, against 70 and 80.
  - H12's 3S packet has 0 concepts and carries 0 values (`material_heldout.json`).
  - B runs from 577 to 975, 3S packets from 206 (H12) to 1,527 (H11) words, and arm 5 from 617 to
    922.
- **Formats, flags and flips:** the formats and the by-format passes are right; the lenient flags
  are 2, 1 and 8, markdown only, with none on sonnet. The flip counts (3, 3, 0, 2, 4, 0) are on
  H13, k1 and k11, and their raw forms are as the preregistration states. 161, 163 and 163 of 164
  with flips counted are right. The dollars per job for haiku are right.
- **The CYCLE_03 tables and counts:** all the numbers in the results table are right. So are the
  reviewers' severities (R1 and R2 high, X1 and X6 high, G1 and G2 low), the 56 calls and 22 files
  in `driver_review4.md`, and the 137 entries.

**Not rechecked:** the 980-test suite and the gates run; EXP-0024's "55 of 55"; the module version
numbers (but the frozen check passes, and the outputs reproduce).
