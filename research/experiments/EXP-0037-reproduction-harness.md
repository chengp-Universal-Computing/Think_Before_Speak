# EXP-0037: the reproduction harness (ADR-0005 §9)

- Status: **built, run, reviewed and fixed** (runner session 45, Cycle 3 implementation,
  2026-11-04). No model calls.
  - A fresh Reviewer found 16 issues (6 medium, 10 low; `EXP-0037/review.md`), and the
    Developer's response is appended there.
  - The fixes have not had a second review. **Update, runner session 48:** a second review
    (`EXP-0037/review.md`, Second review) found 15 more issues (6 medium) and no active false
    match. Of the 16 fixes, 10 hold and 6 are partial. 11 of the 16 captures were found fit and
    are now frozen. The harness fixes are not done yet. **Update, runner session 49:** W1, W5,
    W9 and W10 are fixed, W11 for three of its four probes, and W2's note is corrected
    (`EXP-0037/review.md`, Response to the second review, continued). The harness now also fails
    a case during which any other file of the tree changed. These fixes have had no review.
    **Update, runner session 50:** the rest of the second review's findings are answered (W3,
    W4, W7, W8 and W12 to W15; the same file, session 50's section). "Uncommitted inputs" now
    covers the modules each driver imports or names, file and module arguments, and every record
    a link cites (W7). EXP-0039/sizes, EXP-0040/sizes and EXP-0041/rev7 now also compare their
    stdout with new captures (W13), so there are 19 capture files. These fixes have had no review
    either. **Update, runner session 51:**
    - **A third review** (`EXP-0037/review.md`, Third review) found W4 to W10 and W12 to W15 fixed,
      with gaps in W5, W6 and W7, and W1, W2, W3 and W11 partly fixed. It found 9 new issues:
      - R1 (medium): "uncommitted inputs" misses every data file a driver opens by a path it
        builds;
      - R2 to R9 (low).

      None is fixed yet.
    - **The registry gains EXP-0043's four cases** (40 in all), with EXP-0031's arguments, masks
      and limits.
      - `EXP-0043/standing`, `/stale-check` and `/ledger-check` need local transcripts. Run with
        `--local` at 15:39:07Z, all three matched their committed outputs, and so did EXP-0031's
        three.
      - `EXP-0043/results` is not reproducible, for the reason EXP-0031/results is not: the
        registered run read session 50's handoff files from the state folder, and session 51
        overwrote them after the run. Its run-state hash changes with every session as well. A
        rerun at 15:39:21Z gave rows and analysis equal to the registered ones. Only sender 50's
        pair (`matched_sender`, and so its median, 4.9724 against 3.3947) and
        `sources.session_50_handoffs` differed.
      - The two handoff files are committed in `research/experiments/EXP-0043/handoffs/`, so a
        small driver could reproduce that pair.
      - The mask pin, `test_masks_change_only_the_pinned_lines`, now lists the three masked cases.
        Their counts are 2, 2 and 1 changed lines, as EXP-0031's are: the head and ledger lines.
        The first full test run after the cases were added failed on that pin, until it was
        extended.
    **Update, runner session 52:**
    - **The third review is answered** (`EXP-0037/review.md`, Response to the third review,
      continued). R1 to R3 and R5 to R9 are fixed in place, each with a test and a mutant, and
      so is the rest of W11: the four wrong captures that still passed their links now fail. R4
      (latent) and the loose links of W1, W2 and W3 are not done.
      - **R1.** Each run now records the tree files its Python processes open or import, through
        an audit hook, and "uncommitted inputs" checks them as well. On the real tree that was 279
        files for 33 runs, 196 of them files the sources do not show, and all of them committed.
      - **The other fixes.** Ignored inputs are reported (R2), and so are deleted tracked inputs
        (R3). `--capture` fails when a capture is refused (R5). A package wins over a module file
        of the same name (R6). The suite's real cases run in a copy of the tree (R7). Paths are
        read unquoted (R8). The mutation check runs a control first (R9).
    - **A new case, `EXP-0043/c3-last`** (41 in all), reproduces session 50's C3 pair from the
      committed copies of its handoff files, with a new small driver (`exp_0043_c3_last.py`).
    - **A fourth review** (`EXP-0037/review.md`, Fourth review) found R2 and R5 to R9 fixed, R1
      and R3 partly fixed, and W11 partly. It also found Q1 to Q7, all low or very low and none
      fixed yet:
      - a deletion staged with `git rm` (Q1);
      - a Python child with a replaced environment, which leaves no record (Q2);
      - write-only opens counted as inputs (Q3);
      - assume-unchanged files (Q4);
      - `WHOLE_ROW` accepting killed rows with 0 failures and 0 errors (Q5);
      - deleted run-time inputs dropped (Q6);
      - the exemption for local cases being wider than `orchestrator/state/` (Q7).

      It found no defect in the C3 driver.
  - The review is not a `tbs.review/0.1` record in `research/review/records/`. Those are for
    frozen pool candidates, which are never fixed in place. The harness is a tool, fixed in place
    after its review.
- Plan: `research/decisions/ADR-0005-cycle3-plan.md` §9 and its Review, item 5 (session 39).
- Code:
  - `research/reproduce/__init__.py` (registry and runner) and `research/reproduce/__main__.py`
    (CLI);
  - captures in `research/reproduce/expected/` (16 files; 19 since session 50; 20 since session
    52);
  - tests in `tests/test_reproduce.py` (33 tests; 49 since session 50; 57 since session 52) and
    `tests/test_exp_0037_mutations.py` (2; 3 since session 50; 5 since session 52), and the CLI's
    in `tests/test_reproduce_cli.py` (6, session 48; 9 since session 52);
  - the mutation check `research/experiments/exp_0037_mutations.py`, and the R1 probe
    `research/experiments/EXP-0037/r1_opened.py` (session 52).

## Question

Does the committed code still reproduce each record's committed output? ADR-0005 §9 asks for one
command that reruns the deterministic part of every Cycle 2 record from committed files, and
prints one line per record: match, differs, or needs local transcripts. It is the base of Cycle 4's
final comparison. This session adds Cycle 3's deterministic records too (EXP-0033 to EXP-0036).

## Design

`python3 -m research.reproduce` runs 31 cases (30 when first built; the review added
EXP-0031/results). Each case is one driver command, the committed output it must reproduce, and
the record it comes from. The design below is the final one, after the review's fixes.

- **Running.** Each case runs `python3 -m DRIVER ARGS` in a subprocess, from the repository root,
  with `PYTHONIOENCODING=utf-8` and `PYTHONDONTWRITEBYTECODE=1`. The harness imports no driver
  and edits none; a test checks its imports. `--jobs` (default 4) runs cases in parallel threads,
  and lines are printed in registry order.
- **Comparing.**
  - The committed files are read before the driver runs. A driver that changes one of them makes
    the case differ (review V4).
  - stdout and a file the driver writes are compared byte for byte, or as text after the case's
    masks. Text is decoded with `surrogateescape`, so different invalid bytes stay different (V14).
  - The driver writes its file to a temporary path (the `{OUT}` placeholder) in place of the
    committed one. A test checks that every `--out` and `--json` argument is `{OUT}`, so no case
    can overwrite a committed file.
- **Provenance.** The CLI prints the git HEAD first. At the end it lists every compared file,
  driver or harness file that git reports as untracked or modified. `--require-committed` turns
  that list into a failure, for Cycle 4's final comparison (V7). Since session 50 the list also
  covers every tree module a driver imports or names as a string, each argument that is a tree
  file or module, and every record a link cites (W7). It cannot see a data file that a driver
  opens by a path it builds.
- **Drivers that rewrite a tracked file.** `exp_0028_cases` and `exp_0029_cases` rewrite
  `docs/protocol/conformance/packets-0.2.json` (session 39's note). They run in a temporary copy of
  `research/`, `tbs/`, `docs/` and `tests/`, and the file they rewrote must still equal the tree's.
- **Local transcripts.** EXP-0031's standing, stale check and ledger check read this machine's
  Claude Code transcripts, which are not committed. They print `needs local transcripts` and do not
  fail the run. `--local` runs them on this machine's transcripts.
- **Statuses:**
  - `match`;
  - `differs`, with the first differing line;
  - `error`: an unexpected exit status, or a timeout;
  - `no expected output`: a committed file is missing. This is checked first, before local
    transcripts (V5);
  - `needs local transcripts`;
  - `not reproducible`: the record's run read an input that no longer exists, and the case states
    the reason without running (V6).

  The exit status is 1 when any case differs, errs or has no expected output.

### What each case is compared with

The record's own committed output wherever one exists. That is 17 cases (EXP-0031/results, added
after the review, is "not reproducible"; see finding 6):

| Case | Command (`python3 -m research.experiments.` unless shown) | Committed output |
|---|---|---|
| EXP-0024/heldout | `exp_0024_report heldout --drop H01:k7` | `EXP-0024/analysis_heldout.json` (stdout) |
| EXP-0024/dev | `exp_0024_report dev` | `EXP-0024/analysis_dev.json` (stdout) |
| EXP-0026 | `exp_0026_det_v2p_parity --random 5000 --seed 26 --mutations --out {OUT}` | `EXP-0026/results.json`, and stdout `EXP-0026/stdout.txt` |
| EXP-0030/0.2 | `exp_0030_checker_v2 --out {OUT}` | `EXP-0030/audit.json` |
| EXP-0030/0.1 | `exp_0030_checker_v2 --checker research.benchmarks.checker_v2_0_1 --out {OUT}` | `EXP-0030/audit_v0.1.json` |
| EXP-0031/standing | `exp_0031_standing --cycle 2 --out {OUT}` (local) | `EXP-0031/standing.json` |
| EXP-0031/stale-check | `exp_0031_stale_check --cycle 2 --out {OUT}` (local) | `EXP-0031/stale_check.json` |
| EXP-0031/ledger-check | `exp_0031_ledger_check --cycle 2 --out {OUT}` (local) | `EXP-0031/ledger_check.json` |
| EXP-0031/results | `exp_0022 --cycle 2 --sessions 25-35 --out {OUT}` (not reproducible) | `EXP-0031/results.json` |
| EXP-0032 | `exp_0032_forbidden_use --part all --out {OUT}` | `EXP-0032/audit.json`, and stdout `EXP-0032/audit_stdout.txt` |
| EXP-0033 | `exp_0033_rev1_repro` | `EXP-0033/rev1_repro.txt` (stdout) |
| EXP-0034/heldout | `exp_0034_report` | `EXP-0034/analysis_heldout.json` (stdout) |
| EXP-0034/extra | `exp_0034_report_extra --labels research/experiments/EXP-0034/labels.json` | `EXP-0034/analysis_extra.json` (stdout) |
| EXP-0034/dev | `exp_0034_dev` | `EXP-0034/dev_summary.json` (stdout) |
| EXP-0035/batch | `python3 -m research.review.batch_score research/review/batches/REV-0002-checker-v2-0.2.json --out {OUT}` | `research/review/batches/REV-0002-result.json` (and a stdout capture, from the review) |
| EXP-0035/views | `exp_0035_rev2_views --json {OUT}` | `EXP-0035/views.json` |
| EXP-0036/sizes | `exp_0036_renderings --json {OUT}` | `EXP-0036/sizes.json` (and a stdout capture) |

The other 14 cases keep their output only as text in a record (ADR-0005, Review, item 5). Each
compares stdout with a **capture** under `research/reproduce/expected/`:
- EXP-0023;
- EXP-0025;
- EXP-0027: conformance, mutations and the EXP-0024 packet fingerprint;
- EXP-0028: mutations, defect rate and cases;
- EXP-0029: mutations, sweep and cases;
- EXP-0031's mutations;
- the call-cost audit (`call_costs`);
- EXP-0036's `h02_k6`.

EXP-0036/sizes and EXP-0035/batch compare both their committed file and a stdout capture, so there
are 16 capture files. The EXP-0031 cases with `--sessions 25-35` are the registered sessions (V8;
step 6 below).

### The captures and their link to the records

`python3 -m research.reproduce --capture` wrote 15 captures from one run, at 11:04:06Z to
11:05:02Z. The 16th, EXP-0035/batch's stdout, was written at 11:26Z, after the review (V16).
- `--capture` writes only missing files, and only from a run whose other checks pass: the exit
  status, no timeout, the output file equal to the committed one, and no changed sandboxed or
  committed file (V9).
- `--force` overwrites. A re-capture is a recorded change, never a way to make a case pass.

A capture taken today only shows that today's code still prints today's output. What ties it to a
record is a check of the capture against the record's own text. `tests/test_reproduce.py` makes
that check in two ways, and requires every capture to have at least one (V1):

- **Quotes (12 line ranges, 9 cases).** The record's lines, dedented, must appear as one block of
  the capture.
  - Only EXP-0028's lines 281 to 283 may elide: there, a `...` stands for any text, as the
    record's line 282 shortens a dict. A test pins that this is the only eliding quote, so
    EXP-0036's literal `...` is matched literally (V10).
  - EXP-0023: lines 56 to 68.
  - EXP-0025: lines 24 to 34.
  - EXP-0027/fingerprint: EXP-0027's lines 146 to 151.
  - EXP-0028/defect-rate: lines 281 to 283 (eliding).
  - EXP-0029/mutations: lines 141 to 158.
  - EXP-0029/sweep: lines 194 to 197.
  - EXP-0035/batch: line 23.
  - EXP-0036/sizes: lines 35 to 40, 88 to 89, 41 to 44 and 90 to 91.
  - EXP-0036/h02-k6: lines 49 to 55.
- **Facts (30, 7 cases)**, for figures a record states in prose. A fact is a record line, a
  witness and a regular expression.
  - The witness must be text on that line.
  - Every number in the witness must appear in the expression's match.
  - The expression must match the capture (V2).

  The facts are:
  - **EXP-0027/conformance:** EXP-0029's line 312 ("17 cases", "54 rejects", "2 accepts") and line
    313 ("no mismatches").
  - **EXP-0027/mutations:** the 5 rows of EXP-0027's planted-fault table that still agree (lines
    126 to 128, 130 and 131). The 2 that differ are named in the case's note (finding 4).
  - **EXP-0028/mutations:** EXP-0029's lines 92, 93, 95, 104, 106 and 108. These are its account
    of the final rerun: 32 of 54 rejects accepted by a digest-only receiver; 22 and 2 mismatches;
    11 failures and 21 errors; 43 failures; and the four EXP-0024 arms loading (2, 2, 8 and 8
    packets).
  - **EXP-0028/cases and EXP-0029/cases:** `"added": []` (ADR-0005's line 540, session 39's
    Review), and the counts of EXP-0029's line 312.
  - **EXP-0031/mutations:** line 248 (36 standing and then 10 stale-check mutants, all killed) and
    line 250 ("none of them by a load error": no `load_error` that is not null).
  - **call-costs:**
    - EXP-0024's row (EXP-0024's line 1274: 225 calls, 622,785 and 505,264 tokens, USD 2.07);
    - EXP-0034's row (EXP-0034's lines 906 to 908: 393 calls, 1,176,160 and 790,315 tokens, USD
      8.91);
    - `audit: clean` (line 908).

## Commands and outputs (real)

All runs were on the working tree at session 44's commit `f9aab3f` plus this session's new files.
The times are UTC on 2026-11-04.

1. `python3 -m research.reproduce --list` (11:04:01Z) printed the 30 cases.
2. `python3 -m research.reproduce --capture` (11:04:06Z to 11:05:02Z) wrote the 15 captures. Its
   other 15 lines read "compares with the record's own file ...; nothing to capture".
3. **The first full run**, `python3 -m research.reproduce --jobs 4` (11:05:50Z to 11:07:01Z):
   `30 cases: 25 match, 2 differs, 3 needs local transcripts`. Both differences were run-time
   fields, not results:
   - `EXP-0026  differs  70.9 s  stdout vs research/experiments/EXP-0026/stdout.txt: line 31: got
     'wrote /var/folders/…/tbs-reproduce-…', committed 'wrote research/experiments/EXP-0026/results.json'`.
     The driver prints the path it wrote, which the harness makes a temporary one. Its
     `results.json` matched byte for byte, since only the stdout problem was listed.
   - `EXP-0035/batch  differs  research/review/batches/REV-0002-result.json: line 16: got '
     "scored_at": "2026-11-04T11:06:18Z",', committed ' "scored_at": "2026-11-04T07:43:32Z",'`.
     After that field was masked, a rerun differed at line 438, `"seconds": 0.0002` against
     `0.0001`, which is one item's checker time.

   Masks were added for exactly these fields: `WROTE_PATH` (a whole line `wrote <path>`),
   `SCORED_AT` (the one top-level `scored_at` line), and `ITEM_SECONDS` (a line holding only a
   `"seconds"` number). A rerun of EXP-0026 and EXP-0035 then matched.
4. **The tests found that EXP-0036's quote is not contiguous.** The block at EXP-0036's lines 35
   to 44 leaves out 4 of the 14 lines the driver prints: each arm's "md composition" and
   "values-only ESTIMATE" lines. The record quotes those 4 separately, at its lines 88 to 91. So
   the case holds four ranges, which cover all 14 lines.
5. **The second full run**, `python3 -m research.reproduce` (11:10:13Z to 11:11:24Z):
   `30 cases: 27 match, 3 needs local transcripts`. Per-case times were 0.1 to 8.2 s, except
   EXP-0029/sweep (24.4 s) and EXP-0026 (70.4 s).
6. **EXP-0031's transcript cases on this machine.**
   - `python3 -m research.reproduce --only EXP-0031 --local` (11:11:30Z) first gave 3 differs. Each
     output had more entries than the committed file: `--cycle 2` takes every ledger session of
     Cycle 2, and sessions 36 to 40 joined Cycle 2 after EXP-0031's registered run (03:30Z).
   - The committed files cover sessions 25 to 35: `standing.json` lists those 11 sessions, and
     `stale_check.json` rows 25, 27, 29, 31, 33 and 35.
   - With `--sessions 25-35`, each driver's output differs from its committed file only in its
     `sources` block: `"head"` (the git HEAD) in standing and the stale check, and `"ledger"` (the
     whole ledger file's sha256) in all three. Every measurement is equal. This was checked with
     `git diff --no-index -U0` on the three files.
   - The cases now pass `--sessions 25-35` and mask only those two fields (`SOURCES_HEAD`,
     `SOURCES_LEDGER`). The rerun (11:12Z) printed `4 cases: 4 match`.
7. `python3 -m unittest tests.test_reproduce`: 23 tests, OK (11:12Z). The full suite, run in the
   background from 11:11:30Z to 11:12:54Z: `Ran 1002 tests ... OK (skipped=1)`. That run overlapped
   the edit in step 6, so it was repeated on the final tree (below).
8. **The review.**
   - A fresh general-purpose subagent was launched at about 11:13Z, with brief
     `research/experiments/EXP-0037/review_brief.md`. The brief gave none of the Developer's results
     and told it not to read this record. Its deadline was 11:45Z.
   - It reported at 11:24Z: 16 findings (6 medium, 10 low), 161,322 tokens, 89 tool uses, 666 s.
     It found no wrong `match` with today's registry and no change to the tree, but weak guards.
   - Its findings and the Developer's response, finding by finding, are in
     `research/experiments/EXP-0037/review.md`.
   - Its probes ran on the version it read, which was never committed. So the failure of the new
     regression tests on that version rests on its probes (P1 to P6 and probe 2), for example P2: a
     self-writing driver gave `match`, and P4: masks that hide everything passed all 23 tests.
9. **The fixes** (11:25Z to 11:30Z) are listed in the review file's table. For V6, the registered
   run was rerun:
   `python3 -m research.experiments.exp_0022 --cycle 2 --sessions 25-35 --out orchestrator/state/s45_e22.json`
   (11:23Z).
   - `git diff --no-index` against `EXP-0031/results.json` showed `matched_sender_ratio_median`
     1.4409 against 1.7493.
   - Sender 35's pair is missing ("source": "both files on disk", 6,227 against 16,261
     characters).
   - The sources (head, ledger, run_state, and session 35's handoff hashes) differ.
10. **Are the tests vacuous?** `python3 -m research.experiments.exp_0037_mutations` undoes one fix
    at a time in a temporary copy of the tree, then runs `tests.test_reproduce` there.
    - The first run (11:28:24Z to 11:29:32Z) caught 9 of 10. V1's mutation broke the registry's
      import rather than its link, and V10's (treating EXP-0036's literal `...` as a wildcard)
      survived.
    - The registry then named EXP-0027's table facts as a constant, and a test was added that pins
      the one eliding quote.
    - The second run (11:30:21Z to 11:31:36Z) printed `10 mutations, 10 caught, 0 survived`. Each
      mutation failed the test written for it, for example V4 failed
      `test_a_driver_that_rewrites_its_committed_output_differs`, and V10 failed
      `test_elision_only_where_the_record_elides`.

11. **The final runs, on the fixed harness.**
    - `python3 -m research.reproduce` (11:31:36Z to 11:32:47Z) first printed `head
      f9aab3f741e59816d6bc86be2251ff310820bf3d`, then `31 cases: 27 match, 3 needs local
      transcripts, 1 not reproducible`. Per-case times were as in step 5 (EXP-0026 70.5 s,
      EXP-0029/sweep 24.6 s).
    - Its last line was `uncommitted inputs: 18`: the two harness files and the 16 captures, all
      new in this session and untracked until the runner commits them.
    - `python3 -m research.reproduce --only EXP-0031 --local` (to 11:32:54Z) printed `5 cases: 4
      match, 1 not reproducible`.

## Findings

1. **Every deterministic Cycle 2 and Cycle 3 result in scope reproduces from committed files,
   except one.**
   - All 27 cases that run from the repository alone match, and the three local-transcript
     measurements also match on this machine.
   - The exception is EXP-0031's main result (finding 6).
   - The masks cover only run-time fields: a wall-clock time, a temporary path, a scoring
     timestamp, per-item checker times, and two provenance hashes.
   - Output files are compared byte for byte, except EXP-0035/batch and the three EXP-0031 files,
     which are compared after their masks. stdout is compared as text, with masks only in EXP-0023
     and EXP-0026.
2. **EXP-0023 differs from its record only in the generator's wall-clock time:** 0.344 s against
   0.337 s recorded. Session 39 saw 0.342 s.
3. **A quote can be split.** EXP-0036's output block leaves out four lines, which the record quotes
   elsewhere (step 4). It is not wrong, but a reader of lines 35 to 44 alone sees 10 of the 14
   lines.
4. **EXP-0027's own planted-fault table is out of date.** The table is at EXP-0027's lines 124 to
   132. Today's `exp_0027_mutations` output differs from it in 2 of 7 rows:
   - "the intent's references ignored": 4 mismatches today, against "2 cases";
   - "the `left_out` override dropped": 1 mismatch today (a crash), against "5".

   Later sessions added cases (13 then, 17 now) and changed the code. Session 39 noted the same
   for EXP-0027's and EXP-0028's own earlier blocks. No later record restates this table.

   The other 5 rows (1, 1, 1, 1, 1) agree, and after the review they are the capture's facts. The
   2 divergent rows are named in the case's note.
5. **EXP-0031's measurements are stable.** Rerun on the same sessions from today's transcripts, the
   registered measurements are byte-identical, apart from the provenance fields. The transcripts of
   sessions 25 to 35 have not changed in any way these drivers read.
6. **EXP-0031's main result cannot be reproduced.** Its registered run (`exp_0022 --cycle 2 --out
   research/experiments/EXP-0031/results.json`, EXP-0031 line 256) read session 35's
   `handoff.json` and `handoff.md` from `orchestrator/state/`. Those files are uncommitted, and
   every later session overwrites them.
   - Rerun today on the same sessions, sender 35's pair is gone, and `matched_sender_ratio_median`
     is 1.4409 against 1.7493 registered.
   - The other measurements of `results.json` were not compared one by one here.
   - So the case states "not reproducible" with this reason (review V6).
   - **The exposure is bounded.** `exp_0022` reads only the last session's pair from disk, and
     only when both files' modification times fall inside that session's run (`exp_0022.py`
     lines 460 to 469). Every other pair is rebuilt from the next session's prompt and the sender's
     transcript (lines 448 to 459), which stay on this machine.
   - **When the EXP-0031 instrument is rerun** on Cycle 3 (ADR-0005 §7), copy `handoff.json` and
     `handoff.md` into the record's folder with their sha256 at the moment of the run. That keeps
     its last pair reproducible.

## Captures (sha256)

| File under `research/reproduce/expected/` | sha256 |
|---|---|
| `EXP-0023.txt` | `3de85f00085e3797ccc9da64d4a946d33acb127ea9063e02a49664ae1595d043` |
| `EXP-0025.txt` | `f3bbe93ed1debeaf7cbe9aec5a874ff3e005b0e50d06d9d2e87e1b775c5242fd` |
| `EXP-0027_conformance.txt` | `b97b938e055df4e517c3fbd7cdbdb40e9ba0b09c9bd79a87d01c8af06acf5273` |
| `EXP-0027_mutations.txt` | `d6ad8608f238e77693917248153dcdb19f2bdfc9ac909b5148ac26840d68c75f` |
| `EXP-0027_fingerprint.txt` | `617b59fd1defc9ec916bd2d7f26ab0827cc27a0ef19d04933b33fe713d0587e3` |
| `EXP-0028_mutations.txt` | `a8ccf3784b75c7482ca28535a425c257bd84e3e718fcfe6751e3aa92527d8a90` |
| `EXP-0028_defect-rate.txt` | `979eb714b52808e358a058f81ac316eaa86868c0d3e739f16d9c348945891f83` |
| `EXP-0028_cases.txt` | `64211005816ccbe0e5facb32b2971244f02c46e140c8396a3a94e572c4e147f3` |
| `EXP-0029_mutations.txt` | `e2a8123ca06198b8bb1c000e3f83846c48187ce1c633971662a9dfbdafdcfaf9` |
| `EXP-0029_sweep.txt` | `b7eb683c3fcb01577ebd51f46596a1b34b00ca5a7b57710a49f37634bacf7131` |
| `EXP-0029_cases.txt` | `64211005816ccbe0e5facb32b2971244f02c46e140c8396a3a94e572c4e147f3` |
| `EXP-0031_mutations.txt` | `c60f86766c4183ee7a14e9fb4f11f4ec4f127200f9acfdbeb2dae70c6ac4fb4f` |
| `call-costs.txt` | `7b81c2f2301605558b849162bf4caf4fcec83b96cd15fcf7a06b142a8387e504` |
| `EXP-0036_sizes.txt` | `cd18cb5a5bf6789f9f8df859ad84f7e71579af7cad4c7ca29e8e2c7856b6f26f` |
| `EXP-0036_h02-k6.txt` | `4e8a77a3245070cefedbddd74a51b217011e462f6ded3c0210e3bbb400e65f9b` |
| `EXP-0035_batch.txt` (11:26Z, after the review) | `b6473ba0eda35509c8bdc7b77c2b18ce54602e9b51a5e225df580565e3a2b1a0` |

EXP-0028's and EXP-0029's case-writer captures are identical: each prints `{"added": [], "cases":
17, "rejects": 54, "accepts": 2}`.

**Not frozen yet.** `research/frozen.json` takes a file only with a hash its record states and the
line it is on. The proposal is to add these 16 captures once a second Reviewer has checked the
fixed links, so that a later re-capture shows in `python3 -m research.frozen check`.

**Frozen in session 48 (13:27:00Z), after the second review:** the 11 captures it found fit:
EXP-0023, EXP-0025, EXP-0027_fingerprint, EXP-0028_defect-rate, EXP-0028_cases,
EXP-0029_mutations, EXP-0029_sweep, EXP-0029_cases, EXP-0035_batch, EXP-0036_sizes and
EXP-0036_h02-k6, each by the sha256 in the table above. Three captures are right today but only
loosely linked, so they are not frozen: EXP-0027_conformance, EXP-0028_mutations and
EXP-0031_mutations. Two are not fit to freeze: EXP-0027_mutations (W2) and call-costs, which is
re-captured by design (W1).

**Added in session 50 (14:47:15Z), not frozen:** `EXP-0039_sizes.txt`, `EXP-0040_sizes.txt` and
`EXP-0041_rev7.txt`, the stdout their records quote (W13). Their sha256 are in `EXP-0037/review.md`,
session 50's section. They have had no review.

**Added in session 52 (16:12:11Z), not frozen:** `EXP-0043_c3-last.txt` (280 bytes, sha256
`2a65b47695e7871692a153ff4ba474e49596a5f9038e02a86e7dbf246e65a3d1`). It is the new
`exp_0043_c3_last` driver's stdout, linked to EXP-0043 line 381 by two facts. It has had no review.

**Frozen in session 60 (about 22:27:28Z):** the 9 captures above that were not frozen. They are
EXP-0027_conformance, EXP-0027_mutations, EXP-0028_mutations, EXP-0031_mutations, call-costs,
EXP-0039_sizes, EXP-0040_sizes, EXP-0041_rev7 and EXP-0043_c3-last. Each is frozen by the sha256
stated above or in `EXP-0037/review.md`'s session 50 table, and each equals its file today. This
came after the loose links of W1 to W3 and W11 were closed (`EXP-0037/review.md`, "W1 to W3 and W11
linked; the last captures frozen"). All 20 captures are now frozen; `research/frozen.json` has 194
entries. The links of the four added in sessions 50 and 52 have had no review.

## Limits

- **A capture shows only that today's code prints today's output.**
  - The record links (quotes and facts) tie all 16 captures to their records, but not every line
    of each.
  - Unlinked: EXP-0027/mutations' reject-reason lines and its 2 divergent table rows, the call-cost
    rows of experiments before EXP-0024 (and the total, which the records only imply), and the
    parts of EXP-0028/defect-rate's line 282 that the record elides.
  - *Session 60:* the reject lines (their count and names, not their error texts), the 2 rows and
    the call-cost total are linked now, and so are the early rows' sums (not each row's own
    figures). The token totals and the smoke row are still unlinked (`EXP-0037/review.md`, session
    60).
  - *After the fifth review (session 60):* each Cycle 1 call-cost row's calls and dollars, the
    row names and order, the Cycle 1 token sums (`reports/CYCLE_01.md` lines 143 and 144), the
    smoke row and the planted section's length are linked too. Still unlinked: the reject
    reasons' texts, two of which differ from EXP-0027's line 112 (F4, named in the case's note);
    the 4-row's `first:` list; the crash text before "packet choice 10"; tokens moved between two
    early rows with every sum kept; and the call-cost total's last cent.
- **Fragile links (fifth review, F6 and F7).**
  - A harness fact cites `EXP-0037/review.md` line 280. A line inserted above it, or an edit of
    its witness, fails the unit_tests gate (a false failure, never a false match), so that file
    is only appended to.
  - A legitimate new 0.2 case or reject in `docs/protocol/conformance/packets-0.2.json` would fail
    several link checks at once, and four frozen captures (EXP-0027 conformance and mutations,
    EXP-0028 and EXP-0029 cases) would need a recorded re-pin.
- **A sandbox copy's check (R4, F3)** sees changed, added and deleted files, links (by their
  target text) and empty folders. It does not see a chmod, a file under `__pycache__`, or a
  change undone before the driver exits. The live tree's check follows links.
  - For the committed-file cases, the committed file is the record's own output.
- **The review's fixes have had no second review.** The mutation check shows that each fix's test
  is not vacuous; it does not show that the fixes are complete. (Session 48's second review
  checked the first review's fixes; sessions 49 and 50's fixes of its findings have had none.)
- **Clock and history.**
  - EXP-0035/batch depends on batch_score's 1-second fault rule, so a very slow machine can give a
    false `differs` (V16).
  - EXP-0028/mutations and /defect-rate read `git show dc39ecb:...`, so they give `error` in a
    shallow clone (V13).
- **Reproduction is not correctness.** A committed output that was wrong when written reproduces
  just as well. That is for review, not for this harness.
- **What the run-time record cannot see** (the fourth review's Q2, Q4 and Q7, stated as limits by
  session 53; `EXP-0037/review.md`):
  - a Python child started with a replaced environment, or with `-I`, leaves no record, and
    nothing says the record is partial (no case driver does either today);
  - `assume-unchanged` and `skip-worktree` flags hide an edited input from `git status`;
  - the exemption for cases that need local transcripts covers any ignored file such a case
    opens, not only `orchestrator/state/`.
- **Model calls are not rerun.** EXP-0024's and EXP-0034's receivers, senders, writers, gold calls
  and labellers are model calls. The harness reruns only their analyses, from the stored rows.
- **Local transcripts.** Three cases can be reproduced only on a machine with this project's
  transcripts.
- **The call-cost audit's output changes whenever a new experiment's run files are committed.**
  That is by design. Its re-capture then needs `--force` and a recorded reason; the facts for
  EXP-0024's and EXP-0034's rows keep holding.
  - *Corrected in session 60:* since session 49 the case runs `call_costs --through EXP-0034`, so
    later experiments no longer change its output (W1). Its capture is frozen.
- **Out of scope:** Cycle 1's records and EXP-0022, which reads transcripts; and records with no
  committed driver output.
- **Runtime** is about 71 s with 4 jobs. EXP-0026 alone takes about 70 s. Session 52's open hook
  did not change the times.
- **Run-time inputs (R1, session 52)** are what the Python processes open or import.
  - A non-Python child, such as `git show`, is not recorded.
  - Neither is a Python child started with `-I` or `-E`, or given an environment without
    `PYTHONPATH`. Nothing reports that such a record is missing (fourth review, Q2).
  - Write-only opens count too (Q3), and a deleted file the run tried to open is dropped (Q6).
  - A folder listing counts only through the files the run then opens.
  - Files outside the tree are not checked.
  - `git status` does not show files flagged `assume-unchanged` or `skip-worktree` (Q4).
