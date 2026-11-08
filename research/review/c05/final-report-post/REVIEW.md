# Review: `final-report-post` (session 11's changes after the `final-report` review)

## 1. Verdict

**UNKNOWN.** No finding is high. The diff, the append, the hashes and the outcomes all reproduce. But N3, N4 and N5 each have low findings (M1 to M7), so not every check is PASS (common brief §4).

## 2. Provenance

- **Briefs.** The topic brief hashes to `53aa0f8d…c120` and the common brief to `b8b31209…1c57`. Both **match** the launch message (`shasum -a 256`, 16:12:43Z).
- **Commit.** `git rev-parse HEAD` gives `166aa4384bd80c7dda4247667201412405539139`. A fresh `git archive 166aa43` (1605 files) has no differences from the clean copy (`diff -r`, exit 0).
- **Rebuild.** I archived `8e4b28f` and applied `session11_work.diff`. The patch's sha256 `5405b420…dd4e` equals `brief_hashes.txt:7`. `git apply` exited 0 with whitespace warnings only.
- **Reading rule.** I read no `session0*` folder and no `orchestrator/state/handoff*` file, including `c05/s11/handoff_ws_before_s11.json` and `build_handoff.*`. I read some of session 11's git-ignored scratch, read-only: `append_one.py`, `notes/independent_final.md`, `woke.txt`, `compare_tree.out`, `clean_copy_final.out`, and `ls` and `stat` output.
- **Sandbox.** Process substitution was blocked (`/dev/fd/12: Operation not permitted`), so I used files instead.

## 3. Checks

| Id | What | Evidence | Observed | Outcome |
|---|---|---|---|---|
| N1 | Rebuild against the tree | `diff -rq` (`scratch/n1_diff_rq.txt`) and the prefix checks (`scratch/prefix_check.py`) | See the list below | **PASS** |
| N2 | The diff and the append | `git diff --no-index -U2` and `cmp`; `scratch/append_check.py` | See the details below | **PASS** |
| N3 | The 12 hunks against their sources | See the hunk mapping below | All of K1 to K6 are answered and the new text matches its sources, except M2, M3, M4 and M7 | **FAIL** (low only) |
| N4 | Records of the check against their files | Recomputed hashes, sizes and counts (details below) | Most values match; M1, M2, M5 and M6 do not | **FAIL** (low only) |
| N5 | Governance and wording | The before and after reports | Governance and outcomes hold; the wording has M2, M3, M5, M6 and M7 | **FAIL** (low only) |

**N1: every difference between the rebuild and the tree**

- **The cycle report** is changed: rebuild 81819 B / 981 lines, tree 85859 B / 1031 lines, first difference at line 685.
- **Lines added at the end**, where the rebuild is a byte prefix of the tree:
  - `INDEPENDENT_REVIEW_C05.md`: 947 to 988 lines;
  - `append_notes.out`: 4 to 5 lines;
  - `brief_hashes.txt`: 3 to 7 lines.
- **Session 11's own README is not only appended to.** Line 95 (the §4 heading) and the placeholder "(Filled in below as it ran.)" were replaced: 86 insertions, 2 deletions, first difference at line 95. It replaces only a placeholder in a file that is new in session 11.
- **16 new files:**
  - six in `session11/`: `agent_files_check.txt`, `append_final.out`, `extract_reply_final.out`, `ledger_spans_stamped.out`, `pyc_and_shadow_check_stamped.txt`, `usage_totals.txt`;
  - ten in `final-report/`: `BRIEF.md`, `REVIEW.md`, `post_review.diff`, `session11_work.diff` and six files in `scratch/`.
  - The totals agree: the rebuild has 1589 files (1562 plus 27), the tree 1605.
- **The token ledger**, append-only: `usage-…jsonl` 20 to 22 rows and `ledger-…jsonl` 10 to 11. All three new rows are `run-28617b6b/s0011`.
- **Nothing else changed.**

**N2 details**

- The body of `post_review.diff` is byte-identical to my diff after its 4 header lines (`cmp` exit 0). Its `index ba3bc96..1ffb032` line is the same as mine, and `git hash-object` confirms both blob ids.
- The tree's report starts with `git show 8e4b28f:` (54996 B) and adds 30863 B (367 lines) after it. It contains 0 `<!--`.
- Two negative controls worked: a one-byte edit gives "startswith False", and an appended comment gives a count of 1.
- `append_final.out` gives 85859 / 1031 / `e04cdbe1…` for the report and 21039 / `7effb9c0…` for the diff. Both match the files, and so do README lines 157 to 160.

**N3 hunk mapping**

| Hunk (diff line) | Answers |
|---|---|
| 5 | Unlisted 15:22Z to 15:23Z change (M2); the evidence-file list (K3 and own edit) |
| 23 | K4b |
| 30 | Own G01 edit (M3); K1 for G05; K3 for G08 |
| 46 | Own citation edit and K4c |
| 55 | K4a (M4) |
| 62 | K3 |
| 76 | K1 |
| 86 | K5 |
| 102 | Own edit of the four facts (M7) and K6 |
| 125 and 132 | K3 |
| 141 | K2 |

**N4 details**

- **Values that match their files:**
  - the hashes in `brief_hashes.txt` (both briefs and the patch);
  - the `extract_reply_final.out` quote: `REVIEW.md` is 11480 B and `627c85d4…`, 11443 characters with its final newline;
  - "15:35:32Z" at `REVIEW.md:11`;
  - the outcomes column: H1, H5, H6, H7 and H8 PASS; H2, H3 and H4 FAIL (low only);
  - the K sources: V3b at `:37`, ledger `:40`, reconciliation report `:55`, sandbox `:138`, p02 `:43` and `:95`, `runner.log` lines 3 to 4 and 8 to 9;
  - 32 diff headers but 33 occurrences of the string `diff --git`, as README line 109 says;
  - the gates: 5 named, 6 `"passed": true`, 0 false, and the quoted strings at `gates_check.txt` lines 1, 32, 41, 56 and 57;
  - the `tests/` reference at line 286 only.
- **The three re-runs** (the usage totals, the ledger spans and the pyc check) are byte-equal to their earlier runs apart from the time line.
- **Times and figures that no committed output shows** (not marked wrong):
  - the 16:12Z deadline (README:120);
  - the Agent tool's 735,630 ms, 89 tool uses and 166,903 tokens (README:121, summary :960);
  - "woke 16:04:04Z", which only the git-ignored `woke.txt` shows (it says that);
  - the DIFFER line and "paths: 32 different: 0", which only git-ignored files show (they say that; my rebuild reproduces 5 different and 27 extra).

**N5 details**

- Nothing is called approved. The preregistration is "PENDING the founder" (its status line `:3` says PROPOSED), and the founder's test stays the founder's.
- All 10 G outcome cells are equal before and after (`python` comparison). The recommendation reads CONDITIONAL GO in both versions.
- The records that say nothing changed (report `:1031`, summary `:988`, README `:166`) are true.

## 4. Findings

**M1 (Low).** The `INDEPENDENT_REVIEW_C05.md` summary was edited after its recorded append, and nothing records the edit.
- **What is wrong:** `append_notes.out:5` gives 74270 B, 987 lines and `4064c7e4…`, but the committed file is 74347 B, 988 lines and `f5a2fae3…`. Its first 74270 bytes hash to `ae427fd5…`, so this is an in-place edit, not an append.
- **Reproduction:** the rebuild's file plus the git-ignored `notes/independent_final.md` (2788 B) gives exactly 74270 / 987 / `4064c7e4…`.
- **The change:** one sentence at line 951, "Unlike the check above, this one covers text that session 11 wrote itself." The sentence is accurate: line 906's check covers session 10's answers.
- **Unrecorded:** neither README lines 144 to 155 nor `post_review.diff` shows the edit.
- **Supporting files:** `scratch/n4_summary_change.diff`.
- **Fix:** add a dated note (keep `append_notes.out:5` as it is) giving the edit and the final 74347 B / `f5a2fae3…`.

**M2 (Low).** An unlisted change, and two records disagree.
- **What is wrong:** hunk 1 changes "about 15:22Z" to "about 15:23Z" (report line 685). No K finding asks for it, and it is not among the "three edits" (report lines 1025 to 1028, README lines 145 to 148). README line 98 still says "from about 15:22Z".
- **No evidence either way:** no committed output shows either time, and the scratch files' birth times reflect later rewrites.
- **Fix:** add a dated note saying which time holds and listing the edit.

**M3 (Low).** The G01 sentence (line 736) says more than its source.
- **What is wrong:** it says "7 files were edited, and every other changed record only had lines appended". The source, `history_diff_1087174_8e4b28f.out` lines 3 to 9, 18 and 30, lists 336 added, 11 append-only, 2 insert-only (`tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py`) and 7 edited.
- **Fix:** "…7 edited, 2 test files had lines inserted, 11 had lines appended, 336 were added".

**M4 (Low).** K4a is only partly answered (line 771).
- **What is wrong:** "2 claims not supported…: ledger F8's three probe token figures" equates 2 claims with three figures. F8 (`ledger/REVIEW.md:151-156`) also names the run's window, and K4a's own fix named the window too.
- **Fix:** "2 claims (ledger F8: three probe figures and the run's window)".

**M5 (Low).** Line 1008 says more than the other records.
- **What is wrong:** "The files it named are in `scratch/` beside it." But `REVIEW.md` lines 88, 98 and 100 name `mut_edit.md`, `mut_comment.md`, `cycle_base.md` and `base/`, and none of them were copied. README lines 129 to 130 and summary lines 962 to 964 say so.
- **Fix:** add "except its mutated copies and its copies of committed files".

**M6 (Low).** The README's sections are out of order.
- **What is wrong:** §6 (line 162) comes before §5 (line 171).
- **Fix:** add a note; do not renumber.

**M7 (Low).** The fourth fact under "Why not NO-GO" (line 939) rests on one snapshot.
- **What is wrong:** "No link, FIFO or directory in place of an agent file" rests on a single check at 15:36:08Z (`agent_files_check.txt:1`). That check cannot show the state at the ends of sessions 3 to 10, when the runner read those files. "So far as the checks found" softens the claim, but the other three facts are backed by checks covering the whole run.
- **Fix:** qualify it as "at 15:36:08Z", or cite indirect evidence (every session integrated and pushed, `runner.log`).

## 5. Commands run (exit codes)

1. `date -u`, `shasum` (0)
2. `git rev-parse` and `git log` (0)
3. `git archive` of 8e4b28f and 166aa43 into scratch; `diff -r` of the fresh archive against the tree (0)
4. `git apply` (0); `diff -rq` of the rebuild against the tree (1, differences listed)
5. `prefix_check.py`, `append_check.py` and its mutants (0)
6. `git diff --no-index` (1); `cmp` (0)
7. `diff` with process substitution (2, blocked by the sandbox)
8. `git hash-object` (0)
9. `grep`, `sed`, `cat` and `stat` (0); one zsh `echo ====` typo (1, harmless)
10. the reconstruction and the G-cell comparison in Python (0)

Supporting files are in `/tmp/claude-501/s12rev-post/scratch/`:
- `n1_diff_rq.txt`, `n1_rebuild_vs_8e4b28f.txt`
- `n2/mine.diff`
- `n4_summary_change.diff`, `n4_independent_final_scratch.md`, `n4_committed_summary.md`
- `prefix_check.py`, `append_check.py`

## 6. Finished

Fri Nov  6 16:19:55 UTC 2026
