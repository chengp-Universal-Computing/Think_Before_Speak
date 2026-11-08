# Review: topic `records-s08` (runner session 8's committed records), Cycle 05

## 1. Verdict

**FAIL.** One record says something its source contradicts.
- The AUDIT-0002 addendum says that two of the integrity Reviewer's six `pool.json` mutants get through the repeatable checks. In fact four do, and I reproduced this. One of the four is m6, which rewrites the D-02 note's "NOT APPROVED" as "APPROVED" (F1). Under common brief §4 ("a claim is false") that makes F1 high.
- The rest holds:
  - the 9 records add 808 lines and remove none, and every addition is at the end of its file;
  - nothing proposed is called approved;
  - every review finding has an answer or a stated reason why it is open;
  - the G01 and G10 rows each give one outcome as taskbook §13 defines it, with evidence that supports it;
  - 15 of the 17 earlier problems (K1 to K17) are corrected.
- The other six findings (F2 to F7) are all low: wording and consistency gaps.

## 2. Provenance

- **Briefs.** At 13:10:09Z, `shasum -a 256` printed `2649e1da…1d746` (topic brief) and `b8b31209…1c57` (common brief). Both equal the launch message.
- **Commit.**
  - `git rev-parse HEAD ec49e32c0d` printed `ec49e32c0ddff04ab76c3dfb76de094213372d4c` twice.
  - `1087174` resolves to `1087174e75b08dc759ee4a251197a4d83638cd46`.
  - `runner.log` reads "[2026-11-06T13:07:42Z] integrated: session 8 passed gates; committed ec49e32c0d" and "13:07:44Z pushed: session 8: … = ec49e32c0d (verified)".
- **Clean copy** (`/tmp/claude-501/s09rev-records/tree`).
  - `git ls-tree -r ec49e32` gives 1339 entries, and `find` gives 1339 files, with identical names.
  - `git hash-object` (no `-w`) of every file equals its blob: `mismatches=0`.
  - I wrote nothing there and ran all Python with `-B`.
- **Scratch** (`/tmp/claude-501/s09rev-records/scratch`).
  - `clone/`: a `git clone -q` of the real repository (HEAD `ec49e32`, clean).
  - `draft/`: the eight files at `1087174` with the committed `answers.diff` applied, which is the text the development check read.
- **Reading rule.**
  - I read no `orchestrator/state/handoff*` file.
  - For record 1's P5f citation, I hashed `orchestrator/state/c05/handoff_final.md` and only tested whether its line 88 contains the two quoted strings (`grep -c` printed 1 and 1). None of its text was printed.
  - I read `research/review/c05/session08-answers-check/` (FINDINGS.md, answers.diff) only for A7, after A1 to A6 were done. I read no other `session0*` folder.
  - I read `runner.log` and `run_state.json` read-only.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| A1 | Fidelity to the four reviews | Records 1–9 against each `REVIEW.md` | **What matches:**<br>• **p01:** UNKNOWN; F1 medium; F2–F4 low; P5e and P5f UNKNOWN.<br>• **integrity:** PASS; F1–F9 low.<br>• **proposals:** PASS and G10 PASS; F5 medium plus nine low; the verdict quote "should be fixed before registration".<br>• **vnext-infra:** FAIL; F1, F2 and F6 medium; F3, F4, F5, F7, F8 low; "4 of 30" mutants; "8 headings for 7 facts".<br>• **Last printed times:** 12:24:39Z, 12:25:10Z, 12:25:58Z, 12:29:26Z, equal to each review's end.<br>**What does not:**<br>• AUDIT-0002:98-100 (F1).<br>• INDEPENDENT_REVIEW_C05.md:466 (F2). | **FAIL** (F1) |
| A2 | Other facts | `sed`/`grep` of every cited line; `git show … \| shasum`; `python3 -c` | **P01 and the runner:** P01 README :5, :30, :46 "06:58Z", :50 "06:58:59Z"; index :13, :28; `runner.py:961`, `:1008-1015`; session 3 record :134 "06:55Z to 06:59Z". `handoff_final.md` sha256 = `1b8b955b…85533`.<br>**Integrity records:** FOUNDER_DECISIONS :28-34 and :29; launch :3-4; FINAL :243-247 ("no check covers them") and :286-288; TOKEN_LEDGER_AUDIT :63 and :68-70. Hashes `4db6a948…6cc1fa` and `c45649af…dfdc` reproduce. 2120969836+343337 = 2121313173, which is 35.3552%, printed as 35.4. Both INSTALL.md rewordings are in `16afd47`. `final_report_numbers.py`: `git log dde1634..ec49e32` printed nothing (unchanged).<br>**Preregistration:** lines :90, :107-108, :117-121, :222, :265, :311-312, :349; §12 has items 1–20 (lines 675–763); `sample_size.out` :76 (0.326) and :91.<br>**Context selection and session 6:** `compact_render.py` docstring; taskbook :740, :756-759, :762, :82 ("measured utility"); session 6 record :13, :33, P8 at :108, P19 at :119.<br>**Session 8's own files:** `brief_hashes.txt` (12:09:52Z, five hashes as in record 9). `clean_copy_check.out`: four `MATCH`; the control gives `DIFFER` with 1 missing, 1 different, 1 extra. History diff: 381 = 371 + 9 + 1. Planted-file check: 318 checked, 3 stale, 0 that would load differing code, in all three files.<br>**Gates:** 12:35:10Z–12:40:10Z and 12:48:13Z–12:53:14Z, each "Ran 1570 tests", f1=0.9388, `GATES_EXIT0`.<br>**Runner log:** session 8 at 12:05:15Z, 90 min, `handoff=nl`; session 9 `handoff=tbs`.<br>**Saved replies:** escape "places" 2/2/4/4 (and 2 in FINDINGS.md) equal the lines holding `<`, `>` or `&`. Evidence counts 26/16/16/30 equal the files listed.<br>**R3b arithmetic:** the gaps are 0.0041 and 0.0055, and the largest overstatement is 0.0033.<br>**Minor:** the preregistration table the addendum cites as "lines 314 to 319" is at 315–319 (314 is blank).<br>**UNKNOWN:** Agent-tool durations and tokens, "12:31:46Z", "24 exact replacements", the 13:01:40Z handoff check, the exact phase boundary (it is consistent with `runner.log`). | PASS (items marked UNKNOWN) |
| A3 | Append-only | `git diff --numstat`; `-U0` hunk headers | **Totals:** 66+223+57+32+11+265+64+35+55 = 808 added, 0 removed.<br>**Placement:** each of the 8 changed files has one hunk that starts at its old length + 1 (e.g. `@@ -61,0 +62,55 @@`, `@@ -480,0 +481,66 @@`). Record 9 is a new file.<br>**Markers:** `grep runner:begin\|runner:end` on CYCLE_05 finds none. | PASS |
| A4 | Governance | `grep -i -E 'approv\|registered\|frozen\|decid\|promot\|pin'` over the added lines (`records.diff`) | **"Approved":** every hit reports a review or a check.<br>**New founder items, each under "PROPOSED and PENDING the founder" or "for the founder":** preregistration §12 items 21–26, context selection §7 items 6–7, a revised P01, integrity F9, governance F5.<br>**Field 9 = PASS:** this is the Reviewer decision of taskbook §14, not a founder decision.<br>**G09:** left PENDING. | PASS |
| A5 | Completeness | Every finding against its answer | **p01:** F1–F4, P5e and P5f answered.<br>**integrity:** F1–F9 answered; F5's new script and F8 are marked open.<br>**proposals:** F1–F10 answered.<br>**vnext-infra:** F1–F8 open, with a reason (session08 README :207-209; INDEPENDENT_REVIEW_C05.md :621). | PASS |
| A6 | Wording | Reading against the evidence | F2 to F7 (all low). | FAIL (low only) |
| A7 | K1–K17 | Rebuilt draft against `ec49e32` (`draft_to_commit.diff`, 26 hunks) | See §5. 15 PASS; K3 partly corrected; K7's correction introduced F1. | **FAIL** |
| A8 | G01 and G10 rows | CYCLE_05:518-519 against taskbook :950 and :959 | **G01:** one outcome, "PASS (deterministic check; reviewed)". The evidence is integrity I6, plus the launch refs, which I re-checked (`refs_check.out`):<br>• tags `tbs-cycle-01`…`04`, their `^{}`, and `dev/tbs-autonomous-research` are unchanged;<br>• `main` came from `ls-remote`, and `origin/main` is still `c0982ec`;<br>• `git merge-base --is-ancestor dde1634 ec49e32` exits 0.<br>**G10:** one outcome, "PASS, as taskbook line 959 defines G10". The evidence is the proposals review's G10 PASS. vnext-infra's FAIL is in the evidence column, and F2's dependence on the founder is noted. | PASS |

## 4. Findings

**F1 (high). AUDIT-0002 says two of six mutants get through; four do.**
- **Where.** `research/candidates/AUDIT-0002-values-0.2.md:98-100`: "Two of the Reviewer's six mutants (m1 to m6) get through. m5 … and m2 …. With either, `research.pool check` still prints ok, and the 107 tests still pass."
- **What the source says.** The review's I1c (`research/review/c05/integrity/REVIEW.md:34`) says the pool check "still prints ok for m1, m2, m5 and m6". `integrity/pool_controls.out` shows `ok: 8 candidates, 0 problems`, `exit=0` for those four, and `FAIL … exit=1` only for m3 and m4.
- **Reproduction** (`mutant_tests_all.sh` → `mutant_tests_all.out`, in the scratch clone at `ec49e32`):
  - I rebuilt the mutants with the Reviewer's `pool_mutants.py`. Their sha256 equal the six recorded at the end of `research/experiments/C05/session08/evidence_integrity.txt`.
  - m1, m2, m5 and m6 each give `pool_check_exit=0`, `unittest_exit=0` and "Ran 107 tests … OK".
  - m3 and m4 each give exit 1 for both, with `FAILED (failures=1)`.
- **Why it matters.** The sentence implies that m6 is caught. m6 rewrites the D-02 note's "NOT APPROVED" as "APPROVED", and no repeatable check catches it.
- **What still holds.** The addendum's conclusion ("nothing repeatable protects the note") and its cure (governance F5) still stand.
- **How it arose.** The draft said "The Reviewer made two mutants". K7 called that an undercount and proposed "Two of the Reviewer's six mutants, m5 and m2", on the wrong premise that these are the only two the checks miss. The correction followed K7.
- **Severity.** The claim is false by its own source, so it is high under common brief §4.
- **Fix.** Add a new dated addendum to AUDIT-0002, leaving the text above it unchanged:
  - Four of the six mutants get through both `research.pool check` and the 107 tests: m1, m2, m5 and m6. m6 rewrites this note's NOT APPROVED as APPROVED. Only m3 and m4 are caught.
  - Cite I1c, `pool_controls.out` and this review's `mutant_tests_all.out`.
  - Optionally, extend the summary at `reports/INDEPENDENT_REVIEW_C05.md:470-471` the same way in a dated note.

**F2 (low). File counts misattached.**
- **Where.** `reports/INDEPENDENT_REVIEW_C05.md:466-467`: "The 10 modified files (371 added, 0 deleted) are all named in the cycle report's G01 row."
- **What is wrong.** In I6e (`integrity/REVIEW.md:51`), 371 and 0 are counts of added and deleted *files* ("371 added, 10 modified, 0 deleted"). They are not line counts of the 10 modified files.
- **Fix.** A dated note: "Since `dde1634`, 371 files were added, 10 modified and 0 deleted; the 10 are all named at `CYCLE_05_STABILIZATION.md:210`."

**F3 (low). "No check of their own" is out of date.**
- **Where.** Records 1 to 5 each say their answers "have had no check of their own":
  - P01 README:115-116;
  - AUDIT-0002:88;
  - RECONCILIATION:168;
  - PREREGISTRATION:824;
  - CONTEXT_SELECTION:181.
- **What is wrong.** Records 7 to 9 say a development check of these answers found 17 problems (INDEPENDENT_REVIEW_C05.md:617-620; CYCLE_05:531-540; session08 README §8 and §9). What is still true is that the *corrections* have had no check.
- **Fix.** One dated line per file, or a single note in record 7: "These answers had one development check of an earlier draft (`session08-answers-check`, K1–K17); the corrections have had none."

**F4 (low). Two launch times in one section.**
- **Where.** `reports/INDEPENDENT_REVIEW_C05.md:406` says the Reviewers started "just before 12:10:15Z". Line 413, in the same section, says "started in one message just before 12:10:33Z".
- **What is wrong.** K3's correction fixed :406 and CYCLE_05:490 but not :413. Record 9 §3 (:61-63) states it correctly: launches before 12:10:15Z, then `date -u` printed 12:10:33Z.
- **Fix.** A dated note saying that 12:10:33Z is the session's `date -u` after the launches.

**F5 (low). The second gate run comes before the corrections.**
- **Where.** `reports/CYCLE_05_STABILIZATION.md:541-542` places "Gates again, with the answers in place, from 12:48:13Z to 12:53:14Z" after "Session 8 corrected all 17".
- **What is wrong.** That run ended before the check finished (12:56:02Z), so it gated the *uncorrected* draft. Record 9 :164-171 says so.
- **Effect.** No result changes: the runner gated the committed tree (`runner.log` 13:07:42Z, "session 8 passed gates").
- **Fix.** "…with the draft answers in place, before the corrections; the runner gated the corrected tree at 13:07:42Z."

**F6 (low). Record 9's table leaves out P5f.**
- **Where.** `research/experiments/C05/session08/README.md:180`: the P01 row reads "p01 F1 to F4 and P5e".
- **What is wrong.** It omits P5f, which P01 README:104-113 now answers (from K12) and which record 7 lists (:611). Record 9 was outside the development check's eight files.
- **Fix.** A dated note in record 9.

**F7 (low). The founder list is incomplete.**
- **Where.** `reports/INDEPENDENT_REVIEW_C05.md:600-604`, "For the founder (PENDING)".
- **What is missing.** Founder items that session 8 itself created or named:
  - preregistration §12 items 22–26 (F6) and item 9 (F4);
  - context selection §7 items 6 and 7;
  - vnext-infra F7, which :595 calls "a choice for the founder".
- **Effect.** Each is marked PENDING in its own file, so nothing is decided.
- **Fix.** A dated note that completes the list.

## 5. A7: the earlier check's K1 to K17

| K | Corrected in `ec49e32`? | Outcome |
|---|---|---|
| K1 (high) | Yes: CYCLE_05:502-509 ("through two medium findings"; "A third medium finding, F6, concerns arm A"); the G10 row :519; INDEPENDENT_REVIEW :449 | PASS |
| K2 | Yes: CYCLE_05:499-500, "except one citation (F10)" | PASS |
| K3 | Partly: :490 and :406 now read "just before 12:10:15Z", but :413 keeps 12:10:33Z (F4) | FAIL (low) |
| K4 (high) | Yes: INDEPENDENT_REVIEW :487-491 is one-sided, gives 0.0041 and 0.0055, and matches §5.2:321-322. "(its R3b)" can only refer to R3b's figures, because R3b's own words say "within 0.004" | PASS |
| K5 | Yes: :546-547 | PASS |
| K6 | Yes: INDEPENDENT_REVIEW :499-500; preregistration :803-804 | PASS |
| K7 | Changed as K7 proposed, but the new text is false: a new error (F1) | **FAIL** (high) |
| K8 | Yes: the H15 row (:185); `final_report_numbers.py` is unchanged since `dde1634` | PASS |
| K9 | Yes: RECONCILIATION :178-181, "that part is open" | PASS |
| K10 | Yes, reworded: CYCLE_05:524 and INDEPENDENT :609-610; the session 6 note (:216-217) gives its reason. The reason holds narrowly: the only line citations of that file are :13 and the development check's :208 | PASS |
| K11 | Yes: "(PROPOSED)" dropped from both summaries | PASS |
| K12 | Yes: P01 README :104-113 (hash and line 88 verified); INDEPENDENT :611. Record 9's table lags (F6) | PASS |
| K13 (medium) | Yes: preregistration :813-822 (F3 against §3:107-108; F6; F4, F5, F7, F8; a pointer to the review) | PASS |
| K14 | Yes: CONTEXT_SELECTION :185-187 follows the docstring (`compact_render.py:1-3`) | PASS |
| K15 | Yes: :178-180 | PASS |
| K16 | Yes: one outcome at :519 | PASS |
| K17 | Yes: P01 README :85 | PASS |

All 26 hunks between the checked draft and the commit correspond to K1–K17 or to the new account of the check. The corrections touch no other text. New errors came in through K7 (F1), K3's partial fix (F4), and the newly added paragraph at CYCLE_05:541-542 (F5).

## 6. Commands run (exit codes)

1. `date -u; shasum -a 256` of both briefs: 0.
2. `mkdir -p` scratch; `git rev-parse HEAD ec49e32c0d 1087174`; `git diff --stat`: 0.
3. `git diff --numstat` (records and the whole commit), the `-U0` hunk-header loop, `git show | wc -l`: 0.
4. Clean-copy check: `git ls-tree -r`, `find`, `diff` of the name lists, and a `git hash-object` loop: 0 (`NAMES_MATCH`, `mismatches=0`).
5. `sed`/`grep`/`awk` reads of the cited lines in the clean copy: 0.
   - `grep -rn --include=*.py` failed twice in zsh ("no matches found", exit 1); redone with the Grep tool.
   - My first `.pyc` grep printed a truncated match; redone, and it showed the full line.
6. `shasum` and two `awk 'NR==88' | grep -cF` tests on `handoff_final.md`: 0.
7. `git show dde1634:… | shasum`, `git show 13062db:… | shasum`, and the `python3 -B -c` arithmetic: 0.
8. `git diff -U0 dde1634 16afd47 -- extension/INSTALL.md`; `git log dde1634..ec49e32 -- final_report_numbers…`: 0.
9. Reads of `runner.log` and `run_state.json` (`python3 -I -B`): 0. A grep of `cycles_c05.json` printed nothing.
10. `git diff -U0 … > records.diff` and the governance grep: 0.
11. `git archive 1087174 <8 files> | tar -x`; `shasum answers.diff` (`5520b928…861b`, as recorded); `patch --dry-run` and `patch -p1`: 0. The `diff` per file exits 1 (it differs, as expected); `draft_to_commit.diff`.
12. `git rev-parse` over `preflight_git.txt`'s refs: all SAME except `refs/heads/main`, which is "unknown revision": it is a remote ref from `ls-remote`, and `git rev-parse origin/main` prints `c0982ec…`, unchanged. `git merge-base --is-ancestor dde1634 ec49e32`: 0.
13. `python3 -I -B` escape counts and the context grep: 0.
14. `git clone -q` into scratch; `pool_mutants.py` (`-I -B`): 0. `sh mutant_tests_all.sh`: 0, with the inner exits as printed in §4 F1.

**Scratch files to copy** (in `/tmp/claude-501/s09rev-records/scratch/`):
- `mutant_tests_all.sh`, `mutant_tests_all.out`, `ut_m1…m6_*.txt`, `pool_mutants_rerun.out` (F1);
- `records.diff`, `draft_to_commit.diff` (A3, A7);
- `refs_check.out` (A8);
- `lstree.txt`, `treefiles.txt`, `lsnames.txt` (provenance).

**Do not copy:**
- `clone/` and `draft/` (repository copies);
- `mutants/` (generated; same sha256 as the ones session 8 recorded);
- `pool_13062db.json` and `pool_ec49e32.json` (copies of committed files).

## 7. Finished

`date -u`: **Fri Nov 6 13:24:50 UTC 2026**
