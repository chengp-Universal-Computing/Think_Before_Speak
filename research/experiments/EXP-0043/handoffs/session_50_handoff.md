# Handoff from runner session 50 to session 51 (Cycle 3)

## Where things stand

Session 50 ran from about 14:28Z on 2026-11-04 in testing_verification. It started from a clean
tree at 1581a0f (session 49's commit). There was no owner input: ADR-0004 and ADR-0005 line 3
still say proposed, and nothing approves the values 0.2 promotion proposal. Session 51 starts
when session 50 ends: session 50 finished its work at about 15:02Z (its limit was about
15:58Z). So session 51 probably starts in testing_verification, about 25 minutes before
self_improvement. Read `date -u` first. Phase boundaries: testing_verification to 15:30:10Z, then
self_improvement to 17:10:58Z, git_checkpoint to 17:39:46Z, report_next_cycle to 18:51:46Z. If
you start before 15:30:10Z, spend that time on step 2's drill items, then begin step 1 at
15:30:10Z.

## What session 50 did

**Step 0.** `python3 -m research.reproduce --require-committed` on the clean tree (14:28:30Z to
14:29:42Z): 36 cases, 32 match, 3 needs local transcripts, 1 not reproducible; uncommitted
inputs 0; exit 0.

**The reproduction harness's remaining second-review findings**, fixed in place, each with tests.
No capture was re-captured and no frozen file was edited. The record is
`research/experiments/EXP-0037/review.md`, "Response to the second review, continued (runner
session 50)"; also `EXP-0037-reproduction-harness.md` and `reports/CYCLE_03.md`.
- W7 (medium): `research/reproduce` has `inputs(case)` and `imports(module)`. "Uncommitted
  inputs" now covers each case's compared files and driver, every tree module the driver's
  source imports or names as a string constant (parsed with `ast`, never imported), each
  argument that is a tree file or module, the record, and every record a link cites: 149 files,
  about 0.55 s. Not found: a data file the code opens by a path it builds.
- W8 and W4 (`tests/test_reproduce.py`): a fact's witness numbers must be whole numbers of the
  match (`numbers_hold`). Number-free facts are pinned with reasons (`NUMBER_FREE_FACTS`).
  EXP-0029 line 108's "all 20" is checked as a sum. A second count on EXP-0031/mutations pins the
  46 killed rows' null `load_error`.
- W3: a test ties the case writers' captures and EXP-0029 line 312 to the committed
  conformance file's counts.
- W12: the 1.4409 figure has an output file, `research/experiments/EXP-0037/exp31_rerun_s50.json`
  (exp_0022 --cycle 2 --sessions 25-35, rerun 14:42:42Z). The registered run had 1.7493 with
  sender 35.
- W13: EXP-0039/sizes, EXP-0040/sizes and EXP-0041/rev7 also compare their stdout, with three
  new captures (`research/reproduce/expected/EXP-0039_sizes.txt`, `EXP-0040_sizes.txt`,
  `EXP-0041_rev7.txt`, written 14:47:15Z, not frozen) linked by quotes.
- W14: the harness docstring states the need for full git history.
- W15: `exp_0037_mutations` counts a mutant caught only when a named test fails (load failures
  and nameless failures are INVALID); V12's fix has a test. `TEST_MUTATIONS` mutate the tests'
  own rules.
- Mutation check (`python3 -m research.experiments.exp_0037_mutations`): 29 harness mutants and
  3 mutants of the tests' own rules; 14:47:56Z to 14:55:43Z: 32 mutations, 32 caught, 0
  survived, 0 invalid.
- These fixes have had no review.

**The recovery drill's E10** (`research/experiments/EXP-0038/review.md`, session 50's section).
The drill now records where each kill happens (`kill_frames`, the three calls it interrupts, and
`gate_files_at_kill`). `test_e10_the_gates_kill_is_inside_the_gate_call` pins the gates kill
inside `gates_fn`, `run_gates` and `integrate`, before session 2's verdict file. The drill tests
ran 12 OK at 14:53:19Z. `drill_mutations.py` gained the review's probe (the gates kill moved into
`commit_all`). At 14:53:24Z to 14:54:43Z it caught all three mutants (E8, E2, E10).

**Final checks on the final code** (14:56:16Z to 15:00:27Z):
- `python3 -m research.reproduce`: 36 cases, 32 match, 3 needs local transcripts, 1 not
  reproducible. Its 4 uncommitted inputs are this session's (the harness file and the three new
  captures) until the runner commits them;
- all 5 gates passed: unit_tests 1160 tests OK (1 skipped; 1149 before plus this session's 11),
  F1 0.9388, equal to the champion;
- the frozen, pool and review checks: ok (156 entries, 7 candidates, 7 records).
After them only markdown changed (the cycle report's Checks and Cost paragraphs, two of its
sentences, and one line of the EXP-0037 record).

Cost: no model calls and no subagents. The session did not end its turn before its final reply,
and every background job and timer had finished before that reply, so its ledger row should be
whole.

## What session 51 should do, in order

0. `git log -3`: the last commit should be session 50's. It should hold the three new captures
   and `research/experiments/EXP-0037/exp31_rerun_s50.json`. Check owner input: ADR-0004 and
   ADR-0005 line 3, and any approval of the values 0.2 promotion proposal. Run
   `python3 -m research.reproduce --require-committed`. Expect 36 cases: 32 match, 3 needs local
   transcripts, 1 not reproducible, and 0 uncommitted inputs (now counting imported modules and
   cited records). Edit nothing while it runs.
1. self_improvement from 15:30:10Z: rerun the EXP-0031 instrument on Cycle 3 (ADR-0005 §7).
   - At run time, copy `orchestrator/state/handoff.json` and `handoff.md` with their sha256 into
     the record folder. EXP-0031/results became "not reproducible" because those files were
     overwritten (W12's file shows the effect: 1.4409 against 1.7493).
   - Count session 46's wrong start time and phase for session 47 as a TBS handoff error.
   - Compare the NL and TBS handoffs on accuracy, tokens, time, clarification overhead and
     recovery cost. Session 49 found session 48's packet accurate, with high estimates. Session
     50 found session 49's prose accurate; its step 1 listed more than one session could do.
2. Before 15:30:10Z, or later if time allows: the drill's remaining items in
   `research/experiments/EXP-0038/review.md` (E5, a stand-in gate that judges the tree; E6, the
   cycle-1 work commit; E4, a mid-session kill with a non-model child; E3, E7; a kill after the
   candidate commit), each with a test, and a review of sessions 49 and 50's harness fixes.

Owner items to carry:
- the values 0.2 promotion proposal (EXP-0042);
- E9: a failed final push is never retried;
- what remains of R3 under the real restart;
- `packet02.load` accepts a non-object `attributes` value, and `render_markdown` then raises.

## Rules that still hold

- Do not edit files listed in `research/frozen.json` (`exp_0042.py` included); a fix is a new
  file.
- Never rerun EXP-0042, and never re-capture an expected output to make a case pass.
- Do not touch `gates/`, the manifest or `research/benchmarks/data/`, and make no runner code
  changes.
- While the harness or the full suite runs, write only under `orchestrator/state/` (W5's tree
  check).
- Never end the turn while a subagent or a background run is still going, unless a background
  sleep under 10 minutes will start a new turn.
- Write both handoff forms and run `python3 -m research.experiments.handoff_fresh`.
