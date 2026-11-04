# EXP-0042 driver review (runner session 48)

- Reviewed file: `research/experiments/exp_0042.py`, version 1, sha256
  `9ad227e5694c072c57c8bae4c94469bbe5f71f3a9e948b24b7e0103a90ccf492`, with
  `tests/test_exp_0042.py` (sha256 `36d5499d70bf...`).
- Brief: `research/experiments/EXP-0042/driver_review_brief.md`, sha256
  `9cd79ca8358c4e1c7f26ceb35e7f93bbfe4a4790e11b2f747747262fb6980368`, hashed at 13:11:55Z.
- Reviewer: a fresh general-purpose subagent, launched just after 13:11:55Z with a 13:38Z
  deadline. It was told not to read the pre-registration record, and it made no model call. Its
  report arrived between 13:18:58Z and 13:22:03Z, two times the Developer's commands printed
  (launch plus 469.8 s is about 13:20Z). It used 55 tool uses and 122,513 tokens, by the Agent
  tool's report; the ledger misses it. Its scratch scripts and outputs are `orchestrator/state/s48_rev_*.py` and
  `.txt` (git-ignored).
- Independence: partial. The Reviewer is of the same model family as the Developer, with a
  different prompt and inputs.

## Findings (the Reviewer's words, shortened)

None is a fairness problem between the arms. The Reviewer checked that the 96 control prompts have
EXP-0034's stored `prompt_chars`, with the same system prompts and slots; that each values prompt
equals its control with only the material replaced; that after a kill at 50 calls and a rerun
every dollar is counted once (USD 0.242 expected and recorded); that a second `run` after a
complete one makes no call; that NaN handling and the direction of `at_least` are right; and that
the drift comparison never feeds the decision.

| Id | Severity | Where (version 1) | Finding | Reproduced |
|---|---|---|---|---|
| F1 | medium | `problems`, docstring line 40 | `problems(out)` never reads `out`; the documented refusal "the run's output folder already holds a result" does not exist, so chunks from an earlier run or driver version are skipped by `run` and used by `analyse`. | `s48_rev_repro.py` |
| F2 | medium | `PINNED` | Checker v1's `research/benchmarks/work_order.py` (`check_artifact`) is not pinned (nor in the trusted manifest), though the docstring says checker v1 is; `rescore_mismatches` uses the same code, so it would not notice a change. | `s48_rev_repro.py` |
| F3 | medium | the measured-packet check | It rebuilds EXP-0039's packets from the same EXP-0034 sender records and partly unpinned code (`tbs/closure.py`, `package.py`, `references.py`, `inline.py`), not from EXP-0039's stored measurement; a sender record rewritten consistently (reply and `workspace_sha256`) passes every refusal. | `s48_rev_repro.py` (H11's `design-note-v3` changed; `problems()` returned `[]`) |
| F4 | medium | `analyse` (with `exp_0034.ModelCheck`) | A reply that reports another model is kept when its rerun also does, or when the cap stops the rerun; `analyse` neither excludes nor reports such rows, nor makes the result pending. | `s48_rev_repro.py` (all 384 calls reported opus: final True, yes True) |
| F5 | low | `load_spend`, `run` | The cap reads `spend.json` alone; if it is lost after a partial run, a new one starts at 0 while written chunks hold dollars. | `s48_rev_repro2.py` (chunks USD 3.84, new total 1.92) |
| F6 | medium | `analyse` (via `e34.load_rows`) | Every `*.json` in `heldout/` is counted, with no check of chunk name, `experiment` or `driver_sha256`. | `s48_rev_repro2.py` (a copy of `haiku.json`: 288 rows, final True) |
| F7 | low | `analyse` (with `run_jobs`) | A job whose retry the cap stopped is an error row, not skipped: it drops out of one arm only and the result stays final. | `s48_rev_repro2.py` (`H22.3SV.G0.sonnet.r1` attempts `[timeout, cost_cap]`) |
| F8 | low, informational | `sizes` | The ratios are prompt characters (0.718, 0.803). EXP-0034's rows fit input tokens = 640 + 0.356 x prompt characters, so the token ratios to expect are about 0.79 (3V/3) and 0.85 (3SV/3S), against the 0.90 bar. | `s48_rev_tokens.py` |

Verdict: "the driver should not be frozen as it is. It can be frozen once F1, F2, F3, F4 and F6
are fixed; F5, F7 and F8 can be fixed or just recorded."

## Response (the Developer, version 2)

Version 2, sha256 `16d35ce32640b5f7c8658fbae442aeb361d2fcf3e5dc3df5086c27e60d1fc81a` (13:22:57Z),
answers F1 to F7 in code. 14 regression tests are in `tests/test_exp_0042_review.py`, named by
finding. With the 15 tests of `tests/test_exp_0042.py` (whose packet test now uses the new check),
they ran at 13:22:48Z: `Ran 29 tests ... OK`. `python3 -m research.experiments.exp_0042 check`
printed `ok: 0 problems` at the same time.

- **F1:** the docstring's refusal was wrong: a chunk this driver version wrote is reused, which is
  how a killed run resumes. `out_problems(out)` now refuses a chunk written by another driver
  version or experiment. `problems` calls it.
- **F2:** `research/benchmarks/work_order.py` is in `PINNED` (sha256 `7f16f70556bc...`).
- **F3:** `measured_problems` compares each task's markdown and values material with the sha256
  that EXP-0040's committed measurement (`research/experiments/EXP-0040/sizes.json`, pinned,
  sha256 `b3f79514f699...`) stored for the same packet, and refuses where that measurement found
  a required value lost. It replaces the rebuilt-packet check. EXP-0034's 39 run files that the
  driver reads (gold rows and verdicts, held-out senders, writers and receiver chunks) are pinned
  by one digest over their paths and sha256 (`inputs_digest`, `E34_INPUTS_SHA256`
  `b336108b7baf...`).
- **F4:** a row whose reply reports another model than its job's is left out of success and
  tokens, as a CLI error is (its dollars count), counted in `model_mismatch`, and makes the
  analysis not final.
- **F5:** `out_problems` refuses chunks without a spend file, a spend file with another cap, and a
  spend total below the written chunks' dollars.
- **F6:** `analyse` reads only `heldout/haiku.json` and `heldout/sonnet.json`. It is not final
  when there is a stray file in `heldout/`, a chunk from another driver version or experiment,
  or a chunk whose job keys are not exactly the registered ones.
- **F7:** a row whose attempts include `cost_cap` (a retry the cap stopped) counts with the
  skipped jobs, and makes the analysis not final.
- **F8:** recorded in the pre-registration's section 5 as the token prediction.

The same Reviewer was asked at 13:23Z to check version 2's fixes with its own reproductions
(deadline 13:38Z). Its answer is below.

## Check of version 2

The same Reviewer, resumed by SendMessage just after 13:22:57Z, reran both reproductions against
version 2 (adapted for the renamed functions, `orchestrator/state/s48_rev_v2.py`). Its reply
arrived between 13:27:19Z and 13:28:46Z (262.8 s, 18 tool uses, 157,985 tokens in the resumed
run). Every reproduction gave the expected result:

- **F1 fixed:** a chunk with another `driver_sha256` gives `heldout/haiku.json: written by another
  driver version or experiment` and `run` refuses with no new call. A complete result of this
  version is still accepted, and a second `run` makes no call.
- **F2 fixed:** on a copy with a changed `work_order.py`, `pin_problems` reports it.
- **F3 fixed:** the consistently rewritten H11 sender record is refused by EXP-0040's stored
  hashes (md and values02), and the rewritten file changes the inputs digest.
- **F4 fixed:** with every reply from opus, `final False`, `model_mismatch 192`, and the rows count
  as errors (`tasks 0`, `yes False`).
- **F5 fixed:** chunks without `spend.json` give `spend.json is missing while chunks are written`,
  and `run` refuses.
- **F6 fixed:** a stray `haiku_copy.json` leaves 192 rows and `final False`; `problems` also
  refuses it through the spend check.
- **F7 fixed:** `final False`, `cost_cap_stopped 1`.
- **Resume still works:** after a kill during the haiku chunk (50 calls) or the sonnet chunk (130
  calls), `problems` is empty, the rerun finishes, and every dollar is counted once (0.242 and
  0.226).

New findings:

| Id | Severity | Where (version 2) | Finding | Reproduced |
|---|---|---|---|---|
| F9 | low | `inputs_digest`, lines 134-151 | The digest covers a fixed list of EXP-0034 files, but `gold_account` and the drift report read every `*.json` in EXP-0034's `gold/` and `heldout/`. A stray all-pass file in `gold/` can only make `analyse` crash (`ValueError ... not suspect ['H17:req-kill-window']`). A stray file in `heldout/` silently changes `drift_3_haiku` `success_exp0034` from 0.9756 to 0.4878, which is reported but never decides. | `s48_rev_v2b.py` |
| F10 | low, informational | lines 260, 400 | Chunks are tied to the driver's sha256, so any edit to `exp_0042.py` after the run, an analysis fix included, makes `run` refuse and `analyse` never final unless the calls are made again. That fits a registered, frozen driver, but whoever runs it should know before the first call. | not reproduced separately |

Verdict: "version 2 can be frozen as it is. F9 and F10 are low and can be fixed or simply
recorded."

## Response to the check (the Developer, version 3)

- **F9 fixed** in version 3, sha256 `b79c8fb12d5f5469198343892414618ac1b84610007f4ef257551c82e5713a8c`
  (13:28:46Z). `e34_folder_problems`, called from `pin_problems`, refuses when EXP-0034's
  `gold/` or `heldout/` folder holds other `*.json` files than the digest names. The regression
  test is `F9StrayExp0034Files` in `tests/test_exp_0042_review.py` (sha256 `69e1776c5d0f...`). The
  30 tests ran OK and `check` gave `ok: 0 problems` at 13:28:46Z.
- **F10 recorded:** the driver is frozen before the run (`research/frozen.json`), so no edit may
  follow. A defect found after the run is answered by a new file and a new run, or is recorded.
  The pre-registration's procedure says so.
- The Reviewer was asked just after 13:28:46Z to check the F9 fix (deadline 13:42Z).

## Check of version 3

The same Reviewer's reply arrived between 13:30:40Z and 13:32:42Z (146.4 s, 18 tool uses, 171,444
tokens in the resumed run; `orchestrator/state/s48_rev_v3.py` and `s48_rev_v3b.py`):
- **F9 fixed.** On a copy, a stray `gold/extra.json` or `heldout/haiku_arm3_extra.json` is refused;
  a missing named file is refused by both the digest and the folder check; a non-JSON file and a
  JSON file in a subfolder are ignored, as `load_rows` ignores them.
- **Nothing else broken.** `problems()` and `pin_problems()` return `[]` on the tree; a resume after
  a kill at 50 or 130 calls finishes, counts every dollar once (0.242 and 0.226) and is final.
- **Correction to F9:** `analyse` rescores EXP-0034's rows from their text, so through `analyse` a
  stray file changes the drift only if its rows' text differs. The earlier figure came from
  calling `drift` on rows that were not rescored.
- **F11 (low, present since version 1):** `analyse` did not rerun `pin_problems` or the folder
  check, so the F9 guard protected the run but not the analysis. On a copy of EXP-0034's runs
  folder, a stray held-out file with blank texts, added after the run, changed `drift_3_haiku`
  `success_exp0034` from 0.9756 to 0.4878 with the result still `final True`. The drift never
  decides; a stray gold file at analysis time makes `analyse` crash rather than change anything.
- Verdict: "version 3 can be frozen as it is; F11 can be fixed or just recorded."

## Response (the Developer, version 4) and the freeze

- **F11 fixed** in version 4, sha256 `16f0b59d0265fa1d7b320cec2e53bd13e0f4df1d5b3a7402d80506d6dfb0bc3e`
  (13:32:42Z). `input_problems` reruns the input refusal checks (pins with the folder check, the
  task file, EXP-0040's stored materials, REV-0006's conditions). `analyse` adds each problem to
  `pending` as `input check: ...`, so the analysis is not final. Two regression tests
  (`F11InputChecksAtAnalysis`). 32 tests OK, and `check` gave `ok: 0 problems` at 13:32:42Z.
- **This last change had no Reviewer check.** It only adds reasons for the analysis not to be
  final, and its regression tests cover it.
- **Frozen at 13:32:59Z** in `research/frozen.json` (156 entries, `ok`). The pre-registration's
  section 9 states the hash. Pool `render02_values_0_2` is `preregistered` (13:33:05Z;
  `python3 -m research.pool check`: `ok: 7 candidates, 0 problems`).
- **Reviewer cost in all:** 122,513 + 157,985 + 171,444 tokens over three runs. Each resumed run's
  total includes the context it carried, as the Agent tool reports it.
