# Review: topic `records-s09` (runner session 9's committed records), Cycle 05

## 1. Verdict

**UNKNOWN.** No finding is high and no mandatory property fails, but checks B1, B2 and B7 each found low defects (F1 to F5), so under common brief §4 not every check is PASS.
- **What holds:**
  - all seven records are append-only;
  - nothing proposed is called approved;
  - every finding has an answer or a stated reason why it is open;
  - every hash, count and printed time I could recompute matches;
  - the AUDIT-0002 correction reproduces at `ba8c39c`, including with the full unit suite.
- **Another reading:** if low-only defects are taken not to fail a check (as the `integrity` review read §4), every check is PASS.

## 2. Provenance

- **Briefs.** At 14:24:04Z, `shasum -a 256` printed `b8b31209…1c57` (common brief) and `9b2ebbe4…f8ed` (topic brief). Both equal the launch message.
- **Commit.**
  - `git rev-parse HEAD ec49e32` printed `ba8c39c60256d14316cce17b75717a7a9c62b83b` and `ec49e32c0ddff04ab76c3dfb76de094213372d4c`.
  - `runner.log:36-37`: "14:20:14Z integrated: session 9 passed gates; committed ba8c39c602" and "14:20:16Z pushed: … = ba8c39c602 (verified)".
  - The commit date is 2026-11-06T08:20:13-06:00.
- **Clean copy** (`/tmp/claude-501/s10rev-records/tree`).
  - My own check (`tree_check.py`, `git hash-object --stdin-paths`, no `-w`), at the start and at the end: `blobs=1417 files=1417 missing=0 extra=0 different=0`.
  - 0 `__pycache__` at the end. I wrote nothing there and ran all Python with `-B` (`-I -B` for the integrity scripts).
- **Scratch** (`/tmp/claude-501/s10rev-records/scratch`).
  - `clone/`: a `git clone -q` of the real repository, HEAD `ba8c39c`.
  - `full_m5_delete_new_note/` and `full_m6_edit_note_inplace/`: copies of `clone/`.
- **Reading rule.**
  - I read no `orchestrator/state/handoff*` file and no `research/review/c05/session0*` folder.
  - I read `runner.log` and searched `run_state.json` and `launch.json`, all read-only.
  - For the phase times I read lines 64 to 66 of `orchestrator/state/runner/agent/s0006/prompt.txt`, the runner's prompt.
  - For F5 I grepped `orchestrator/state/c05/s09/extract_reply.py`, session 9's git-ignored saving script, which is not a handoff.
  - One Grep over `orchestrator/state/runner` listed a match in `agent/s0010/stdout.jsonl` as "[Omitted long matching line]". No text from it was shown, and I did not open it.
- **The real repository.** At the end, `git status --short` lists two untracked folders that were not there at the start: `research/proposals/runner_patches/P02-agent-file-links/` and `research/review/c05/p02/`. I did not create them; all my writes are in the scratch directory.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| B1 | Fidelity to the reviews | Records 1–7 against `records-s08/REVIEW.md`, `vnext-infra-fixes/REVIEW.md`, `REVIEW_FIXES2.md`, `vnext-infra/REVIEW.md`, `integrity/REVIEW.md` | **Matches:**<br>• **records-s08:** FAIL; F1 high, F2–F7 low; 808 lines in nine files, 0 removed; 15 of K1–K17 corrected; 13:10:09Z and 13:24:50Z.<br>• **Fix check:** UNKNOWN; FX1 medium, FX2–FX5 low; 129 module and 50 packet tests; 5 + 13 faults; "89856 … accepted 0"; 3,000 legal sets; 31 mutants; 13:28:02Z to 13:44:54Z; X1–X6 as summarized.<br>• **Narrow check:** UNKNOWN; FY1–FY3 low; labels of 4302, 5001 and 100002 characters; "fuzz texts 20000, exceptions 0"; "survivors: 1 of 15" (O8); "0 of 45"; 14:00:46Z to 14:05:58Z.<br>• **vnext-infra:** F1, F2 and F6 medium; the other five low.<br>• **integrity:** I1c and I6e are quoted correctly.<br>**Does not match:** CYCLE_05:583 (F4). | **FAIL** (low only: F4) |
| B2 | Other facts | `b2_facts.py`, `b8_g01.sh`, `shasum`, `git show`, reads | **Hashes that reproduce:**<br>• `fixes.diff` `2127989b…f6a4`, `fixes2.diff` `75977732…e5a7`, `fixes3.diff` `fa3f0396…3d22` (103 lines);<br>• `REVIEW.md` `a9ec1e3d…92c2`, `REVIEW_FIXES2.md` `991a4c65…25c7`, records-s08 `REVIEW.md` `ce57cd0f…62b5`;<br>• the final hashes in prereg :866-871 and README :186-188;<br>• the `fixes2` state in prereg :878-879 and README :149-152, rebuilt by reverse-applying `fixes3.diff` (`reverse_apply_exit=0`): all five, including `mutate_check.py` `659f8eda…85bf`;<br>• the `fixes` state equals `fixes_tree_check.out`;<br>• the four files are identical at `ec49e32` and `1087174`;<br>• both evidence lists (16 and 38 entries): 0 differ, 0 missing.<br>**Gates and mutation runs:**<br>• 13:31:25Z–13:36:28Z "Ran 1583"; 13:51:58Z–13:57:03Z "Ran 1583"; 14:08:31Z–14:13:35Z "Ran 1585"; each f1=0.9388 and `GATES_EXIT0`;<br>• "0 of 31", "0 of 46", "1 of 35" (N5), "3 of 33" (M20, M22, M29), "SNIPPET NOT FOUND EXACTLY ONCE (2)";<br>• the 14 added mutants are P19–P26, W3, W4, T2 and F3–F5;<br>• the planted-file check: 318 `.pyc` checked, 3 stale.<br>**Times and other facts:**<br>• `runner.log`: 13:07:42Z and 13:07:44Z; the 90-minute limit gives 14:37:44Z; the phase times 13:04:01Z and 16:04:01Z (prompt s0006:64-66).<br>• 1,339 blobs at `ec49e32`; I6e `371 A`, `10 M`, 0 deleted; CYCLE_05:210 is the G01 row.<br>• P01 README :104-113; INDEPENDENT :611; CONTEXT :127-128; taskbook :950 and :959; `PacketError(ValueError)` at `packet02.py:131`; 12:10:15/12:10:33 (session08 README :28, :62-63).<br>• Each Agent-tool duration ends 56 s, 60 s and 11 s after that Reviewer's last printed time, which is consistent.<br>**Wrong:** F3, F5.<br>**UNKNOWN** (no committed output holds them):<br>• the Agent-tool ms, tool uses and tokens;<br>• the 14:00Z and 14:20Z deadlines (14:08Z is in the checker's own reply);<br>• 13:07:48Z, 13:24:58Z, 13:32:51Z, 13:36:45Z, 13:51:35Z, 13:54:36Z, 13:54:40Z, 14:08:25Z and 14:09:56Z. | **FAIL** (low only: F3, F5) |
| B3 | Append-only | `b3_append.py` → `b3_append.out`; `git diff --numstat` | In all six files the old file is a byte prefix of the new one. Lines added: 18, 130, 54, 11, 61, 12, starting at 109, 625, 547, 266, 860, 210, as the brief says. 0 deleted. Record 7 is new. | PASS |
| B4 | Governance | `records.diff`; `gov_grep.out` (23 hits) | **Each hit** reports a review, describes a mutant, or is a negation ("Nothing approved, pinned or promoted", README :17-18, :217-218). "Pinned" means the harness's digest or a test.<br>**New founder items** 27 and 28 are under "PROPOSED, PENDING the founder; Founder decision: ___" (prereg :898). The addendum is "PROPOSED and PENDING the founder" (:864). Context selection :220 says item 18 is "PENDING the founder". INDEPENDENT :753 has "For the founder (PENDING)". The code is "PROPOSED, PENDING the founder" (CYCLE_05:565-566).<br>F2 and F7 are not decided. | PASS |
| B5 | Completeness | Every finding against its answer | **records-s08:** F1 → AUDIT-0002:110-126; F2–F4 and F7 → INDEPENDENT :665-684; F5 → CYCLE_05:550-553; F6 → session08 README :266-276.<br>**vnext-infra:** F1, F3–F5 and F8 are fixed, F6 partly. F2 (items 18–19), F7 (item 28) and F6's rest (item 27) are for the founder (README :68-77).<br>**FX1–FX5:** `fixes2.diff`. **FY1–FY3:** `fixes3.diff`, stated as unchecked.<br>vnext-infra F5's M10 ("probably equivalent … Not proven") is not mentioned; the review's fix did not ask for it. | PASS |
| B6 | The AUDIT-0002 correction | `b6_mutants.sh` → `b6_mutants.out`; `b6_fullsuite.sh` → `b6_full_m5.out`, `b6_full_m6.out`; `pool_controls.out`; `mutant_tests_all.out`; `run_mutant_tests.sh:4`; `pool_mutants.py:59` | **My rerun at `ba8c39c`.** The pool file `bfb53c40…d745` is unchanged since `1087174`, and the mutants' sha256 equal `session08/evidence_integrity.txt:32-37`.<br>• m1, m2, m5 and m6: `ok: 8 candidates, 0 problems`, exit 0, and "Ran 107 tests … OK".<br>• m3 and m4: `FAIL: 8 candidates, 1 problems`, exit 1, and `FAILED (failures=1)`.<br>**Other claims:** the integrity Reviewer tested only m5 and m2; m6 is made at line 59; records-s08 used a clone at `ec49e32`.<br>**Whole suite with m6 and with m5:** "Ran 1585 tests in 316.940s / 320.158s", "OK (skipped=1)", exit 0. `gates/` has no reference to the pool. So "nothing repeatable protects this record's note" holds beyond the 107 tests. I did not run `gates check` with a mutant.<br>**`pool_append_only.py`** catches all six against `ba8c39c`, but m5 and m6 exit 0 against `13062db` (F1). | PASS (gap: F1 under B7) |
| B7 | Wording | Reading against the evidence | F1, F2 | **FAIL** (low only) |
| B8 | Matrix statements | CYCLE_05:595-598 against taskbook :950, :959; `b8_g01.out` | **G01:** one outcome, PASS. At `ba8c39c` I checked:<br>• all 9 refs in `preflight_git.txt:40-52` are unchanged, and `origin/main` is `c0982ec`;<br>• `merge-base --is-ancestor dde1634 ba8c39c` exits 0;<br>• 0 deletions since `dde1634`, and none of the 12 files session 9 modified existed at `dde1634`.<br>**G10:** one outcome, "PASS as taskbook line 959 defines it". Its evidence is the proposals review's G10 PASS (:519), with the fix checks' outcomes stated correctly. | PASS |

## 4. Findings

**F1 (low). AUDIT-0002 does not say which "before" file `pool_append_only.py` needs.**
- **Where.** `research/candidates/AUDIT-0002-values-0.2.md:124-125`: "Only `pool_append_only.py`, run by hand against the right "before" file, catches all six."
- **What is wrong.**
  - The record's own verification table uses `13062db` as its Before (`:61-71`).
  - Against `13062db`, m5 and m6 print `APPEND_ONLY yes` with exit 0 (`integrity/pool_controls.out:67-69, 77-80`; my `b6_mutants.out`: `append_only_vs_13062db_exit=0` for both). These are the two mutants that delete or rewrite the note.
  - All six are caught only against a file that already holds the note (I1c: "Against `1087174`").
- **Reproduction.** `sh b6_mutants.sh`.
- **Fix.** A dated note: "…against a before file that already holds the note (`pool.json` at `1087174` or later); against `13062db`, m5 and m6 print `APPEND_ONLY yes`."

**F2 (low). The cycle report puts all six answers in one place.**
- **Where.** `reports/CYCLE_05_STABILIZATION.md:562-563`: "F2 to F7 (low) … Answered in dated notes (`reports/INDEPENDENT_REVIEW_C05.md`, session 9's section)."
- **What is wrong.** F5's answer is in this same entry (:550-553), and F6's is in `session08/README.md:266-276`. INDEPENDENT_REVIEW only points to them (:678, :679). The session 9 README table (:55-60) has it right.
- **Fix.** A dated note naming the three places.

**F3 (low). Item 27 is attributed to F2 and F7.**
- **Where.** `CYCLE_05:573-574`: "F2 … and F7 … stay for the founder: preregistration §12 items 18 and 19, and new items 27 (arm A's layout) and 28."
- **What is wrong.**
  - Item 27 comes from `vnext-infra` F6 (prereg :900, "Arm A's layout (`vnext-infra` F6)").
  - The entry lists F6 as fixed (:569-570). It does not say that F6's rest (trailing newlines, document delimiters) is for the founder, as README :75 does.
- **Fix.** "F2 (items 18 and 19) and F7 (new item 28) stay for the founder, as does the rest of F6 (new item 27)."

**F4 (low). "Six surviving mutants" understates FX2.**
- **Where.** `CYCLE_05:583`: "FX2 to FX5 (low): six surviving mutants".
- **What the source says.** "11 of my 15 mutants survive. Six of them are shown non-equivalent" (`vnext-infra-fixes/REVIEW.md:73`), and O6 is not equivalent either (:82).
- **Elsewhere.** INDEPENDENT :706-707 and README :119-120 state it correctly. Prereg :914 follows FX2's own heading.
- **Fix.** "11 of 15 survived; seven are not equivalent (the six named, and O6)."

**F5 (low). "Saved byte for byte", but a final newline was added.**
- **Where.** INDEPENDENT :643, :694-695, :725-726; README :31-36, :112-113, :162-163.
- **What is wrong.**
  - `extract_reply.py:39` writes `last if last.endswith("\n") else last + "\n"`, and `:41` prints `len(last)`.
  - Each committed reply is one character longer than its printed length: 17,335 against 17,334, 14,590 against 14,589, and 7,367 against 7,366 (`b2_facts.out`).
  - So each file is the reply plus an added final newline. The recorded sha256 values are of the committed files, and they reproduce. I could not see the transcripts.
- **Fix.** A dated note: "byte for byte, plus a final newline that `extract_reply.py` adds when the reply has none."

## 5. Commands run (exit codes)

1. `date -u; shasum -a 256` of both briefs: 0.
2. `mkdir -p` scratch; `git rev-parse`, `git log --oneline -3`, `git diff --stat`, `--numstat`, `git show -s`: 0.
3. `b3_append.py`, `b2_facts.py`, `tree_check.py` (twice), the `python3 -I -B -c` searches of `run_state.json` and `launch.json` (no output), and the duration arithmetic: 0.
4. `cat`, `sed`, `awk` and `grep` reads of the records, sources, `runner.log`, the s0006 prompt :64-66 and `extract_reply.py`: 0.
   - One poll's `grep -c` exited 1 because it counted 0 failures.
   - `ps` was refused by the sandbox ("operation not permitted"); not retried.
5. Grep tool: `tests/` (1 file), `gates/` (no matches), `orchestrator/state/runner` (see §2).
6. `git diff -U0 … > records.diff` and the governance grep: 0.
7. `sh b8_g01.sh`: 0; the inner results are as printed, including `reverse_apply_exit=0`.
8. `sh b6_mutants.sh` (background): 0; the inner exits are as in B6.
9. `sh b6_fullsuite.sh` for m6 and for m5 (background): 0 each, and `full_suite_exit=0` in both. The until-loop waiter: 0.
10. The `tail -f | grep -m1` waits: the m6 wait gave 0. The m5 wait printed its line, but my `echo ======` failed in zsh ("===== not found", exit 1); redone with `cat`: 0.
11. `git status --short` in the real repository: 0, read-only.

**Scratch files to copy** (in `/tmp/claude-501/s10rev-records/scratch/`):
- F1 and B6: `b6_mutants.sh`, `b6_mutants.out`, `ut_m1…m6_*.txt`, `b6_fullsuite.sh`, `b6_full_m5.out`, `b6_full_m6.out`, `full_m5_delete_new_note.txt`, `full_m6_edit_note_inplace.txt`.
- F5 and B2: `b2_facts.py`, `b2_facts.out`.
- B3: `b3_append.py`, `b3_append.out`.
- B4: `records.diff`, `gov_grep.out`.
- B8: `b8_g01.sh`, `b8_g01.out`.
- Provenance: `tree_check.py`, `tree_check.out`, `tree_check_end.out`.

**Do not copy:**
- `clone/`, `full_m5_delete_new_note/`, `full_m6_edit_note_inplace/` (repository copies);
- `mutants/` (generated; same sha256 as session 8 recorded);
- `fx2state/` (reverse-patched copies);
- `pool_13062db.json`, `pool_ba8c39c.json`, `pool_orig_saved.json` (copies of committed files).

## 6. Finished

`date -u`: **Fri Nov 6 14:38:15 UTC 2026**
