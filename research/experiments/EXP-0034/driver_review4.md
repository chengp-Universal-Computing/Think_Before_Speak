# EXP-0034 driver part 2, version 4: fourth-pass review (session 44)

Brief: `research/experiments/EXP-0034/driver_review4_brief.md`. Diff v3 to v4: `orchestrator/state/s44_dr4_diff.txt`.
Scripts: `orchestrator/state/s44_dr4_{f,norm,cut}.py`, with output in the matching `.txt`. Fake factories only
(`Fakes`, `raising`, `Kill`, `elicitor_class`), `pins=lambda: []`, `version=lambda: "fake"`, and every `out` a
`tempfile.TemporaryDirectory()`. No model call was made. Nothing under `cross_context_v2/`, `EXP-0034/runs/` or
`orchestrator/state/cc_v2/` was opened. Tasks: `cross_context_v1/dev.json` (D01, D02) and renamed copies (X0n, H8n).
Every fake call costs USD 0.01 unless stated.

## F1 to F3

- **F1: fixed.**
  - Input: 9 sender tasks X00..X08, `runs.Spend(15, 14.85)`. X08 has a journal with one unsaved attempt-0 row
    ("no list here", USD 0.20, run "earlier").
  - Call: `run_material("sender", ...)`, with each call's start total logged.
  - Observed: 0 calls, total 15.05, every task `stopped: cost_cap`.
  - Second input, the same at 14.70: 9 calls, starting at recorded totals 14.90 to 14.98, so the replay's 0.20 was
    already counted. The final total is 14.99.
- **F2: fixed.**
  - Input: the Reviewer's. Run A has `save_spend` raise `Kill` right after saving `dev/haiku`. Run B uses
    `raising(f, "D02.1.G0.haiku.r0", Kill())`. Run C is normal.
  - Observed: 51 calls (USD 0.51). spend.json holds 0.51, and the rows of every file sum to 0.51.
  - Run A's filed journal has 12 rows and `spend_already_saved: true`. Run B's has 11 rows and `false`, and is counted
    once as `dev/haiku:interrupted-1bd03c6391c9` (USD 0.11).
  - The same three-run input on the paths that have not run yet (`s44_dr4_f2b.txt`):
    - Gold (kill after saving `gold/opus`, then at `H81.2.G0.gold-opus.r0`): 11 calls, spend.json 0.11.
    - Elicit (kill after saving `elicit:tasks`, then at the third ask): 10 asks with a call, spend.json 0.10.
    - In both, the filed copies are `true` for run A's journal and `false` for run B's.
- **F3: fixed.**
  - Input: the Reviewer's. D02's sender replies "no list here", "[]", then the workspace. Run 1 uses
    `raising(..., after=1)`. Run 2 patches `Path.write_text` to cut the `.calls.jsonl.tmp` write in half, then raise
    `Kill`. Run 3 is normal.
  - Observed: after run 2 the journal still holds attempt 0. There were 3 calls. The rows are [(0, "no list here",
    replayed), (1, "[]")], not accepted, the same as an uninterrupted run. spend.json holds 0.03, equal to the rows.
    No `.tmp` file is left.

## Normal runs (no kill) of gold, held-out and elicit: no finding

- Input: H80 and H81 (copies of D01 and D02), with dev-chunk placeholders. `run_phase` runs senders, writers, gold,
  heldout (12 chunks) and elicit (fake elicitor, no errors). This was done once on version 3 (the saved copy, loaded
  by importlib) and once on version 4, each in its own temporary directory.
- Observed:
  - Both versions made 56 calls, with the same (key, model, prompt) multiset, and wrote the same 22 files.
  - Every JSON file and every phase summary is identical once the `run` keys and `driver_sha256` are removed.
  - No phase refused. Gold had 0 pending checks.
- On version 4's output:
  - `load_rows` reads 48 held-out rows and 4 gold rows.
  - `gold_account` reports 16 required, 16 confirmed and 0 pending.
  - `material_costs` reads both kinds.
  - The audit form holds on every file. The rows' dollars (0.60) equal spend.json (0.60) and the fake dollars made.

## New findings

### G1 (low: the window is one write; once hit, the call-cost audit misses the chunk's calls): `run_chunk`: a kill inside the record write leaves a cut record, and the next run deletes the journal before it fails on that record

- **Where:** `run_chunk`. The record write `target.write_text(...)` is in place and comes after `save_spend`. At the
  start of `run_chunk`, `if target.exists(): jpath.unlink()` runs before the record is read. The elicit record in
  `run_phase` is written the same way.
- **Input:** H80 and H81, with material and gold done.
  - Run 1: `run_phase("heldout")` with `Path.write_text` patched to write half of `heldout/haiku_arm2.json`, then
    raise `Kill`.
  - Run 2: normal.
  - Then the cut record was removed by hand, and run 3 ran normally.
- **Observed:**
  - After run 1, the journal (4 lines) and a cut record (10,884 bytes) exist, and spend.json has
    `heldout/haiku_arm2`.
  - Run 2 deleted the journal, then raised `JSONDecodeError`. It made no call.
  - `load_rows(out, "heldout")` raises `JSONDecodeError`.
  - After the record was removed, run 3 ran the chunk again: 60 calls (USD 0.60) and spend.json 0.60. The rows of
    every file sum to only 0.56. Run 1's 4 calls are in no row and no `interrupted/` file.
  - Elicit, the same window: after a cut `elicit_tasks.json`, every later run raises `FileExistsError`, the record
    does not parse, and its journal stays.
- **Required:** one costed row per call for the call-cost audit (Amendment 4), and a written chunk that is a readable
  result for `load_rows` and `gold_account`. F3's temp file and `os.replace` is applied to journals only. Writing
  chunk and elicit records the same way would close this window, as would keeping the journal until the record
  parses.

### G2 (low: the window is one write): `save_spend` rewrites spend.json in place; a kill inside that write leaves a file that does not parse

- **Where:** `save_spend`, `p.write_text(...)`. This runs in every phase and was changed in version 4, but is still
  not atomic.
- **Input:** H80 and H81, with material and gold done (6 entries, total 0.08). Run 1: `run_phase("heldout")` with
  `Path.write_text` patched to write half of `spend.json`, then raise `Kill`. Run 2: normal.
- **Observed:** run 2 raised `JSONDecodeError` in `runs.load_spend` and made 0 new calls. spend.json is 298 bytes of
  cut JSON. Every earlier entry, and the recorded total the cap reads, can no longer be read from it.
- **Required:** plan section 6's recorded total must survive to the next run. Fail-safe as observed (no call), but
  resuming needs the file rebuilt by hand from the rows.

## Checked, no finding

- `tests/test_exp_0034_driver_part2.py` and `tests/test_exp_0034_driver_review.py` pass on version 4: 38 tests, 0
  failures (`s44_dr4_tests.txt`).

- `recover`'s new test (`entries[0]["run"]`):
  - A chunk or elicit journal always holds one run's calls. `recover` removes it before the new `Journal`, and every
    `ModelCheck._one` and `run_elicitors` entry carries the run id.
  - A run killed after its own `save_spend` is covered. A later run's journal is not.
- `account`'s `covered` test in `run_material`:
  - A journal's unsaved rows are always one run's. Each pass marks every earlier row saved, by atomic rewrite,
    before new calls append.
  - A kill between the tag's `save_spend` and `_rewrite` is not counted twice, because the same digest is used.
- The `run` key in spend.json changes no audit number. `call_costs` skips spend.json, which has no cost key, and
  `exp_0034_analysis.py` does not read it.
- The cap:
  - `run_jobs` checks `allow()` before the error retry, `ModelCheck` before a rerun, and `run_elicitors` before every
    ask.
  - The F1 residual is only calls in flight: up to 8 tasks start at the same recorded total, which plan section 6
    allows because it counts returned calls.
