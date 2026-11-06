# Review: topic `integrity` (AUDIT-0002 and the research integrity reconciliation), Cycle 05

## 1. Verdict

**PASS.** Every check (I1 to I8) passed, and none of the nine findings is high; all nine are low.
- Every cited line, figure, commit and hash I checked matches its source.
- The `pool.json` change is append-only.
- The first run's reports, EXP-0044's files and the frozen registry did not change since `dde1634`.
- The findings are of four kinds:
  - gaps in what the records say about their own checks;
  - one first-run total that no row lists;
  - one bullet that is stale at the commit under review;
  - one first-run instructions file reworded in place (outside the brief's I6 scopes).

## 2. Provenance

- **Briefs.** `shasum -a 256` printed the expected hashes for both briefs, at 12:10:15Z and again at 12:27:19Z:
  - common brief: `b8b31209…1c57`;
  - integrity brief: `5cb3a897…2c2b`.
- **Commit.** In the real repository, `git rev-parse HEAD` and `git rev-parse dev/tbs-stabilization-cycle-05` both print `1087174e75b08dc759ee4a251197a4d83638cd46`. `git ls-tree -r` lists 1226 blobs. `origin/dev/tbs-stabilization-cycle-05` (the local tracking ref) is the same commit. `orchestrator/state/runner/runner.log:31` reads "[2026-11-06T12:05:15Z] pushed: session 7: remote dev/tbs-stabilization-cycle-05 = 1087174e75 (verified)".
- **Clean copy.** `verify_tree.py` hashes every file of `/tmp/claude-501/s08rev-integrity/tree` as a git blob and compares it with the commit's listing. It printed `expected 1226 actual 1226`, `missing 0`, `extra 0`, `differ 0` at the start and again at the end (`verify_tree.out`, `verify_tree_end.out`). I wrote nothing there; all Python ran with `-B`.
- **History.** `git clone -q` of the real repository into `scratch/clone` gives HEAD `1087174…` with a clean tree. The clone was needed because the pool check and 13 tests need git history (F1). The permission system refused a `git checkout` in the clone and one compound command; neither ran.
- **The real repository.** I ran read-only git only. During the review, other processes changed its working tree (`reports/CYCLE_05_STABILIZATION.md` modified, `research/review/c05/p01/REVIEW.md` added); HEAD did not change.
- **Reading rule.**
  - I did not read `orchestrator/state/handoff*`.
  - I read files in `research/review/c05/session0*` only after my checks were done (from about 12:24Z), and only to verify that the reconciliation's citations of them exist (row C-cite).

## 3. Checks

| Id | What | Command or file | Observed | Outcome |
|---|---|---|---|---|
| I1a | Is the pool change purely additive? | `git diff 13062db 1087174 -- research/candidates/pool.json`; `pool_mutants.py` (line diff) | One hunk. Old line 279 equals new line 279 minus a trailing comma; new line 280 is added; 327 lines become 328. | PASS |
| I1b | Does `research.pool check` pass? | `python3 -B -m research.pool check` | In the clone at `1087174`: `ok: 8 candidates, 0 problems`, exit 0. In the archive: `FAIL: 8 candidates, 17 problems`, exit 1; all 17 are git checks (F1). | PASS (with git history) |
| I1c | Does a reversed or deleting change fail a cited check? | The record's `pool_append_only.py` on the real change and 6 mutants (`run_pool_controls.sh` → `pool_controls.out`); the record's tests on 2 mutants (`run_mutant_tests.sh` → `mutant_tests.out`) | Forward change: `APPEND_ONLY yes`, exit 0. Reversed: `APPEND_ONLY no`, exit 1. These reproduce `pool_append_only.out` and `_control.out`. Against `1087174`, `APPEND_ONLY no` with exit 1 for all six mutants: m1 deletes an earlier `next` item, m2 edits one, m3 deletes a history step, m4 changes the status with no step, m5 deletes the new note, m6 edits it. `research.pool check` still prints ok for m1, m2, m5 and m6, and the record's 107 tests pass with m5 or m2 in place (F2). | PASS (the cited script catches every one) |
| I1d | Hashes in §5 field 6 and the addendum | `git show <c>:research/candidates/pool.json \| shasum -a 256` | `13062db`: `c882263ace3a…45be54577d`. `dad4d48`, `2fa5041` and `1087174`: `bfb53c403708…6954f9eb5d745`. Both equal the addendum's lines 150 to 152. | PASS |
| I2a | Registry lines and commits named by AUDIT-0002 | `git show 13062db:…pool.json \| sed -n 278p`; the same at `1581a0f` and its parent; the entry's fields | See the I2a list below this table. | PASS |
| I2b | D-02's wording | taskbook lines 88 to 100; `governance/FOUNDER_DECISIONS_C05.md:29` | The quote is verbatim from taskbook lines 90 to 100, with one ellipsis. The FOUNDER_DECISIONS row is a paraphrase (F3). | PASS |
| I2c | AUDIT-0002's other sources | follow-up `REVIEW.md:126-135`; `AUDIT-0001:85-87`; `research/pool.py:8-13`; taskbook D-03; `git branch -a --contains a6f6d64`; `VALUES_02_SECURITY_REVIEW.md:115` | See the I2c list below this table. | PASS |
| I2d | AUDIT-0002's verification table | Re-ran each command | See the I2d list below this table. | PASS |
| I3a | Does each H row's "Original" say what its "What it said" column says? | `reports/FINAL_RESEARCH_REPORT.md` at `dde1634` (`final_cited_lines.txt`); taskbook lines 17, 18, 45, 247, 255, 485, 487, 656, 751; `pool.json:278`; `preflight_git.txt:69-71` | All 14 rows match their cited lines. | PASS |
| I3b | Does "What the evidence says now" match the correcting record? | The cited lines (`tla_lines.txt`, `c_rows_*.txt`, `indep_lines.txt`, `gov_lines.txt`, `js_cyc_lines.txt`), listed in the I3b list below this table | All 14 rows match. | PASS |
| I3c | `token_figures.py` re-run | `python3 -B research/experiments/C05/session04/token_figures.py`, in the archive and in the clone; `diff` with `token_figures.out` | See the I3c list below this table. | PASS |
| I3d | Negative controls on `token_figures.py` | `tf_mutants.sh` → `tf_mutants.out` | A changed audit figure gives `MISS`, exit 1. A changed script constant gives `MISS`, exit 1. Swapping two cells on FINAL:308 still passes, exit 0 (F8). | PASS |
| I4 | Do the C rows' originals and corrections exist at the cited lines, and does each correction fix the stated error? | The cited lines (`c_rows_*.txt`, `gov_lines.txt`, `js_cyc_lines.txt`, `protocol_lines.txt`) and the committed EXP-0051 JSON files, listed in the I4 list below this table | Both exist for all 14 rows, and each correction addresses the stated error. | PASS |
| I5a | Do the kinds agree with `governance/FOUNDER_DECISIONS_C05.md`? | `grep -i approv` over both documents; `FOUNDER_DECISIONS_C05.md:13-60` | Every "approved" item is one of D-01 to D-07 (lines 28 to 34, "Approved (founder)") or the launch authorization. FOUNDER_DECISIONS has no entry for the launch authorization (0 hits for "launch"); its owner provenance is `docs/directives/v3.1-cycle05-launch.md:3-4` (F4). Every proposed item is marked proposed or PENDING, as at FOUNDER_DECISIONS lines 36 to 50. | PASS |
| I5b | Is anything only proposed called approved? | The same scan, plus the pool note | None found. | PASS |
| I6a | The first run's reports | `git diff --stat dde1634 1087174 -- reports/FINAL_RESEARCH_REPORT.md reports/CYCLE_0{1,2,3,4}.md` | No output, exit 0. `git diff --name-status … -- reports/` lists only 7 added files (`A`). | PASS |
| I6b | `research/experiments/EXP-0044*` | `git diff --stat dde1634 1087174 -- 'research/experiments/EXP-0044*'` | No output. The pathspec matches 65 files at both commits. | PASS |
| I6c | The frozen registry | `git diff --stat … -- research/frozen.json` | No output. | PASS |
| I6d | The pool's earlier steps | `pool_append_only.py` from `dde1634` to `1087174`; `git diff -U0` | `APPEND_ONLY yes`, exit 0. Dated additions only: linker_v2 gained 2 steps and 1 note (AUDIT-0001), values 0.2 gained 1 note (AUDIT-0002), and 2 earlier items gained a comma. One field changed in place: linker_v2's `status`, from `preregistered` to `rejected`; `research/pool.py:16` requires it to equal the last step. No earlier step changed. | PASS |
| I6e | Changes outside the four scopes | `git diff --name-status dde1634 1087174` | 371 added, 10 modified, 0 deleted. Modified: `CLAUDE.md`, `extension/INSTALL.md`, `orchestrator/{README.md,agent.py,gitops.py,runner.py}`, `pool.json`, `research/experiments/call_costs.py` (one exclusion line), `exp_0038_recovery_drill.py` (a dated note and 5 re-pointed imports), `tests/test_exp_0044_driver.py`. All are named by `CYCLE_05_STABILIZATION.md:210`. `INSTALL.md` rewords two first-run sentences in place (F9). | Reported (not one of the brief's scopes) |
| I7a | Are the ten fields of taskbook lines 987 to 998 present? | `RESEARCH_INTEGRITY_RECONCILIATION.md:113-138` and `:140-159` | All ten are present. | PASS |
| I7b | Is each field right? | The cited files, `git show --stat dad4d48`, `runner.log` | See the I7b list below this table. | PASS |
| I8 | Scope | taskbook §9 (lines 678 to 703), §0, §2, §3 (lines 245 to 286), §5 (lines 481 to 489), §7 (lines 578 to 594); FINAL lines 214 to 330; the `next` lists of all 8 candidates | See the I8 list below this table. | PASS |
| C-cite | Citations of development checks (read after my checks) | `session04-factcheck/FINDINGS.md:11`; `session04-factcheck-fixes/FINDINGS.md:11`; `session03-factcheck` finding ids; `session07-addenda-check`; `session07-fixcheck/FINDINGS_addenda.md`; `session07-fixcheck2/FINDINGS.md:70` | Line 11 of the first reads "19 problems: none high, 6 medium, 13 low". Line 11 of the second reads "8 new problems: none high, 1 medium, 7 low". `session03-factcheck` has K1 to K9 (nine). A13 and A14 exist, B10 exists, and C8 is at `session07-fixcheck2/FINDINGS.md:70`. I checked that these exist, not their content. | PASS |

**I2a, the registry lines and commits.**
- `13062db:pool.json:278` holds "PROPOSED FOR PROMOTION…".
- At `1581a0f` it is line 215. The parent commit has 0 occurrences and `1581a0f` has 1, so `1581a0f` introduced it.
- `1581a0f`'s date in UTC is 2026-11-04 14:27:57 +0000, and its subject matches the one AUDIT-0002 quotes.
- The values 0.2 entry has file `tbs/candidates/render02_values_0_2.py` and sha256 `03492bb4d79f38ac…`; the file recomputes to the same hash. Its status is `scored`, with the last step at 2026-11-04T13:51:46Z.
- Pool line 272 reads "EXP-0042 run by session 49", and FINAL:130 reads "EXP-0042 (Cycle 3)". Together they support "Cycle 3, by runner session 49".

**I2c, AUDIT-0002's other sources.**
- The follow-up review's F5 is marked low and calls the proposal "Cycle 4 next step".
- `AUDIT-0001:85-87` checked this entry and found its status correct.
- `research/pool.py` lines 8 to 13 list the end statuses, and `step_error` (lines 71 to 72) returns "nothing follows the end status".
- D-03 (heading at taskbook line 102) has "**REJECTED FOR PROMOTION**".
- `a6f6d64` is on `candidate/values-0.3-f1` and is not an ancestor of `1087174`. Its subject is "EXP-0049: values 0.3, REV-0006 F1 fixed in isolation (built and frozen, not promoted)".
- This branch's pool has no values 0.3 entry.
- `VALUES_02_SECURITY_REVIEW.md:115` puts §9 as PENDING.

**I2d, AUDIT-0002's verification table, reproduced.**
- `research.pool check` in the clone prints ok.
- `research.frozen check` prints `ok: 240 entries, 0 problems` in both the clone and the archive.
- `unittest tests.test_pool tests.test_frozen_registry` prints `Ran 29 tests … OK`.
- The same plus `tests.test_exp_0044_driver tests.test_loop_validator_review` prints `Ran 107 tests … OK` in the clone. In the archive it gives `FAILED (errors=13, skipped=1)`; this is governance F6, which H6 cites.
- `research/frozen.json` mentions `pool.json` 0 times.
- The other candidates' statuses are as stated.

**I3b, the correcting records checked.**
- `TOKEN_LEDGER_AUDIT.md` lines 3 to 5, 20 to 26, 42 to 44, 51 to 57, 63 to 78, 82 to 84 and 157 to 167.
- `AUDIT-0001` lines 41 to 49 and 75 to 81.
- `VALUES_02_SECURITY_REVIEW.md` lines 73 to 80 and 169 to 171.
- `INDEPENDENT_REVIEW_C05.md` lines 66 to 67, from line 157, and 334 to 340.
- `JS_BROWSER_VALIDATION.md` line 12 and lines 316 to 354.
- `RUNNER_RECOVERY_AUDIT.md` lines 13 to 31 and 143 to 195.
- `governance/GATES_AND_DATA_INVENTORY.md` lines 300 to 302 and 316 to 318.
- `FOUNDER_DECISIONS_C05.md` lines 24 to 34, 36 to 50 and 58 to 60.
- `CYCLE_05_STABILIZATION.md` lines 249 to 250.
- `research/decisions/ADR-0006-cycle4-plan.md` lines 156 to 158: the decision rule is conjunctive, which supports H7.
- `orchestrator/runner.py:610`: the handoff alternates by parity.

**I3c, the `token_figures.py` re-run.**
- Both runs exit 0, and `diff` with the recorded output exits 0 in both cases, so the output is byte-identical. 17 of 17 figures print `ok`.
- The sums equal H1: 2,634,397,343; 343,337; 126,836,046; 2,761,233,389.
- The sums equal H2: 49.24%; 58.35%, which H2 gives as 58.4%; 40.52%, which H2 gives as 40.5%.
- The call figures reproduce at the commit. `call_costs.out` minus its EXP-0051 row gives 2605 calls, 10,725,988 input tokens, 7,081,278 output tokens and USD 35.78, with 7 smoke calls (`call_costs_minus_0051.out`). These equal FINAL:313 and `TOKEN_LEDGER_AUDIT.md:73-74`.

**I4, the C rows checked.**
- C1 and C11: `TOKEN_LEDGER_AUDIT.md` lines 29 to 31 against 171 to 178, and lines 21, 100 and 118 against 159 to 167.
- C2 and C3: `RUNNER_RECOVERY_AUDIT.md` lines 58, 64, 104, 72 to 73 and 113 to 116, against 167 to 171 and 173 to 187. Also the EXP-0051 record's lines 40 to 41, 67, 73, 84 and 92.
- The committed `EXP-0051/sandbox_probe.json` holds 178785, 133206 and 58201, and none of 196410, 152124 or 56901. `EXP-0051/sigkill.json` holds 06:04:26, 06:08:26, 06:08:06, 206.5 and 234.0, and neither 05:55:01 nor 206.6.
- C4, C5, C6 and C14: `VALUES_02_SECURITY_REVIEW.md` lines 7 to 8, 52 to 53, 96 and 97 to 99, against 144 to 159, 161 to 167, 171 and 180. Also `values-0.3/REVIEW.md:22` and the follow-up review's lines 119 to 124.
- C4's reading of the protocol holds: `docs/protocol/tbs-0.2.md` §2 is at lines 148 to 157 and §7.2 starts at line 667.
- C7 and C12: the inventory's lines 41 and 53, against 328 to 342 and 330. `PIN_PROPOSAL_C05.md` lines 399 and 401, with the L1 to L10 status rows at 414 to 423.
- C13: `PROTOCOL_D1_D8_REVIEW.md` lines 602 and 604; the full D5 and D8 rows are at 614 to 615.
- C8: `JS_BROWSER_VALIDATION.md` line 137, against 335 to 345.
- C9: `CYCLE_05_STABILIZATION.md` lines 202 to 219, against 237 to 253. G02, G03 and G08 read "PASS … review pending" at lines 211, 212 and 217, and **FAIL** at lines 245, 246 and 251.
- C10: `CYCLE_05_STABILIZATION.md` lines 185 to 189, and the titles of commits `da8aa56` and `bf3ad7f`.

**I7b, each field.**
- Field 3: the commits are right.
- Field 4: the line numbers are right (`VALUES_02_SECURITY_REVIEW.md:180`, `INDEPENDENT_REVIEW_C05.md:394`, `CYCLE_05_STABILIZATION.md:271`). `git show --stat dad4d48` lists exactly these files, plus AUDIT-0002, `pool.json` and the session-4 records.
- Field 5: the commands reproduce; the pool check needs git history (F1).
- Field 6: the full hashes are right; the token inputs have none (F7).
- Fields 7 and 9 are right.
- Field 10: `runner.log:22` matches the quote exactly, and `dad4d48` is an ancestor of `origin/dev`. The push the addendum could not yet verify (A14) is now on record at `runner.log:31`.
- Field 2's "per row" is overstated (F7).

**I8, scope.**
- Taskbook §9's asks are met by AUDIT-0001 (Linker v2) and AUDIT-0002.
- No other candidate's `next` list holds an open promotion or a misrecorded status.
- Taskbook §3's figures are covered by H1 and H2, §5 by H5, and §0 line 45 by H13.
- One first-run total has no row (F5), and §3 has one stale bullet (F6).

## 4. Findings

**F1 (low): the records' pool check fails in a clean `git archive` copy.**
- **What.** AUDIT-0002's table (lines 63 to 71) and reconciliation §5 field 5 (lines 127 to 130) give `python3 -m research.pool check` → `ok: 8 candidates, 0 problems`.
  - In the archive, the form that Reviewers are told to use, it prints 17 problems and `FAIL: 8 candidates, 17 problems`, exit 1.
  - Every problem is a git check of a committed batch: "is not an ancestor of HEAD", "does not hold the batch at its sha256", "is not before the first run".
  - In a clone of the same commit it passes.
  - Neither record says the command needs git history. H6 records the same effect for 13 tests (governance F6), and I reproduced that effect (`tests_107_archive.out`).
- **Reproduction.** Run `python3 -B -m research.pool check` in the archive (exit 1), then in `scratch/clone` (exit 0).
- **Proposed fix.** A dated addendum: run it in a git checkout with history; in a `git archive` copy the batch checks fail.

**F2 (low): no repeatable check protects the AUDIT-0002 note, or the proposal it answers.**
- **What.** Mutant m5 removes the new note (its content equals the `13062db` file). Mutant m2 rewrites "PROPOSED FOR PROMOTION…" in place.
  - With either mutant in place, `research.pool check` prints `ok: 8 candidates, 0 problems`.
  - With either mutant in place, the record's own test command prints `Ran 107 tests … OK`.
  - Only `pool_append_only.py` catches them, run by hand with the right "before" file.
  - AUDIT-0002 does not state this limit. The cause is governance F5 (medium, PENDING), which the reconciliation lists in H6 and §3.
- **Reproduction.** `run_mutant_tests.sh` → `mutant_tests.out`; `run_pool_controls.sh` → `pool_controls.out`.
- **Proposed fix.** A dated addendum to AUDIT-0002 naming the limit and governance F5. Then, PENDING the founder: an append-only comparison of `pool.json` with the trusted commit's copy inside the pinned gates.

**F3 (low): AUDIT-0002 attributes its D-02 quote to two sources, but it is verbatim from only one.**
- **What.** `AUDIT-0002:34-38` cites both "`docs/directives/v3.1-cycle05.md` lines 88 to 100" and "`governance/FOUNDER_DECISIONS_C05.md`, the D-02 row".
  - The quoted words are verbatim from taskbook lines 90 to 100.
  - `FOUNDER_DECISIONS_C05.md:29` paraphrases them ("Keep its implementation and results as historical evidence… promotion needs an independent review and a separate human decision").
  - The meaning is the same, and `FOUNDER_DECISIONS_C05.md:7` says the taskbook holds where the two differ.
- **Proposed fix.** An addendum saying the quotation is the taskbook's and the row summarizes it.

**F4 (low): the launch authorization's "approved" kind does not come from `FOUNDER_DECISIONS_C05.md`.**
- **What.** H11 and §3 (line 85) class "D-01 to D-07 and the launch authorization" as approved. H11 also says "No later decision is recorded (`FOUNDER_DECISIONS_C05.md` lines 58-60: "(none yet)")".
  - `FOUNDER_DECISIONS_C05.md` never mentions the launch authorization (`grep -c -i launch` → 0).
  - The authorization came after that file's source: the taskbook was given at about 04:33Z (`FOUNDER_DECISIONS_C05.md:5`), and `v3.1-cycle05-launch.md:3-4` reads "Recorded verbatim from the project owner's message … received at about 05:01Z".
  - The kind is supported, but by the launch document, not by the file the check names. "No later decision is recorded", next to a later decision classed approved, can mislead a reader.
- **Proposed fix.** An addendum citing `docs/directives/v3.1-cycle05-launch.md:3-4` as that item's provenance. The founder decisions file is the owner's, and it is write-protected.

**F5 (low): one first-run total affected by the session-38 correction has no row.**
- **What.** FINAL:286-288 reads "Total recorded use, sessions 1 to 54 and the calls of EXP-0001 to EXP-0043: 2,120,969,836 tokens (35.3% of the 6B soft ceiling) and $1021.84".
  - That total equals FINAL:267 plus FINAL:282's calls (the check prints `True`).
  - With session 38's cut-off call (343,337 tokens, `TOKEN_LEDGER_AUDIT.md:63`) it reconstructs to 2,121,313,173. That is 35.3552% of 6B, which prints as 35.4% at one decimal; the report printed 35.3%. The dollars are low by that call.
  - H1 and H2 make exactly this correction to FINAL:326-327 and to Cycle 2's 58.3% (now 58.4%), but not here.
  - Also, FINAL:243-247 says that no check covers the Cycle 4 cost rows. `TOKEN_LEDGER_AUDIT.md:68-70` now qualifies that (sessions 55 to 64 match 511,527,025). H2 uses the match but does not cite FINAL:243-247.
- **Reproduction.** `final286_check.py` → `final286_check.out`.
- **Proposed fix.** A new row, H15, for FINAL:286-288 and FINAL:243-247, by addendum, and a new arithmetic script beside `token_figures.py`, which stays as committed.

**F6 (low): §3's "Not written yet" bullet is stale at the commit under review.**
- **What.** Lines 101 to 102 say the vNext preregistration (`research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`) is not written yet.
  - That was true at `dad4d48`, where the file is absent.
  - The file was added in `2fa5041` (session 6) and exists at `1087174`.
  - Session 7's addendum updated fields 6, 9 and 10 but not this bullet.
- **Reproduction.** `git log --diff-filter=A -- research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` prints `2fa5041`, and `git cat-file -e 1087174:research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` exits 0.
- **Proposed fix.** A dated addendum: written in session 6, a proposal PENDING the founder.

**F7 (low): §5 fields 2 and 6 claim more than the rows give.**
- **What.**
  - Field 2 says the root cause is given "per row". H1, H2, H3, C1, C2, C7, C9, C10 and C11 state a cause. H4, H6 (why no session took the `scored` step), C3 to C6, C8 and C12 to C14 do not.
  - Field 6 (the addendum says "in part") gives no hashes for the 17 inputs of `token_figures.py`. `git show <c>:<path> | shasum -a 256` prints:
    - `FINAL_RESEARCH_REPORT.md` at `dde1634`: `4db6a94820da4743a08cf35de3d8381c028be5e5f7b59621691abf8e0f6cc1fa`;
    - `TOKEN_LEDGER_AUDIT.md` at `13062db`: `c45649afe9b3a614f1b376d160205041c8107648e7d7475996b0047cbba1dfdc`.
- **Proposed fix.** An addendum: field 2 reads "per row where a cause is known (list); none recorded for the others", and field 6 gains those two hashes.

**F8 (low): `token_figures.py` checks that a figure is on its line, not that it is in the right cell.**
- **What.** Its docstring (lines 3 to 5) says a figure "cannot be typed wrongly here without the check failing".
  - Mistyped figures are caught: two mutants print `MISS` and exit 1.
  - Swapping FINAL:308's complete-count and ledger cells still passes (exit 0), because the check is `fmt(value) in text`.
  - Line 308's cells are in the right columns at the commit, so no result is affected.
- **Reproduction.** `tf_mutants.sh` → `tf_mutants.out`.
- **Proposed fix.** In a new script, match each figure in its table cell (split on `|` and take the column).

**F9 (low; outside I6's four scopes): `extension/INSTALL.md` rewords two first-run sentences in place.**
- **What.** Commit `16afd47` (the Cycle 05 preflight) made two in-place changes, besides adding a marked "Cycle 05 (2026-11-06)" block:
  - line 4, "so none of the JavaScript below has been run.", became "…had been run in those sessions.";
  - "(not run in any session so far)" became "(first run in Cycle 05, …)".
- **Who describes it how.** FINAL:231-233 cites this file as the owner's checklist.
  - H8 does not mention the rewording.
  - `CYCLE_05_STABILIZATION.md:210` describes it as "status lines (marked Cycle 05)", but the reworded first sentence has no marker.
  - It is an instructions file, not a run record, so whether rule 7 covers it is the founder's call.
- **Reproduction.** `git diff -U2 dde1634 1087174 -- extension/INSTALL.md`.
- **Proposed fix.** A dated note quoting the original sentence and its commit, or a mention in an H8 addendum.

## 5. Commands run (exit codes)

**In the real repository (read-only).**

- `date -u` and `shasum -a 256` of both briefs, twice. Exit 0.
- `git rev-parse`, `git log`, `git cat-file -t`, `git ls-tree -r` (redirected to `lstree.txt`). Exit 0.
- `git diff` with `13062db`, `dde1634` and `1087174` over `pool.json`, `reports/`, `EXP-0044*` and `frozen.json`, with `--stat`, `--name-status` and `-U0`/`-U2`. Exit 0.
- `git show <c>:research/candidates/pool.json | shasum -a 256` for four commits. My first loop failed on zsh's `$c:r` modifier; the re-run exited 0.
- `git show`/`sed` of cited lines; `git branch -a --list` and `--contains`; `git merge-base --is-ancestor` (a6f6d64 is not an ancestor of `1087174`; `dad4d48` is an ancestor of `origin/dev`). Exit 0.
- `git log --diff-filter=A`; `git cat-file -e`. Exit 0.
- `grep pushed orchestrator/state/runner/runner.log`. Exit 0.
- `git status --short` (read-only, at the end). Exit 0.

**Refused by the permission system (not run).**

- A compound `git clone … && git checkout …` command.
- `git checkout` in the clone.

**In the clean copy and scratch.**

| Command | Result |
|---|---|
| `python3 -I -B verify_tree.py lstree.txt tree`, twice | exit 0 |
| `python3 -B -m research.pool check`, in the archive | exit 1, 17 problems |
| `git clone -q /Users/user/Think_Before_Speak scratch/clone` | exit 0 |
| `python3 -B -m research.pool check`, in the clone | exit 0 |
| `pool_mutants.py` | exit 0 |
| `run_pool_controls.sh` | exit 0; per-run exits in `pool_controls.out` |
| `token_figures.py`, in the archive and in the clone | exit 0 each; `diff` exit 0 each |
| `timeout 100 python3 … call_costs` | exit 127; macOS has no `timeout` |
| `python3 -B -m research.experiments.call_costs` | exit 0 |
| 107-test command, clone | exit 0 |
| 107-test command, archive | exit 1: 13 errors, 1 skipped |
| `python3 -B -m research.frozen check`, clone and archive | exit 0 |
| `unittest tests.test_pool tests.test_frozen_registry`, clone | exit 0 |
| `run_mutant_tests.sh` | exit 0; pool check exit 0 and tests OK for m5 and m2 |
| `final286_check.py` | exit 0 |
| `tf_mutants.sh` | exit 0; inner runs: base 0, audit63 1, script 1, swap308 0 |
| Net-of-EXP-0051 sum script | exit 0 |

**Scratch files that support the findings** (in `/tmp/claude-501/s08rev-integrity/scratch/`):
- **Clean-copy check:** `verify_tree.py`, `verify_tree.out`, `verify_tree_end.out`.
- **Pool controls:** `pool_mutants.py`, `pool_mutants.out`, `mutants/*.json`, `run_pool_controls.sh`, `pool_controls.out`, `run_mutant_tests.sh`, `mutant_tests.out`, `pool_diff.txt`.
- **Token figures:** `token_figures_rerun_archive.out`, `token_figures_rerun_clone.out`, `tf_mutants.sh`, `tf_mutants.out`, `final286_check.py`, `final286_check.out`, `call_costs.out`, `call_costs_minus_0051.out`.
- **Test runs:** `tests_107_clone.out`, `tests_107_archive.out`, `tests_29_clone.out`.
- **Cited-line extracts:** `print_lines.py`, `final_cited_lines.txt`, `tla_lines.txt`, `c_rows_runner.txt`, `c_rows_values.txt`, `indep_lines.txt`, `gov_lines.txt`, `js_cyc_lines.txt`, `protocol_lines.txt`.

Do not copy the `clone*` and `tf_*` directories: they are repository copies.

## 6. Finished

`date -u`: Fri Nov 6 12:29:26 UTC 2026.
