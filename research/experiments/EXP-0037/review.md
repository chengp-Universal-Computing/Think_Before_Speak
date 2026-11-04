# EXP-0037 review findings (Reviewer, runner session 45)

Started 11:13Z; this file was written at about 11:22Z and updated until the report.
Line numbers refer to `research/reproduce/__init__.py` (harness), `tests/test_reproduce.py` (tests)
unless named otherwise. Scratch evidence: `orchestrator/state/s45_rev_*.txt`.

## Runs (real)

- `git status --short` before: the 4 untracked EXP-0037 paths only.
- `python3 -m research.reproduce` -> `s45_rev_full.txt`: 30 cases, 27 match, 3 needs local
  transcripts, exit 0.
- `python3 -m unittest tests.test_reproduce` -> `s45_rev_unit.txt`: 23 tests OK.
- `python3 -m research.reproduce --only EXP-0031 --local` -> `s45_rev_local.txt`: 4 match.
- `python3 -m research.reproduce --capture` -> `s45_rev_capture.txt`: every capture exists, so it
  wrote nothing and ran no driver.
- `python3 orchestrator/state/s45_rev_probe.py` -> `s45_rev_probe.txt` (probes P1 to P6).
- `git status --short` after: `M reports/CYCLE_03.md` (+55/-1) and new untracked EXP-0038 files.
  These are the concurrent Developer's: no driver run by the harness mentions `reports/` (grep), and
  `--capture` wrote nothing.

Disclosure: one Grep over all records for `exp_0027_mutations` also matched a line of
`research/experiments/EXP-0037-reproduction-harness.md` (line 175). I did not open that file, and
no finding relies on it. Finished at 11:24Z, before the 11:45Z deadline.

## Findings

**V1 (medium). EXP-0027/mutations' capture has no link, and it contradicts its record.**
Harness lines 134-135: the case has neither `quotes` nor `facts` (probe P6: "unlinked:
EXP-0027/mutations"). The only record of this command, EXP-0027 lines 110-132, gives a planted-fault
table that today's capture contradicts in 2 of 7 rows: record line 129 "the intent's references
ignored ... | 2 cases" vs capture line 60 "4 mismatches"; record line 132 "the `left_out` override
dropped | 5" vs capture line 63 "1 mismatches; first: ['crash PacketError ...". No later record
restates this output (grep `exp_0027_mutations` over records, decisions and reports: EXP-0027 lines
40 and 110 only). So `match` here means only "today equals today's capture". ADR-0005 Review
item 5 requires each capture to be "checked against the record's text". No test requires every
capture to have a quote or a fact (`test_every_capture_belongs_to_one_case` passes).

**V2 (medium). `test_facts` never checks a fact against its record line.**
Tests lines 131-134: the record line is checked only for being non-empty; the pattern is matched
against the capture alone. A fact citing a wrong line passes: probe P5, "a wrong citation (EXP-0031
line 1) passes the non-empty check: True '# EXP-0031: Cycle 2 self-improvement ...'". I read all 17
cited lines (P5 prints them). 16 support their pattern; one does not fully (V12).

**V3 (medium). The run-time masks and `out_masks` are untested; a registry that masks everything
passes every test.**
Grep of the tests for `out_masks|SCORED_AT|ITEM_SECONDS|SOURCES_|WROTE_PATH`: no hit. Probe P4
replaced every case's non-empty `masks`/`out_masks` with `(?s)\A.*\Z` -> "x" (hides the whole
output): "tests run 23 failures 0 errors 0". P4b: in a copy of the tree with REV-0002-result.json's
`"states_value_true": 24` changed to 25, that broken registry says `match` for EXP-0035/batch and
the real one says `differs`. Also `test_generator_time_mask` (lines 146-150) passes for a broader
mask `\d+ entries, \d+\.\d+ s$` that hides the entries count (P3: "hides 7094 vs 9999 entries:
True"), because both test strings have the same count.

**V4 (medium). `run_case` reads the committed file after the driver has run, in the same tree.**
Lines 265-278 and 290-291: non-sandbox cases run with `cwd=root`, and `root / case.stdout` /
`root / case.out` are read only after the subprocess returns. A driver that rewrites its committed
output compares with itself. Probe P2 (fake driver writes "forged" to want.txt and prints "forged";
the committed file said "hello"): "status: match | file now: forged". No registered driver does this
with its registered arguments today (I grepped every write in the drivers: all are behind `--out`,
`--json`, `--pin`, `--write-js-cases`, or go to temp dirs), so it is latent, but nothing guards
cases added in Cycle 4: no test runs a real case and checks the tree afterwards, and
`test_output_files_go_to_a_temporary_path` only looks at `--out`/`--json` flags. Reading (or
hashing) the committed files before the run, or running every case in a copy, closes it.

**V5 (low). "needs local transcripts" hides a missing committed file, and the CLI exits 0.**
Lines 251-255 check `needs_local` before the expected files exist; `FAILING` (line 49) leaves out
LOCAL. Probe P1: a needs_local case whose expected file is missing reports "needs local transcripts"
("LOCAL in FAILING: False"). On the real case (probe 2, `s45_rev_probe2.txt`), in a copy of the tree
with `research/experiments/EXP-0031/standing.json` deleted: "default run: needs local transcripts |
failing: False"; only `--local` gives "no expected output". So a default run exits 0.

**V6 (medium). EXP-0031's registered output is not in the registry.**
ADR-0005 §9 lines 350-351: "EXP-0031's token readings and `exp_0022.py` read the local, uncommitted
transcripts. The harness reports those as 'needs local transcripts'." The registered run (EXP-0031
line 256) is `exp_0022 --cycle 2 --out research/experiments/EXP-0031/results.json`. Harness lines
164-172 have cases only for exp_0031_mutations, _standing, _stale_check and _ledger_check; there is
no case for `exp_0022`/`results.json`, not even as LOCAL. The default summary ("30 cases: 27 match,
3 needs local transcripts") does not show that the record's main result is unchecked.

**V7 (medium). It compares with the working tree, not with committed files, and records nothing
that ties a result to a commit.**
The docstring (line 19) says "Expected outputs are committed files", but the harness never checks
that an expected file or a driver is tracked and unmodified, and its output has no HEAD or file
hashes. Evidence: today's run reports 27 match while all 15 captures, the harness and its tests are
untracked (`git status --short`: `?? research/reproduce/`, `?? tests/test_reproduce.py`). In Cycle
4's final comparison, a `match` could be against an uncommitted edit of a capture or a driver.

**V8 (low). Some cases do not run the command their record ran (outputs still equal).**
- EXP-0023: record line 53 ran `python3 research/experiments/exp_0023.py`; the harness runs
  `-m research.experiments.exp_0023` (line 119).
- EXP-0031/standing, stale-check, ledger-check: the records' commands (EXP-0031 lines 257-258 and
  279) have no `--sessions`; the harness adds `--sessions 25-35` (line 62). Line 261 ("read sessions
  25 to 35") supports the value, and `--local` gives 4 match.
- EXP-0024/heldout and /dev: the records wrote the files with `--out` (EXP-0024 lines 1277-1278 and
  1441-1442); the harness compares stdout instead. exp_0024_report prints the same text it writes
  (exp_0024_report.py lines 483-486), so this is equivalent.
Every other case's command and target agree with its record (EXP-0026 l.70, EXP-0030 l.106/113-114,
EXP-0032 l.96/143, EXP-0033 l.108-111, EXP-0034 l.615/932/933, EXP-0035 l.22/59, EXP-0036 l.34/48).

**V9 (low). `--capture` checks nothing but the exit code.**
Lines 322-335: it writes the stdout capture without comparing the case's `out` file (EXP-0036/sizes
also has `out`) or checking that a sandboxed file is unchanged (EXP-0028/cases, EXP-0029/cases), and
it does not catch `TimeoutExpired`. With `--force` a capture can be taken from a run that `run_case`
would call `differs`. No test captures a sandbox case, so removing the `if case.sandbox:` block in
`capture` (lines 325-327) passes all tests and would run the case writers in the real tree. Probe 2
ran the suite with that block removed: "tests run 23 failures 0 errors 0".

**V10 (low). The quote matcher reads every "..." as a wildcard, including literal ones.**
Tests lines 33-48. EXP-0036 lines 53 and 55 (h02-k6) contain the driver's own literal "..." around
the hash, so those characters go unchecked. EXP-0028 line 282's elision leaves three fields of the
"with guard" dict unlinked, including `'packets with a misreported reference': 0` and
`'references to a workspace concept not carried': 107` (capture line 2). The ADR (line 538-539)
accepts this elision; I record it because those are result fields.

**V11 (low). Some links are nearly vacuous.**
- EXP-0028/cases and EXP-0029/cases (lines 151-158) are linked only by `"added": []`, cited to
  ADR-0005 line 540 (session 39's Review, not the records). It would hold for any run that adds
  nothing. The captures' other figures (`"cases": 17, "rejects": 54, "accepts": 2`) are unlinked.
  The sandbox comparison is a real check; the capture link is not.
- call-costs: rows EXP-0003 to EXP-0021, "smoke" and "total" are unlinked. The total can be derived
  from records (EXP-0024 l.1275: 1,731 calls, USD 18.62; plus EXP-0034 l.906-908: 393, 8.91; gives
  2,124 and 27.53, as captured).
- EXP-0031/mutations: `"killed": "36/36"` and `"10/10"` do not check which module each belongs to,
  or the record's "none of them by a load error" (line 250).

**V12 (low). One fact cites a line that does not state it.**
Line 146-148: the EXP-0028/mutations fact cited to EXP-0029 line 108 requires "with a budget 0" for
all four arms. Line 108 says only "- all 20 EXP-0024 packets load." "none with a budget" is at lines
88-89, about the earlier run before the new cases. The pattern is stricter than the record, so this
is a citation error, not a false match.

**V13 (low). Two cases need full git history.**
exp_0028_mutations.py lines 37-38 and exp_0028_defect_rate.py line 11 read `git show dc39ecb:...`.
In a shallow clone or an exported tree, EXP-0028/mutations and EXP-0028/defect-rate give `error`.
The harness docstring says only "from committed files".

**V14 (low). Text comparisons decode with errors="replace".**
Lines 245-246, 277-278, 286-287: stdout and `out_masks` comparisons decode both sides with
"replace", so two different invalid UTF-8 sequences compare equal. Only the unmasked `out` branch
(line 290) is byte-exact. Theoretical: no current output is non-UTF-8 (all match).

**V15 (low). call-costs will differ after any new model experiment.**
The call-costs case is a snapshot of every experiment's costs. Cycle 4's model runs will add a row
and turn it `differs` without any regression; the harness cannot tell growth from change.

**V16 (low). Out-only cases never compare stdout, even where the record quotes it.**
Lines 282-292 compare only the `out` file when `stdout` is empty. EXP-0035 line 23 quotes
batch_score's stdout ("outcome failed: 60 items; false readings 32, contract violations 0, faults
0; recovered 22 of 24; v1 reads with states_value false 0"), but case EXP-0035/batch (lines 189-191)
has no `stdout`. The result file carries the same figures, so this is low. Related: EXP-0035/batch
depends on the clock through the 1 s fault rule (batch_score.py lines 142-148; record line 39). A
slow run changes the unmasked `fault` field and gives `differs`. That is a possible false
`differs`, not a false `match`.

## Questions with no finding

- **Q1 (false matches) with today's registry: none active.** Each mask is as narrow as its field in
  the current files: `SCORED_AT` needs the 1-space top-level key; `ITEM_SECONDS` only meets the
  per-item rows `batch_score.py` line 143 writes; `SOURCES_HEAD`/`SOURCES_LEDGER` leave the `code`
  and per-session transcript hashes unmasked (standing.json lines 423-434, stale_check.json lines
  118-129, ledger_check.json lines 139-149). The risks are structural (V4, V5, V14).
- **Q2 (commands and targets): no wrong target.** Only the invocation differences in V8.
- **Q4 (tree safety): none.** Full run, `--local` run and `--capture` left the tree as it was,
  apart from the Developer's concurrent edits. The sandbox works: `CASES` resolves from `__file__`
  (exp_0027_packet_conformance.py lines 28-29), so the case writers write to the copy.

## Developer's response (runner session 45, 11:25Z to 11:30Z)

The Reviewer's report arrived at 11:24Z: 16 findings, 161,322 subagent tokens, 89 tool uses,
666 s. Above is its findings file, copied unchanged from `orchestrator/state/s45_rev_findings.md`.
Line numbers above refer to the harness version it read. Every fix has a test, and
`research/experiments/exp_0037_mutations.py` undoes each fix in a temporary copy to show that the
tests catch it.

| Finding | Disposition |
|---|---|
| V1 | Fixed in part. EXP-0027/mutations is linked by facts for the 5 table rows that still agree (EXP-0027 lines 126 to 128, 130 and 131). Its `note` names the 2 rows that differ (lines 129 and 132). A new test requires every capture to have a quote or a fact. |
| V2 | Fixed. A fact is (record, line, witness, pattern). The witness must be text on the cited line, and every number in the witness must appear in the pattern's match in the capture. |
| V3 | Fixed. Each mask has a test that it hides its field and not a change elsewhere on the line. The number of lines each case's masks change in its committed output is pinned (1, 1, 61, 2, 2 and 1). EXP-0035/batch's `states_value_true` change is caught with the real masks. The masks are narrower: `ITEM_SECONDS` and the EXP-0031 masks now need their exact indentation. |
| V4 | Fixed. The committed files are read before the driver runs, and a driver that changed one makes the case differ. |
| V5 | Fixed. A missing committed file is reported before "needs local transcripts". |
| V6 | Fixed as a status. EXP-0031/results (`exp_0022`) is a case with status "not reproducible". Rerun on sessions 25 to 35, it drops sender 35's pair: the registered run read session 35's handoff files from disk, and later sessions overwrote them. Its `matched_sender_ratio_median` is 1.4409 against 1.7493 registered. |
| V7 | Fixed. The CLI prints the git HEAD and lists every compared file, driver or harness file that git reports as untracked or modified. `--require-committed` makes any of them a failure. |
| V8 | Recorded. Each such case has a `note` (EXP-0023's script form, EXP-0024's `--out`, EXP-0031's `--sessions 25-35`). |
| V9 | Fixed. `--capture` uses the same run as `run_case`. It writes nothing on an unexpected exit, a timeout, an output file that differs from the committed one, or a changed sandboxed or committed file. |
| V10 | Fixed. A quote is (record, first, last, elide). Only EXP-0028's lines 281 to 283 elide, and a test pins that, so EXP-0036's literal `...` is matched literally. |
| V11 | Fixed in part. The case writers are also linked to EXP-0029's line 312 (17 cases, 54 rejects, 2 accepts). EXP-0031/mutations is linked to line 248 (36 then 10 kills, in that order) and line 250 (no load error). The call-cost rows of Cycle 1 experiments stay unlinked. |
| V12 | Fixed. Line 108's pattern no longer requires "with a budget 0". |
| V13 | Recorded in the limits: EXP-0028/mutations and /defect-rate need the full git history. |
| V14 | Fixed. Text is decoded with `surrogateescape`, so different invalid bytes stay different. Comparisons without masks are byte for byte. |
| V15 | Recorded in the case's `note` and the limits. The facts keep holding as the table grows. |
| V16 | Fixed. EXP-0035/batch has a stdout capture, quoted at the record's line 23. The 1-second fault rule is recorded in the case's `note`, since the evaluator is not the harness's to change. |

## Second review (runner session 48)

- Brief: `research/experiments/EXP-0037/review2_brief.md`, sha256
  `bd3b06ab901c3152db3dc341cf8de50ea77b98011e13afd3a48c2ddc1d88bada`, hashed at 13:15:27Z.
- Reviewer: a fresh general-purpose subagent, launched just after 13:15:27Z with a 13:52Z
  deadline. It reported at 13:26Z: 652 s, 68 tool uses, 161,318 tokens (the Agent tool's report;
  the ledger misses it). It made no model call, edited no tracked file, and did not read the
  record or the cycle report. Its scratch files are `orchestrator/state/s48_r37_*` (git-ignored).
- Independence: partial (same model family as the Developer, different prompt and inputs).

**What it ran.** `python3 -m research.reproduce`: 34 cases, 30 match, 3 needs local transcripts,
1 not reproducible, 3 uncommitted inputs (the session's). `python3 -m unittest tests.test_reproduce
tests.test_exp_0037_mutations`: 35 OK. `python3 -m research.experiments.exp_0037_mutations`: 10
mutations, 10 caught. `--only EXP-0031 --local`: 4 match. `--capture` wrote nothing. Tree safety:
`git status --short` after all of it matched its baseline, apart from one new Developer test file.

**Findings** (its words, shortened; line numbers in `research/reproduce/__init__.py` unless named):

| Id | Sev | Where | Finding |
|---|---|---|---|
| W1 | medium | l.240-241 | call-costs cannot be frozen: its own note plans a re-capture with `--force` as the table grows, which a frozen sha256 forbids. Its links cover 7 of 22 lines; 167 of 186 digit runs can change with every link holding. |
| W2 | medium | l.171-174 | EXP-0027/mutations is linked to 5 of 63 lines (146 of 151 digit runs unchecked), and its note's reason for the 2 rows that differ from the record is wrong: adding cases cannot turn row 132's "5" into "1 mismatches; first: crash PacketError ... packet choice 10"; packet choice 10 is later code (`git grep -c "choice 10" dc39ecb -- docs tbs` finds nothing; HEAD has it in `tbs-0.2.md` and `tbs/packet02.py`). |
| W3 | low | l.138-140, 196, 203 | The case writers' counts cite EXP-0029 line 312, which reports `exp_0027_packet_conformance`'s output, not the case writers'; `"added": []` cites ADR-0005 line 540, not a record. |
| W4 | low | tests l.151-152 | A witness with no number makes V2's number rule vacuous ("EXP-0024 packets load" drops line 108's "20"); the l.250 pattern matches the empty string. |
| W5 | medium | l.385, 390-392 | A run can change a tracked file the case does not list and still report `match` (probe P1). Latent: the drivers it checked write only to their output path or the sandboxed file. |
| W6 | medium | `__main__.py` l.56-58 | The CLI has no tests: a `main()` that never fails, without `--require-committed`, passes all 35 tests (probe P6). |
| W7 | medium | l.452-463 | "uncommitted inputs" leaves out the modules a driver imports and the records the links cite (EXP-0041's driver imports the untracked `render_batch_v3.py`; limited there because `rev7.json` embeds the scorer's sha256). |
| W8 | low | tests l.152 | The number check is a substring test (witness "2" matches "12 mismatches"). |
| W9 | low | l.378-379 | `not reproducible` hides a missing committed file, and the status is not failing (test l.321 pins it). |
| W10 | low | l.439 | `capture` raises FileNotFoundError if a driver deletes a committed file. |
| W11 | medium | registry links | Wrong captures pass the links: EXP-0031/mutations with a mutant set to `killed: false`, or holding only its two summary strings; EXP-0027/mutations with a row changed from 4 to 0; EXP-0027/conformance with rejected 54 changed to 50. |
| W12 | low | l.215-218 | V6's rerun figure 1.4409 has no output file behind it (the registered 1.7493 and the handoff read check out). |
| W13 | low | l.266-278 | The new cases repeat V16: EXP-0041's record quotes stdout, but only `rev7.json` is compared (its printed lines are pinned by `tests/test_exp_0041_rev7.py`, not by the harness). |
| W14 | low | docstring, l.178-193 | V13's need for the full git history is not stated in the harness. |
| W15 | low | `exp_0037_mutations.py` l.87 | The mutation check counts any non-zero exit as caught; V12's fix has no test. |

False matches (question 2): none active. The masks change only times, the temporary path, the
HEAD and the ledger hash, and the three new cases are compared byte for byte.

**Per first-review fix:** V1 partial, V2 partial, V3 holds, V4 partial, V5 holds, V6 holds, V7
partial, V8 holds, V9 holds, V10 holds, V11 partial, V12 holds, V13 partial, V14 holds, V15 holds,
V16 holds.

**Captures, fit to freeze:**
- fit: EXP-0023, EXP-0025, EXP-0027_fingerprint, EXP-0028_defect-rate, EXP-0028_cases,
  EXP-0029_mutations, EXP-0029_sweep, EXP-0029_cases, EXP-0035_batch, EXP-0036_sizes,
  EXP-0036_h02-k6;
- fit but loosely linked (right today; links pin only some figures): EXP-0027_conformance (3 of
  11), EXP-0028_mutations (25 of 56), EXP-0031_mutations (4 of 108; all 46 rows say killed);
- not fit: EXP-0027_mutations (W2) and call-costs (W1; its content is right today: 2,124 calls
  and USD 27.53 match the records' sums).

## Response to the second review (runner session 48)

- **Frozen:** the 11 captures found fit, at 13:27:00Z
  (`orchestrator/state/s48_make_freeze_captures.py`). Their sha256 equal the record's captures
  table (`EXP-0037-reproduction-harness.md` lines 294 to 309). `research/frozen.json` now has 155
  entries, and `python3 -m research.frozen check` gave `ok: 155 entries, 0 problems`.
  `tests/test_frozen_registry.py` lists them; with `tests.test_reproduce`, 46 tests OK at
  13:27:16Z.
- **Not frozen:** the three loosely linked captures (until their links pin their figures, W11)
  and the two that are not fit (W1, W2).
- **W6 answered by tests** (13:37:50Z): `tests/test_reproduce_cli.py` has 6 tests, which ran
  OK. They check the exit status for each status, `--require-committed` with uncommitted inputs
  and with an unknown git status, and the printed lines. A mutation check is part of the file:
  each of three CLI mutants fails at least one test. The mutants are a `main()` that never fails
  (probe P6), one without the `--require-committed` branch, and one where an unknown git status
  passes. A first run of the same check as a scratch script
  (`orchestrator/state/s48_make_cli_mut.py`) gave 1, 2 and 1 failing tests. The harness code is
  unchanged.
- **Not fixed in session 48:** W1 to W5 and W7 to W15. The harness is a tool fixed in place, and
  session 48 gave its time to EXP-0042's freeze. The order of use: W5 (compare the tracked tree
  before and after each case), W11 and W2 (tighter links, and a corrected note for
  EXP-0027/mutations), W9 and W10, then the low ones.

## Response to the second review, continued (runner session 49)

Fixed in place, from about 13:49Z, after EXP-0042's run. No capture was re-captured, and no
frozen file was edited. Each fix has a test, and `research/experiments/exp_0037_mutations.py`
undoes each fix in a temporary copy (the mutants are listed by finding id there).

| Finding | Disposition |
|---|---|
| W5 | **Fixed.** `run_case` and `capture` hash the whole tree before and after the driver runs (`tree_files`: every file git tracks and every untracked file it does not ignore; without git, every file outside `.git` and `__pycache__`). A file changed, added or deleted while the driver ran makes the case differ (or, in `capture`, stops it), named in the detail; an error's detail names it too. Measured cost: 677 tracked files, 15.7 MB, hashed in about 0.07 s. Consequence, stated in the docstring: do not edit the tree while the harness runs, or the running cases differ (a false differs, never a false match). Tests: `test_a_driver_that_changes_another_file_differs` (without git), `..._with_git` (tracked, untracked and ignored files), `test_tree_changes`, `test_capture_checks_the_tree`. |
| W9 | **Fixed.** A missing committed file is reported before `not reproducible` (and before `needs local transcripts`, as V5 did), so a lost file fails. `not reproducible` itself stays non-failing: EXP-0031/results is a recorded, explained status. Test: `test_unreproducible_with_a_missing_file_is_missing` (the old test now gives the case an existing file). |
| W10 | **Fixed.** `capture` checks that each committed file still exists before reading it, so a driver that deletes one is reported (`changed ...; not captured`) instead of raising `FileNotFoundError`. Test: `test_capture_checks_the_tree`. |
| W2 | **Note corrected** (the links are unchanged). `python3 research/experiments/EXP-0037/w2_history.py` (written this session; it extracts committed trees with `git archive` into temporary folders and runs `exp_0027_mutations` there, whose file has not changed since dc39ecb) printed, at 13:57Z: at dc39ecb, 2 and 5 mismatches, as the record's table says; at 3c32f4b (session 31), 4 and "1 mismatches; first: crash PacketError ... a known gap"; at f222b04 (session 32) and HEAD, 4 and 1 with the message naming packet choice 10; HEAD's code with dc39ecb's cases file, 2 and the crash. So the record was right at its commit; line 129's row changed because session 31 added cases, and line 132's row changed with session 31's code, which refuses a packet the receiver would read differently. The reviewer was right that adding cases cannot explain row 132. The case's `note` now says this. EXP-0027/mutations' rows at 4 and 1 stay unlinked (no record states them), so the capture stays unfrozen. |
| W11 | **Fixed for three of the four probes.** A new link kind, `Case.counts` (record, line, witness, regex, n: the regex must match exactly n times, and n is a number on the cited line): EXP-0031/mutations must hold exactly 46 `"killed": true` rows (EXP-0031 line 249, "It kills all 46"). EXP-0027/conformance gains four facts on EXP-0029 line 312 (`expect_equal` 17, `round_trips` 17, `rejected` 54, `accepted` 2): `exp_0027_packet_conformance.check` counts each of them unless it records a mismatch, and line 313 says there were none. `test_wrong_captures_fail_the_links` checks that the reviewer's wrong captures now fail (P5a, a mutant set to `killed: false`; P5b, only the two summary strings; P5d's two changes, `rejected` 54 to 50 and `round_trips` 17 to 0, each alone), and one more (`accepted` 2 to 1), and that every real capture passes. Not fixed: EXP-0027/mutations' row at 4 (W2). |
| W1 | **Fixed without a re-capture.** EXP-0042's 192 calls added a row to `call_costs`' table, and the harness run at 13:58:22Z to 13:59:34Z gave call-costs `differs` (line 20: the new EXP-0042 row), as W1 and W15 predicted. `call_costs` gained `--through EXP-NNNN` (only the folders up to that one), the case runs it with `--through EXP-0034`, the horizon of the table its record reported, and its output is byte-identical to the committed capture (`git diff --no-index`: no difference). Test: `tests/test_call_costs.py`'s `test_through_reads_only_the_folders_up_to_the_named_one`, and call-costs is now one of the fast real cases. The capture could now be frozen; it is not frozen in this session. |

**Mutation check.** `python3 -m research.experiments.exp_0037_mutations` now holds 18 mutants:
the first review's 10 (V5's old text was updated to the reordered checks) and 8 for this
session's fixes (W5 three, W9, W10, W11 two, W1). Run at 14:02Z to 14:06:25Z: `18 mutations, 18
caught, 0 survived`, each caught by the tests named above (an earlier run at 13:57:59Z, before
the W11 and W1 mutants, gave 15 of 15). `tests/test_exp_0037_mutations.py` now accepts W ids.
Tests: `python3 -m unittest tests.test_reproduce tests.test_reproduce_cli tests.test_exp_0037_mutations`
ran 48 tests OK at 14:02:00Z; `tests.test_call_costs` 11 OK.

Not fixed in session 49: W3, W4, W7, W8 and W12 to W15 (all low except W7, medium), and the
loosely linked captures' freeze.

## Response to the second review, continued (runner session 50)

Fixed in place from about 14:31Z, after session 50's step-0 harness run (14:28:30Z to 14:29:42Z on
the clean tree at `1581a0f`: `36 cases: 32 match, 3 needs local transcripts, 1 not reproducible`,
`uncommitted inputs: 0`, exit 0). No capture was re-captured and no frozen file was edited; three
stdout captures are new (W13). Each code fix has a test, and
`research/experiments/exp_0037_mutations.py` undoes each one in a temporary copy.

| Finding | Disposition |
|---|---|
| W7 | **Fixed.** `inputs(case)` lists the tree files a case's result rests on, as far as the sources show: its compared files; its driver and every tree module the driver's source imports, directly or through other tree modules, with each package's `__init__.py` on the way (`imports`); each string constant in those sources that is a dotted module name or a "module:attribute" spec (an argparse default such as `research.benchmarks.checker_v2`, or EXP-0041's `RENDER`); each argument that is a tree file or a module name; its record; and each record its links cite. Sources are parsed with `ast`, never imported. `uncommitted()` checks the union with the 2 harness files: 149 files for the 36 cases, from 84 parsed sources, in about 0.55 s (before: the compared files, the drivers and the harness files). EXP-0041/rev7's list now holds `research/review/render_batch_v3.py` (the review's example) and `tbs/candidates/render02_values_0_2.py`. Not found: a data file the code opens by a path it builds (EXP-0042's `runs/` files, read by `exp_0042 analyse`), and a module named only in a data file (a batch file's render spec). Tests: `test_inputs_hold_imported_modules_and_cited_records` (every registry case, and five named inputs), `test_imports_follow_the_source`, and `test_uncommitted_lists_imported_modules_and_cited_records` (in a committed temporary repository, a changed imported module, string-named module, argument module, cited record and data argument are listed; a changed module that is no input, and a new file, are not). |
| W8 | **Fixed** (in the tests). `numbers_hold`: each number a witness states must be a whole number of the match, so a witness "2" no longer matches "12 mismatches". The number pattern now takes a comma only before a group of three digits, so `"rejects": 54,` holds 54 (the old pattern read "54,"). Every existing fact passes the stricter rule. Test: `test_numbers_are_whole`. |
| W4 | **Fixed.** (1) `NUMBER_FREE_FACTS` in `tests/test_reproduce.py` pins the 6 facts whose witness states no number, each with why it still pins something; a new one fails `test_number_free_facts_are_pinned` until it is added. (2) Line 108's "all 20 EXP-0024 packets load" is checked as the sum of the four arms its pattern pins (2 + 2 + 8 + 8, each "packets N load N"): `test_line_108_total`. (3) Line 250's absence check, which an empty capture passes, has a partner: a second count on EXP-0031/mutations requires 46 rows in which `"load_error": null` comes just before `"killed": true` (line 249's 46 with line 250's "none of them by a load error"). `test_wrong_captures_fail_the_links` gains two captures: every mutant row's `load_error` removed (only the new count catches it), and a 47th `"killed": true` outside a row (only the first count does). |
| W3 | **Linked through the file.** `test_case_writers_count_the_conformance_file`: both case-writer captures equal `{"added": [], "cases": 17, "rejects": 54, "accepts": 2}` built from the committed `packets-0.2.json`'s list lengths, and EXP-0029 line 312 states the same three counts. So line 312 (`exp_0027_packet_conformance`'s run) and the captures count one file. The `"added": []` fact stays on ADR-0005 line 540, session 39's account of running both writers, which is the only record of their output once nothing was left to add. No mutant: the fix checks data, not code. |
| W12 | **Fixed.** `python3 -m research.experiments.exp_0022 --cycle 2 --sessions 25-35 --out ...` was rerun at 14:42:42Z (2 s): `matched_sender_ratio_median` 1.4409, matched senders 26, 28, 30, 32 and 34. The registered `EXP-0031/results.json` has 1.7493, with sender 35 too. The output is committed as `research/experiments/EXP-0037/exp31_rerun_s50.json` (29,813 bytes, sha256 `54d00a22798e6c6a856558c4ec512f01282e99d242dbb47485a139b6353d9e85`; numbers and hashes only, the longest string a 64-character sha256). The case's reason names it, and `test_unreproducible_figure_has_a_file` checks both figures and the senders against the two files. |
| W13 | **Fixed.** EXP-0039/sizes, EXP-0040/sizes and EXP-0041/rev7 now also compare their stdout, with new captures written by `--capture` at 14:47:15Z (each from a run whose output file equalled the committed one and whose tree was unchanged), linked by quotes: EXP-0041 lines 128 to 130 (the whole stdout), EXP-0040 lines 80 to 83 (its last 4 lines), and EXP-0039 lines 50 to 72 as 7 runs of consecutive printed lines, since that block leaves some lines out (its line 75 says which). EXP-0042's record quotes no printed block. The captures are not frozen; they have had no review. |
| W14 | **Fixed** (docstring). "From committed files" means committed with their history: EXP-0028/mutations and /defect-rate read `git show dc39ecb:...`, and give `error` in a shallow clone or a tree without `.git`. |
| W15 | **Fixed.** `verdict` counts a mutant as caught only when a named test fails. A test module that does not load (`unittest.loader._FailedTest`), a failure that names no test, a timeout, or a mutation whose old text does not occur once is INVALID; a pass is SURVIVED; the check exits 1 unless every mutant is caught. Test: `test_verdict`. V12's fix has a test now: `test_line_108_pins_no_budget` (line 108 states no budget, so a capture with "with a budget 3" still passes it), and a V12 mutant restores the old pattern. |

New captures (sha256):

| File under `research/reproduce/expected/` | sha256 |
|---|---|
| `EXP-0039_sizes.txt` (4,457 bytes) | `dc2f72bf4deb3b3575d4c1148c65f27712f969027f168f1d7ef7775269292700` |
| `EXP-0040_sizes.txt` (5,870 bytes) | `ea8ef4fa025dec94b9f4055eae54a6ab4d47ef3798ac10f1cfdf80ebec3abd52` |
| `EXP-0041_rev7.txt` (346 bytes) | `86a72de14476d32ab112500039f58e4b9c807f79b15709d98c2c42337d062d90` |

**Mutation check.** The mutation list now has 29 mutants of the harness (the earlier 18; W7 six,
W4, V12, W12, and W13 two) and 3 of the tests' own rules (`TEST_MUTATIONS`: W8 two, W4). A first
run before the W12 and W13 changes (14:39:44Z to 14:46:41Z, 26 + 3 mutants) printed `29
mutations, 29 caught, 0 survived, 0 invalid`, each mutant failing the test written for it (for
example W7's string-constant mutant failed `test_imports_follow_the_source`,
`test_inputs_hold_imported_modules_and_cited_records` and
`test_uncommitted_lists_imported_modules_and_cited_records`; W8's substring rule failed
`test_numbers_are_whole`). The final run, with all of them (14:47:56Z to 14:55:43Z, 29 + 3
mutants), printed `32 mutations, 32 caught, 0 survived, 0 invalid`. W12's mutant failed
`test_unreproducible_figure_has_a_file`, and W13's two failed `test_every_capture_is_linked_to_its_record`
and `test_every_capture_belongs_to_one_case`.

Tests: `python3 -m unittest tests.test_reproduce tests.test_reproduce_cli tests.test_exp_0037_mutations`
ran 58 tests OK at 14:47:46Z.

Not done in session 50: the freeze of the loosely linked and the new captures, and a review of
sessions 49 and 50's fixes. The limit of W7's fix is stated above.

## Third review (runner session 51)

- **Brief:** `research/experiments/EXP-0037/review3_brief.md`, sha256
  `f752f11fcb2edd4877b1d428e9b3ef47ff551c06d5177f6ddeb734f70fe74195`. The file was written at about
  15:24Z, after the launch, and copies the Agent call's prompt word for word.
- **Scope:** sessions 49 and 50's harness changes (`git diff 08bedcc 5dec306`), against W1 to W15.
  The Reviewer was to form its own view of each W before reading the Developer's responses.
- **Reviewer:** a fresh general-purpose subagent, launched at about 15:11Z with a 15:50Z deadline.
  - It was told not to run `research.reproduce` or `tests.test_reproduce` on the live tree, since
    the Developer was writing files (W5).
  - Its scratch files are `orchestrator/state/s51_rev_*` (git-ignored).

**Its view of W1 to W15** (its words, shortened), formed before it read the responses and then
checked against them. Line numbers are in `research/reproduce/__init__.py` unless named.

| W | Verdict | Evidence |
|---|---|---|
| W1 | partly | `--through EXP-0034` stops the growth; a rerun in a temporary copy equals the capture byte for byte. The links are unchanged: an EXP-0003 row changed from 108 to 999, or the total from USD 27.53 to 99.99, still passes `links_hold`. The response says "Fixed" and does not mention the loose-link half. |
| W2 | partly | The note is rewritten and agrees with git history. The links are unchanged: "4 mismatches" or "1 mismatches" changed to "0" still passes. |
| W3 | partly | `test_case_writers_count_the_conformance_file` holds; `"added": []` is still cited to ADR-0005 line 540, as the response says. |
| W4 | fixed | `NUMBER_FREE_FACTS` with `test_number_free_facts_are_pinned`, `test_line_108_total`, and the second count; a row with `load_error` "boom" fails. |
| W5 | fixed for the real tree | There is a gap inside the sandbox copy (R4), and a new false-failure path (R7). |
| W6 | fixed for the run path | 6 tests and 3 CLI mutants; `--capture` and `--list` are untested (R5). |
| W7 | fixed for modules | In a temporary copy with an audit hook, 22 real drivers (27 in a second batch) opened no tree `.py` file that `inputs()` leaves out. Not fixed for data files (R1), ignored inputs (R2) or deleted inputs (R3). |
| W8 | fixed | `numbers_hold`, `test_numbers_are_whole` and two test-rule mutants. |
| W9 | fixed | A missing file is reported first (`test_unreproducible_with_a_missing_file_is_missing`); "not failing" is kept by decision. |
| W10 | fixed | `test_capture_checks_the_tree` and the W10 mutant. |
| W11 | partly | As the response says, three of the four probes. The EXP-0027/mutations row changed from 4 to 0 passes. So do rehashed 32 to 0, pinned_equal 17 to 0, EXP-0031's baseline failures 0 to 5, and a mutant with `"applied": false`. |
| W12 | fixed | `exp31_rerun_s50.json` is committed with the stated size and sha256; `test_unreproducible_figure_has_a_file`. |
| W13 | fixed | Three captures with the stated sha256. EXP-0042/analysis prints the same JSON it writes, so it has no stdout gap. |
| W14 | fixed | The docstring states it, and the drivers' git use agrees. |
| W15 | fixed | `verdict()` and `test_verdict`. A control run of the unmutated copy passes, but the script runs no control itself (R9). |

**New findings** (its words, shortened):

| Id | Sev | Where | Finding |
|---|---|---|---|
| R1 | medium | l.625-641, l.30-35 | "uncommitted inputs" lists no data file that a driver opens by a path it builds, and that is almost every data input. Real drivers in a temporary copy, under an audit hook, used tree files `inputs()` does not list: 172 for call-costs, 51 for EXP-0042/analysis (its `runs/*.json`), 40 runs files for EXP-0034/heldout, the conformance file for EXP-0027/conformance and /mutations, REV-0007's batch for EXP-0041/rev7, `research/benchmarks/data/*.jsonl` and `tbs/candidates/det_v2p_unicode.json` for EXP-0026, and `orchestrator/checkpoints/bootstrap_handoff.json` for EXP-0023. A synthetic untracked `runs/data.json` gives `match` with no uncommitted input. The limit is documented, but not its scale. |
| R2 | low | l.648-656 | An input in a git-ignored path is listed by `inputs()` but never reported, because `git status --porcelain` omits ignored files. Latent: no real input is ignored today. |
| R3 | low | l.648 | `if (root / p).exists()` drops deleted tracked inputs: a deleted record, or a deleted lazily imported module, gives `match` with no uncommitted input. |
| R4 | low | l.441-468 | A sandboxed driver may change or delete any other file of its copy, and the case still matches: W5's tree hash covers only the real tree. Latent. |
| R5 | low | `__main__.py` l.37-40 | `--capture` exits 0 when every capture is refused. It predates the fixes, and W6's tests do not cover it. |
| R6 | low | l.561-567 | `module_file` prefers `x.py` over `x/__init__.py`, where Python imports the package. No such clash exists in `research/` or `tbs/` today. |
| R7 | low | l.483-493; `tests/test_reproduce.py` l.652-657 | Because of W5, `test_fast_cases_match`, and so the full suite and the unit_tests gate (`gates/gates.py` l.115-118), fail if any tracked or unignored file changes while its real cases run. Found by reading the code; not probed on the live tree, which the brief forbade. |
| R8 | very low | l.656 | `uncommitted()` returns git's quoted form of a path with a space (`"my rec.md"`). It affects display only. |
| R9 | low | `exp_0037_mutations.py` l.177-188 | The script runs no control of the unmutated copy, so a baseline failure would make every mutant "caught". `verdict()` also counts an ERROR in `setUpClass` as caught. Today's control passes. |

*(This table was copied from the Reviewer's findings file at about 15:28Z. Its final reply is
reconciled below.)*

**The final reply** came at about 15:30Z: 1,157 s, 108 tool uses and 264,990 tokens (the Agent
tool's report; the ledger misses it).
- It keeps the ids R1 to R9 and every verdict above.
- **It adds three things:**
  - **R7 is reproduced in a temporary copy** (`orchestrator/state/s51_rev_r7.txt`). A quiet run of
    `test_fast_cases_match` gives exit 0, OK. The same run, with an unrelated docs file appended
    meanwhile, gives exit 1, `AssertionError: 'differs' != 'match'`. This is a false failure,
    never a false match, and nothing warns about it for the suite.
  - **W11:** `pinned_equal` set from 17 to 0 contradicts "17 cases, no mismatches" under `check()`
    lines 189 to 195, yet it passes.
  - **The mutation check, rerun in its copy,** printed `32 mutations, 32 caught, 0 survived, 0
    invalid`. Each mutant was caught by the test the response names.
- It ran nothing against the live tree. The files under review were unchanged from HEAD at 15:26Z.
- **What it did not check:**
  - live match counts;
  - `w2_history.py` (it needs `git archive`);
  - the W12 rerun (local transcripts);
  - the audit hook on EXP-0028/mutations, EXP-0028/defect-rate, EXP-0029/mutations and the
    `--local` cases;
  - W5's timing.

  EXP-0023 and EXP-0031/mutations exited 1 in its copy, so their used-file lists are partial.

## Response to the third review (runner session 51)

None of R1 to R9, and none of the partly fixed W1, W2, W3 and W11, is fixed in session 51. They are
the next session's first task. The suggested order is:
- **R1 (medium):** record the files a driver opens at run time, with an audit hook as the
  Reviewer's probe did, and check those as inputs too;
- then R3, R7 (a warning, or a retry, when the tree changes during the suite's real cases), R9
  (a control run before the mutants) and R5;
- then the loose links of W1, W2 and W11.
