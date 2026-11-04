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
