# EXP-0042: values 0.2 to receivers (ADR-0005 §6's receiver add-on), pre-registration

- Status: **registered, not run.** No EXP-0042 model call has been made. Written by runner
  session 48 (Cycle 3, 2026-11-04) from 13:12Z, in the implementation phase, for a run in the
  testing_verification phase by a later session, after the runner commits this record.
- Candidate: values 0.2, `tbs/candidates/render02_values_0_2.py`, sha256
  `03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6` (frozen in session 47).
  Its pool entry `render02_values_0_2` became `batch_passed` at 13:04:44Z, when REV-0007's
  committed batch passed (EXP-0041), and `preregistered` at 13:33:05Z, by this record.
- Driver: `research/experiments/exp_0042.py`; its sha256 at the freeze is in section 9.
- Plan: ADR-0005 §6 ("A receiver test follows only for the smallest rendering that keeps every
  required value. It is pre-registered as an extra arm in §5, or as a small add-on.") and session
  47's handoff (v2 held-out tasks, values material in arms 3 and 3S with a concurrent markdown
  control, haiku and sonnet as receivers, checker v1 primary, a USD cap, and a statement that
  none of REV-0006's conditions occurs on these packets).

## 1. Question

Values 0.2 renders a 0.2 packet with its values only (definitions, constraints, examples,
attributes, notes), without the markdown control's metadata. EXP-0040 measured it at x0.684 of
the control's characters on 62 packets, with every required value kept on 62 of 62. Form has
shown no effect at matched length (H-0001, EXP-0024 Q2), so the open question is whether the
smaller text costs the receiver anything. **Do receivers succeed as well with the values
rendering as with the markdown rendering of the same packet, while reading fewer input tokens?**

## 2. Tasks, arms, receivers

- **Tasks:** cross_context_v2's 12 held-out tasks, `research/benchmarks/cross_context_v2/heldout.json`
  (sha256 `119fd857e9c5...`, EXP-0034's frozen file; the driver refuses if it differs). G0 only.
- **Arms** (EXP-0034's receiver prompts, `exp_0034.build_prompt`; the system prompt is EXP-0024's
  G0 prompt):
  - `3`: the author's closure (`exp_0024_runs.packet_for(task, "3")`), markdown
    (`packet02.render_markdown`). EXP-0034's arm 3, run again as the concurrent control.
  - `3V`: the same packet rendered by values 0.2, in arm 3's slot of the prompt.
  - `3S`: EXP-0034's accepted sender-built workspace (rebuilt from its stored reply and checked
    against its recorded sha256), compiled by `exp_0034.packet_3s` (linker v1 and the closure),
    markdown. EXP-0034's arm 3S, run again as the concurrent control.
  - `3SV`: the same packet as `3S` rendered by values 0.2, in arm 3S's slot.
  - A values arm and its control differ only in the material text. `tests/test_exp_0042.py`
    checks that the control prompts are byte-identical to EXP-0034's for the same key.
- **Receivers:** `claude-haiku-5-5` (primary), then `claude-sonnet-5-5`, by full id; a reply that
  reports another model is rerun once (EXP-0034's `ModelCheck`).
- **Repeats:** 2 per task and arm: 12 tasks x 4 arms x 2 repeats = 96 jobs per receiver, 192 in
  all.
- **Order:** one chunk per receiver, haiku first. Within a chunk the jobs go task by task, repeat
  by repeat, in the arm order 3, 3V, 3S, 3SV (up to 8 calls at once), so each values arm runs
  beside its control.

## 3. Scoring

- **Checker v1** (`research/benchmarks/cross_context.py` and `work_order.check_artifact`, via
  `exp_0024_runs.score`) scores each row when its chunk is written.
- **Counted checks:** EXP-0034's gold account (`exp_0034.gold_account` over EXP-0034's gold rows
  and `gold_verdicts.json`), with the dropped checks removed from every score
  (`exp_0024_report.rescore`), as EXP-0034's report does. A row whose stored checks differ from
  a fresh scoring of its text makes the analysis not final.
- **Success:** micro-pooled required-check pass rate (`exp_0034_analysis.compare`); a row with
  missing material counts as every counted check failed; a row with a CLI error after the retry
  is left out of success and tokens, and its dollars count. So is a row whose reply reports a
  model other than its job's (after `ModelCheck`'s one rerun); such rows are counted
  (`model_mismatch`).
- **Tokens:** the mean `input_tokens` the CLI reports per successful call (it includes cache
  creation and cache reads), over the same rows.

## 4. Decision rules (fixed here; `exp_0042.question`)

For each receiver, a values arm against its control:
- **pooled:** success(values) - success(control) >= -0.05;
- **every task:** on every task with counted checks in both arms, the difference >= -0.20;
- **tokens:** mean input tokens (values) / mean input tokens (control) <= 0.90;
- **yes** when all three hold. The answer **decides** only with at least 10 tasks with counted
  checks (EXP-0034's `MIN_TASKS`); with fewer it is indicative.
- The analysis is **final** only when both chunks exist, were written by the frozen driver for
  EXP-0042 and hold exactly the registered jobs, with no stray file beside them; no job was
  stopped by the cost cap (before its first call or before its retry); no stored row differs
  from a fresh scoring; no row's reply reports another model; and every input refusal check of
  section 7 still passes at analysis time (review F11). A result that is not final decides
  nothing.

Questions:
- **Q7 (primary), haiku:** arm 3V against arm 3. **Q7s:** the same with sonnet.
- **Q8, haiku:** arm 3SV against arm 3S. **Q8s:** the same with sonnet.

Reported apart, deciding nothing: the paired-only comparisons (tasks where neither arm is
missing), each concurrent control against EXP-0034's own run of that arm (drift), errors, models
reported, seconds and dollars.

**What the answers mean.**
- After the run the pool step `scored` is added to `render02_values_0_2` whatever the answers,
  with them in its note.
- Values 0.2 is proposed for promotion (the rendering that receivers get; the owner's approval
  is needed) **only if Q7 and Q7s are both yes and both decide, in a final analysis.** Otherwise
  it is not, whatever Q8 says, and the record says which condition failed for which receiver: for
  the pooled or per-task condition, which tasks and checks were lost; for the token condition, the
  measured ratio against the deterministic one in section 5.
- Q8 tells whether the result carries over to the sender-built workspace (TBS's intended use). It
  is reported with the same rule, and it does not change the promotion proposal.

## 5. Deterministic prediction (no model call)

`python3 -m research.experiments.exp_0042 sizes` at 13:10:21Z (prompt and material characters
summed over the 12 tasks):

| | material | prompt |
|---|---|---|
| arm 3 | 54,323 | 66,486 |
| arm 3V | 35,581 | 47,744 |
| arm 3S | 55,233 | 67,396 |
| arm 3SV | 41,951 | 54,114 |

- 3V over 3: prompt x0.7181 (per task 0.6866 to 0.7415), material x0.655.
- 3SV over 3S: prompt x0.8029 (per task 0.7509 to 0.8294), material x0.7595.

The token bar (0.90) is above both prompt ratios, because tokens per character differ between
the two renderings and the system prompt adds the same tokens to both arms. The code Reviewer's
fit to EXP-0034's rows (input tokens = 640 + 0.356 x prompt characters; review F8,
`EXP-0042/driver_review.md`) predicts token ratios of about **0.79 for 3V/3 and 0.85 for
3SV/3S**. So Q8's token condition has the smaller margin under the bar.

## 6. REV-0006's conditions and the measured packets

REV-0006 found ten false readings in values 0.2 (F1 high: a line separator inside a marked key
or a JSON value forges a line). Before any call, the driver's `check` refuses unless:
- each task's markdown and values material (arms 3 and 3S of the 12 tasks) has the sha256 that
  EXP-0040's committed measurement (`research/experiments/EXP-0040/sizes.json`, pinned) stored
  for that packet, and that measurement kept every required value (`measured_problems`; in
  version 1 this check rebuilt EXP-0039's packets instead, review F3), and
- `exp_0040_rev_repro.on_data()` finds none of the ten conditions on EXP-0039's 62 packets, which
  are the packets EXP-0040 measured.

`python3 -m research.experiments.exp_0042 check` printed `ok: 0 problems` at 13:10:21Z (version
1), 13:22:48Z (version 2), 13:28:46Z (version 3) and 13:32:42Z (version 4, frozen). So **none of
REV-0006's conditions occurs on the packets of this experiment.**

## 7. Cost cap and refusals

- **Cap: USD 5.0** for every call of EXP-0042, in its own `research/experiments/EXP-0042/runs/spend.json`
  (written with `cap_usd` 5.0 before the first call). No call starts once the recorded total
  reaches it; a job the cap stops is listed as skipped and makes the analysis not final.
  Expected spend, from EXP-0034's held-out arms 3 and 3S (USD 0.037 and 0.035 per haiku chunk of
  24 jobs; 0.483 and 0.475 per sonnet chunk): about USD 2.1 for the four arms.
- **Refusals before any call:**
  - a pinned file differs (by sha256 in the driver's `PINNED`): EXP-0034's pins, the candidate,
    `exp_0034.py`, `exp_0034_analysis.py`, `exp_0024.py`, `exp_0024_runs.py`,
    `exp_0024_report.py`, checker v1 (`cross_context.py` and `work_order.py`),
    `exp_0039_renderings.py`, `exp_0040_rev_repro.py` and EXP-0040's `sizes.json`;
  - EXP-0034's 39 run files that the driver reads (gold rows and verdicts, held-out senders,
    writers and receiver chunks) differ from their registered digest (`E34_INPUTS_SHA256`
    `b336108b7baf9a979476373fa02dfcab522c9b96b228bc9d517f8f4a7788b66c`), or EXP-0034's `gold/`
    and `heldout/` folders, which the reused loaders read by glob, hold other files (review F9);
  - the held-out task file differs, or a sender workspace differs from its recorded sha256;
  - a material differs from EXP-0040's stored sha256, or a REV-0006 condition occurs (section 6);
  - the output folder holds a chunk written by another driver version or experiment, chunks
    without a spend file, or a spend file with another cap or with less than the chunks' dollars.
- Calls go through `claude -p` (`exp_0024_runs.make_cli_call`, which refuses to run with
  `ANTHROPIC_API_KEY` set), so no paid API credential is used.

## 8. Procedure for the run

1. `python3 -m research.experiments.exp_0042 check` (expect `ok: 0 problems`).
2. `python3 -m research.experiments.exp_0042 run`, in the background. Expect under 10 minutes:
   in session 44, EXP-0034's 288 held-out receiver jobs and two elicitor phases ran in about 9.5
   minutes together. The session keeps working, or keeps a background timer under 10 minutes
   running, so the run is not stopped by the 10-minute background ceiling.
3. `python3 -m research.experiments.exp_0042 analyse --json research/experiments/EXP-0042/analysis.json`.
4. Record the commands and outputs in a results section of this record (or a new record that
   cites it), with the driver's and the CLI's versions from the chunk files.
5. A killed run is resumed by running step 2 again: a written chunk is never run again, and a
   killed chunk's journal is filed with its dollars before the chunk runs again in full.
6. Nothing is rerun to change a result. Only a run that is not final may be continued, and only
   by step 5.
7. The driver is frozen (section 9) and is not edited after the freeze. Its chunks carry its
   sha256, so an edited driver refuses to reuse them and its analysis is never final (review
   F10). A defect found after the run is recorded, or answered by a new driver file and a new
   run under a new registration.

## 9. Freeze

- **Driver, version 4: `research/experiments/exp_0042.py`, sha256
  `16f0b59d0265fa1d7b320cec2e53bd13e0f4df1d5b3a7402d80506d6dfb0bc3e`,** frozen in
  `research/frozen.json` (kind `module`) before any EXP-0042 model call.
- **History** (`research/experiments/EXP-0042/driver_review.md`):
  - version 1 (`9ad227e5694c...`) had a code review: 8 findings, 5 medium;
  - version 2 (`16d35ce32640...`) fixed F1 to F7; the same Reviewer's check confirmed each fix and
    found F9 and F10, both low;
  - version 3 (`b79c8fb12d5f...`) fixed F9; the Reviewer's second check confirmed it and found
    F11 (low: `analyse` did not rerun the input checks);
  - version 4 fixes F11. That change, about 10 lines, had no Reviewer check; only its two
    regression tests cover it.
- **Tests:** `tests/test_exp_0042.py` (15 tests, sha256 `038e28cf44e0...`) and
  `tests/test_exp_0042_review.py` (17 tests, sha256 `bd6e02bce234...`): `Ran 32 tests ... OK` at
  13:32:42Z.
- **Check:** `python3 -m research.experiments.exp_0042 check` printed `ok: 0 problems` at 13:32:42Z.
- **Pins** (in the driver): 20 files by sha256 in `PINNED`, and EXP-0034's 39 run files by
  `E34_INPUTS_SHA256` (`b336108b7baf...`).
- **Run:** by a later session, after the runner commits this record and the driver (session 48's
  commit). Before the first call, that session checks that the file's sha256 equals the one
  above.

## Limits

- The tasks are EXP-0034's held-out tasks; their arms 3 and 3S were run in EXP-0034, and their
  results are known (EXP-0034 Q1: not replicated on tokens only). The controls are run again so
  that the comparison is concurrent; the values arms are new. The Developer of this record did
  not read the held-out task texts in session 48.
- 12 tasks, 2 repeats, G0 only, two receivers of one model family.
- The sender workspaces and the gold account are EXP-0034's, reused, not rebuilt.
- Values 0.2 has REV-0006's ten known false readings; none occurs here (section 6), so this
  experiment says nothing about packets where they do.
