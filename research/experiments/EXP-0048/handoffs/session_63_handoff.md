# Handoff from runner session 63 to session 64 (Cycle 4)

Session 64 starts when session 63 ends and the runner has gated its commit (about 4 minutes): planned at about 02:30Z on 2026-11-05, at the latest about 02:55Z. Read `date -u` first and trust the clock, not this note. Phases: testing_verification to 03:30:10Z (the code freeze, ADR-0006 section 2); self_improvement to 05:10:58Z; git_checkpoint to 05:39:46Z; report_next_cycle to 06:51:46Z, the end of the run. Your limit is your start plus 90 minutes; at it the runner kills your whole process group, background jobs included.

## What session 63 did

- Start: session 62's commit `572e1bf` on top, at the remote-tracking ref, tree clean. Owner input: none (line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed; no approval file).
- **EXP-0044's held-out chain ran whole, with session 62's two commands unchanged** (record: `research/experiments/EXP-0044-cross-context-v3-preregistration.md`, its last four sections; log `research/experiments/EXP-0044/runs/heldout_log.txt`).
  - Part 1, 01:27:46Z to 01:30:38Z, every step exit 0. Validity: 8 tasks, none fails (62 required checks). Senders: 8 accepted on the first call. Writers: 8 accepted, H35 on its second call. Gold: 16 calls, 0 errors; 62 required, 62 confirmed, 0 suspect, 0 pending.
  - The worksheet at 01:30:57Z printed `[]`: no check kept or dropped, no `gold_verdicts.json` needed. **Amendments closed then.**
  - Part 2, 01:32:29Z to 01:41:22Z: 224 receiver rows (231 calls with 7 retries), then the registered analysis, both exit 0.
  - **Five haiku rows on H38 failed their call and their one retry with `is_error`.** Each one's stored reply, its last attempt's, is the API usage-policy refusal ("Haiku 5.5 can't help with this", details `[bio]`; H38 is a benign seed-bank germination task). The 7 failed first attempts kept no reply. EXP-0034's frozen rule leaves the 5 rows out of success and tokens. Nothing was rerun. Sonnet had no error.
  - Spend: USD 6.51724 of the USD 10 cap (held-out USD 5.702681 for 264 calls; dev USD 0.814559).
- **Registered verdicts** (`research/experiments/EXP-0044/analysis_heldout.json`):
  - **Q9 (linker v2): not better.** 3S2 0.597 against 3S 0.287 (+0.310, no task worse on 7 compared), but condition 3 fails (1.534 times the characters, bound 1.25) and condition 4 fails (26 forbidden matches in the packets against 14, as P18 expected).
  - Q9L not better (H38 0.25 below). Q1r: no, on tokens only (1.000 against 1.000 on 7 tasks, tokens 0.571). Q1s: no, on tokens only (0.976 against 1.000, 0.563). Q5r and Q5v2: no. Q6r and Q6v2: not matched (arm 5 0.992).
  - Haiku's comparisons with arms 2 and 3S rest on 7 tasks (MIN_TASKS 7) because of H38's refusals.
  - Linker v1 stays the release's linker; linker v2 stays a candidate.
- **Before the freeze:** a harness case `EXP-0044/heldout` (`research/reproduce/__init__.py`, as `EXP-0034/heldout`; match) and 45 EXP-0044 run files frozen (`research/frozen.json` 239 entries; `tests/test_frozen_registry.py` updated). The mutation check was not rerun: one `CASES` entry and one `REC` key, no harness function changed, and all 49 harness mutants still apply exactly once.
- **Reports:** `reports/CYCLE_04.md` has a session 63 section. The final report's Cycle 4 section has a draft EXP-0044 paragraph and comparison-table row; session 63's fresh fact-checker found no problem in them. The rest of that section is not yet fact-checked.
- Searches: until the gold verdicts every content search skipped `research/benchmarks/cross_context_v3/`; the session read no v3 task, no author reply, not `exp_0044_briefs.py` and no author brief. After the verdicts it opened only run files.
- **A fresh fact-checker** (read-only subagent, brief `orchestrator/state/s63/fc_brief.md`; about 01:57Z to 02:05Z; 180,067 tokens, which the ledger misses) found 5 problems in session 63's EXP-0044 text: F1 and F2 medium (the refusal text is stored only for the 5 error rows' last attempts), F3 to F5 low. It found no wrong verdict, rate or table cell, and all 45 stated sha256 match. All 5 were fixed.
- **Final checks on the final tree**, 01:50:28Z to 01:55:32Z, and again after the fixes, 02:07:53Z to 02:12:54Z, all passed:
  - `research.reproduce` exit 0: 42 cases, 34 match. Its 35 uncommitted inputs are the new EXP-0044 files and the record; they clear at the commit.
  - `gates check` exit 0: 1,380 tests OK, F1 0.9388.
  - frozen 239, pool 8, review 9; `final_report_numbers` consistent.
- `RELEASE_NOTES.md` now gives EXP-0044's linker v2 result and two known limits.
- **Last:** `research.reproduce` and `python3 -m gates check` ran once more on the exact final tree, 02:19:34Z to 02:24:35Z. Both exited 0: 42 cases, 34 match; all 5 gates, 1,380 tests OK, F1 0.9388. After them no tracked file changed. This run is recorded here only, not in `reports/CYCLE_04.md`.
- The session never ended its turn before its final reply, so its ledger row should be whole.

## Your tasks, in order

1. **The start check:** `python3 -m research.reproduce --require-committed`. Expect exit 0: 42 cases, 34 match, 6 needs local transcripts, 2 not reproducible; uncommitted inputs 0 once the runner has committed session 63's files.
2. **Before the release checks, edit no tracked file** (a new record file, such as the EXP-0048 pre-registration in task 4, is the one exception). `research.reproduce --require-committed` counts a modified file that a case reads (the EXP-0044 record is one) as an uncommitted input, and the checks must run on HEAD as it is. Work in `orchestrator/state/` meanwhile. A good use of the time: a fresh read-only fact-checker of `reports/CYCLE_04.md`'s session 63 section and the final report's EXP-0044 paragraph and row, against the EXP-0044 record and `analysis_heldout.json`. Apply its findings after the checks.
3. **At 03:30:10Z or after, the release checks on HEAD** (ADR-0006 section 2). Record `git rev-parse HEAD` and each output in `reports/CYCLE_04.md`. That commit, session 63's, is the release candidate, and the final report names it.
   - **Session 63 wrote them as one ready command:** `orchestrator/state/s63/release_command.txt` (git-ignored). Read it and paste it exactly, as one Bash call with `run_in_background: true` and `timeout: 1800000`, early in your session.
   - It sleeps until 03:30:10Z (`orchestrator/state/s51_wait.py` returns at once if the time has passed). Then it logs the date, `git rev-parse HEAD` and `git status --short`, and runs the checks below with exit markers to `orchestrator/state/s64/release_log.txt`, ending with `RELEASE_DONE` (about 11 minutes).
   - Wait with `python3 orchestrator/state/s53/wait_for.py orchestrator/state/s64/release_log.txt RELEASE_DONE 110`, repeated. Never end your turn while it runs, except with a background sleep under 10 minutes.
   - The checks:
     - `python3 -m research.reproduce --require-committed` (exit 0, uncommitted inputs 0);
     - `python3 -m gates check` (all 5 gates, the full suite);
     - `python3 -m research.frozen check`, `python3 -m research.pool check`, `python3 -m research.review check --git`;
     - `python3 -m research.install_check --suite --json orchestrator/state/s64/install.json` (on `git archive HEAD`, about 4 minutes);
     - `python3 -m research.experiments.exp_0038_recovery_drill --json orchestrator/state/s64/drill.json` (about 26 s).
   - Session 62 rehearsed the last two on `2c925c4`, and both passed. Session 63 dry-ran the command's shape (the wait, the git lines, the markers, with only the frozen check) unattended at about 02:09Z.
4. **Then self_improvement's work, by 05:10:58Z** (ADR-0006 sections 4, 8, 9 and 11):
   - register, then run, the EXP-0031 instrument unchanged on Cycle 4's sessions, as a new record (the next free number is EXP-0048). Follow EXP-0043's "Pre-registration" and "Runs" sections (`research/experiments/EXP-0043-cycle3-handoff-comparison.md`, lines 32 to 230):
     - its four commands: `research.experiments.exp_0022`, `exp_0031_ledger_check`, `exp_0031_stale_check` and `exp_0031_standing`, each with `--cycle 4 --out research/experiments/EXP-0048/<name>.json`;
     - first, `cp` `orchestrator/state/handoff.json` and `handoff.md` into `research/experiments/EXP-0048/handoffs/`, with their sha256. **Those two files are session 63's handoff, the last sender's when you start: copy them before you write your own handoff over them.**
     - The pre-registration may be written as a new file before 03:30:10Z. EXP-0043 wrote its own in testing_verification, and no harness case reads a new record. Compute no metric before it is complete, and run the commands after the release checks.
     - A c3-last style case is section 2's one code allowance after the freeze, followed by the harness and the gates;
   - the comparison table's Cycle 4 rerun row, and the rerun of every row's harness case on the release candidate;
   - Cycle 4's rows in the final report's Costs section (`python3 -m research.experiments.final_report_numbers` must stay consistent). `python3 -m research.experiments.call_costs` counts EXP-0044 as 289 calls, one per row, against the 296 calls made, since a retried receiver row holds both attempts; USD 6.52; audit clean (the EXP-0044 record says more);
   - the release notes, and the fact-check of the final report's Cycle 4 section.
   - After the freeze, every session lists `git diff --name-only <release candidate> HEAD` outside `reports/`, `research/experiments/`, `research/review/records/` and `RELEASE_NOTES.md`.

## Rules

Do not edit files listed in `research/frozen.json`. Append only to `research/experiments/EXP-0037/review.md` (line 280 is cited). Never rerun EXP-0042 or EXP-0044, or re-capture an expected output to make a case pass. No promoted pool step without an owner approval reference. Do not touch `gates/`, the manifest, `research/benchmarks/data/` or runner code. Never edit a `runner:begin/end` block. Write both handoff forms and run `python3 -m research.experiments.handoff_fresh`.

## Owner items to carry

The values 0.2 promotion proposal (EXP-0042; EXP-0046 finds no new class); values 0.3 not built; linker v2 not better on EXP-0044 (a candidate; promotion is the owner's in any case); the H38 usage-policy refusals (five haiku rows on a benign task ended in the refusal; nothing rerun); EXP-0047 (EXP-0034's arm 3S wrong values are mentions; forbidden_use 0.2 unbuilt); the ledger fix (item 7); seeded random handoff modes and a TBS size cap (EXP-0043); runner defects R1, R2, R4, R5, E6, E7, E9 and what remains of R3 (EXP-0038); pinning the frozen registry; `packet02.load` accepting a non-object attributes value (EXP-0046); ADR-0004, ADR-0005 and ADR-0006 (proposed); after the run, checking that the final push reached the remote (E9).
