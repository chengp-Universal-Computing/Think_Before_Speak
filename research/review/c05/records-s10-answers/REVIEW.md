# Review: topic `records-s10-answers` (session 10's answers to the `records-s10` review), Cycle 05

## 1. Verdict

**UNKNOWN.** No finding is high and nothing proposed is called approved. But checks A2, A3 and A5 each found low defects (G1 to G6), so not every check is PASS (common brief §4).
- **What holds:**
  - After the review, the commit only appends lines to six records, adds the 15 files under `records-s10/`, and appends to the token ledger (A1).
  - Every hash, line number and count I could recompute matches, except G6 (A3).
  - The F2, F5 and F6 answers match their sources (A2).
- **Another reading:** if low findings do not fail a check, every check is PASS. The session's own times, which no committed output shows, would still be UNKNOWN.

## 2. Provenance

- **Brief hashes.** At 15:17:47Z: common brief `b8b31209…1c57`, topic brief `b3a43e7e…b6b5`. Both equal the launch message.
- **Commit.** `git rev-parse HEAD` printed `8e4b28fe9bbc42c10ba33881fb13a037d00ec4b5`. A fresh `git archive 8e4b28f` (in `scratch/prov`) equals the given tree: `diff -r` exit 0, 1,562 files, and `git ls-tree -r` also counts 1,562.
- **Reviewed tree** (`scratch/reviewed`): `git archive ba8c39c` plus `git apply` of the tree's `session10_work.diff` (exit 0, 32 whitespace warnings).
- **Reading rule.**
  - I read no `orchestrator/state/handoff*` file and no `research/review/c05/session0*` folder.
  - In the real repository I ran only read-only commands: `git rev-parse/log/show/archive/check-ignore/clone`, plus `ls -l` and `shasum` of `research/review/c05/p02/scratch/job*.log` (I did not read their contents).
  - All my writes are in `/tmp/claude-501/s11rev-ans/scratch`.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| A1 | After the review | `diff -rq` reviewed against the tree (`a1_diffq.txt`); `a1_nl.py` → `a1_nl.out`; `clean_copy_check.py ba8c39c reviewed` → `a1_clean_copy_check.out` | **Six records:** each old file is a byte prefix of the new one and ended with a newline. Lines added: CYCLE_05 652-664, INDEPENDENT 864-899, session10 README 182-214, `brief_hashes.txt` 35-46, `evidence.txt` 124-128, P02 README 173-196.<br>**Token ledger:** 2 files, prefix-extended. The patch has no ledger entry.<br>**New files:** 15, all under `records-s10/` (the 12 named scratch files, BRIEF, REVIEW, the diff).<br>**Nothing else differs.** I reproduced "DIFFER …: missing 0, different 8, extra 130" (1,417 files), as README:188 states. | PASS |
| A2 | Fidelity | `records-s10/REVIEW.md` F1-F6 against the answers; `records-s09/REVIEW.md:39-46`; taskbook `:419-440`, `:942-959` | **F2:** B1 FAIL (F4) :39; B2 FAIL (F3, F5) :40; B7 FAIL (low only), findings "F1, F2" :45; B3-B6 and B8 PASS. This matches INDEPENDENT:883-886 and CYCLE_05:657-658, and the quotation is at INDEPENDENT:803.<br>**F5:** :952 is G03 "Real crash-resume test and state validation"; :440 has "permission-boundary negative controls"; §4 is :351-443 and §13 is :942-968; no §13 row names a permission boundary (G08's "negative controls" is about gate integrity); CYCLE_05:246 has G03 FAIL (runner F5, high).<br>**F6:** :427 "Prohibit:" and :431 "- Secret extraction".<br>**F1, F3, F4** follow their fixes.<br>**Gaps:** G3, G4. | FAIL (low only: G3, G4) |
| A3 | Facts | `a3_facts.out`, `a3_checkignore.out`, `a3_patched_runner.out`, `a3_evidence117.out`, `g_evidence_p02readme.out` | **Match:**<br>• records-s10 BRIEF `0e6b29e5…cf47`; diff `364a4b4a…16f4`, with 138 entries (130 new, 0 deleted).<br>• REVIEW.md `29891d4c…fe00`: 12,534 characters plus one final newline. It has one each of `&lt;`, `&gt;`, `&amp;`; these are its only 3 raw `&`.<br>• Test file `9433850d…9fd8`.<br>• `runner.py` at `ba8c39c` and at `8e4b28f`: `9bf68ef5…0b4c`, blob `f64f603b`.<br>• README §4 (:95-96) has `94338509…9c03` and `9bf68ef5…3c9c`. The p02 review's Q5 (:30) lists `…3c9c` as matching; its F1 (:37) gives `9433850d…fd8`.<br>• The patched runner is `84a79671…a24f`, and the other §4 hashes are right.<br>• `.gitignore:6` is `*.log`. `git check-ignore -v` flags exactly `jobA.log` to `jobD.log` among the 121 entries; those 4 files exist with the listed hashes; the p02 reply never says "job".<br>• Reviewer times 14:56:43Z and 15:04:45Z (REVIEW.md:17, :132).<br>**Wrong:** G6.<br>**UNKNOWN (no committed output):** 14:56:03Z; "right after 14:56:26Z"; the deadline 15:22Z; 532,278 ms, 42 tool uses, 162,431 tokens; session 10's two `shasum` runs; its 14:36:05Z print (the note itself says so). | FAIL (low only: G6) |
| A4 | Governance | `added_lines.py` → `added_lines.txt` (123 lines); `grep` → `a4_gov.out` | 4 hits: "acceptance item" 3 times (the taskbook's P0 acceptance) and R4's "nothing proposed is called approved". No "founder", no approval, no outcome change. CYCLE_05:662-663 is advice to the final report, not a decision. | PASS |
| A5 | Wording | the added lines against their sources and each other | G1, G2, G5 | FAIL (low only) |

## 4. Findings

**G1 (Low). The F5 answer narrows P02's directory case.**
- **Where.**
  - INDEPENDENT:892-893: "(its review's F3: the runner stops with `stopped_error` and no checkpoint)".
  - P02 README:194: "the probes recorded `stopped_error` and `usage_unknown`".
- **What is wrong.** `p02/REVIEW.md:66-70` and `probe_events_patched.out` show different outcomes per path:
  - `commit_message.txt` and the report: `stopped_error` with no checkpoint.
  - `handoff.md` and `handoff.json`: `usage_unknown`, with session 2 pushed (:16, :28).
  - `REQUEST_FINISH`: `run()` raises (:19).
- **Fix.** A dated note giving the outcome for each path, "on temporary copies".

**G2 (Low). The cycle report's `records-s10` entry repeats the omission that F2 found.**
- **Where.** CYCLE_05:652-654 names the five checks that passed.
- **What is wrong.** It leaves out R1, R2 and R7 FAIL (low only) (`records-s10/REVIEW.md:34-35`, :40), which F2 (:52-57) flagged for `records-s09`. INDEPENDENT:877 and README:197-198 do name them.
- **Fix.** A dated note: "R1, R2 and R7 FAIL (low only)".

**G3 (Low). F2's third record has no answer of its own.**
- **Where.** session10 README:63-65 ("every hash, count and printed time it could recompute matches"), one of the three places F2 names (REVIEW.md:56).
- **What is wrong.** Notes were added only to INDEPENDENT (:883-886) and CYCLE_05 (:657-658). §7's table row (README:204) states the outcome but names only those two places as the answer.
- **Fix.** Add README :63-65 to that row.

**G4 (Low). The P02 note calls F3 a wording fault.**
- **Where.** P02 README:176-177: "found three wording faults here".
- **What is wrong.** The Reviewer filed F3 under R2 Facts ("Wrong: F1, F3", REVIEW.md:35), and F4 and F6 under R7 Wording (:40). The answer to F3 itself (:186-190) is right.
- **Fix.** "three faults (F3 a print no committed output shows; F4 and F6 wording)".

**G5 (Low). INDEPENDENT's list of what the P02 note covers leaves out F4.**
- **Where.** INDEPENDENT:896-898: "(F3, F6, and a second miscopied hash …)".
- **What is wrong.** The note also answers F4 (P02 README:191-196), as README:206 says.
- **Fix.** Add F4 to that list.

**G6 (Low). After the answers, `evidence.txt`'s hash for the P02 README is stale, and the new note does not say so.**
- **Where.** `evidence.txt:13` (`07ab50b2…9571`) and the note at :125-128 ("The other 117 entries are files the commit holds").
- **What is wrong.**
  - Of the 117 entries, 116 match their files and 1 differs.
  - `07ab50b2…9571` is the 172-line README in the reviewed patch. The committed README has 196 lines (with the note at :174-196) and is `5b0b66f8c2d5a687886ce8e273f3daec692ff61dbde2201df837f48709924350`.
  - No commit holds the hashed version. It can only be rebuilt by applying `session10_work.diff` to `ba8c39c`.
- **Reproduction.** `a3_evidence117.out`, `g_evidence_p02readme.out`.
- **Fix.** A dated note at the end of `evidence.txt` that gives both hashes.

## 5. Commands run (exit codes)

1. `date -u; shasum` (2 files): 0.
2. `mkdir`, `ls`, `git rev-parse` (3 times), `git log`, `find | wc`: 0.
3. `git archive 8e4b28f | tar`; `diff -r`: 0; `git ls-tree | wc`: 0.
4. `git archive ba8c39c | tar`; `git apply --stat/--check`: 0. The exit code printed was `tail`'s, so I ran `git apply` again in 5.
5. `git apply`: 0; `diff -rq`: 1 (differences listed).
6. `a1_prefix.py`: 0. Its `rev_ends_nl` column is wrong because of a quoting bug in my script; `a1_nl.py` replaces it.
7. `a1_nl.py`: 0.
8. Reads of the briefs, REVIEW.md and the texts under review: no error.
9. The facts batch: 0.
10. `git check-ignore -v --stdin`: 0. The `--no-index` run printed 4 lines.
11. to 19. `sed`, `grep`, `awk` and short Python reads of `records-s09`, the taskbook, `runner.py`, `p02/REVIEW.md`, the probe outputs and INDEPENDENT: 0 or no error.
20. `grep -c` on the patch (printed 0): no error reported.
21. `git clone` into scratch; `clean_copy_check.py`: 1 (DIFFER, as expected).
22. `added_lines.py`: 0; the `grep`s: no error.
23. and 24. `grep` and `sed`: 0.
25. `git apply runner.patch` in scratch: 0; `shasum`: 0.
26. The `evidence.txt` hash check; `ls -l` and `shasum` of the logs: no error.
27. The README version hashes: 0.
28. `ls`; `date -u`: 0.

**Scratch files to copy** (`/tmp/claude-501/s11rev-ans/scratch/`): `a1_diffq.txt`, `a1_nl.out`, `a1_clean_copy_check.out`, `a3_facts.out`, `a3_checkignore.out`, `a3_patched_runner.out`, `a3_evidence117.out`, `g_evidence_p02readme.out`, `a4_gov.out`, `added_lines.txt`, `scripts/a1_nl.py`, `scripts/added_lines.py`.

**Do not copy:** `prov/`, `reviewed/`, `clone/` and `p02patched/` (copies of committed files), and `a1_prefix.out` and `scripts/a1_prefix.py` (the wrong column).

## 6. Finished

`date -u`: **Fri Nov 6 15:26:16 UTC 2026**
