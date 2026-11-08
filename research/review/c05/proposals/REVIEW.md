# Review of topic `proposals`: Cycle 05 context selection proposal and vNext benchmark preregistration (G10)

## 1. Verdict

**PASS.** Every check passed and no finding is high. I reproduced every number, hash, command and citation I checked from the commit, or found it printed in the cited record. The preregistration is independently reviewable (G10 PASS). There is one medium design gap (F5) and nine low findings, and all of them should be fixed before registration.

## 2. Provenance

- **Briefs.** At 12:10:21Z, `shasum -a 256` gave `b8b31209…c57` for `BRIEF_COMMON_REVIEW_PHASE.md` and `83ced7a6…5f3` for `proposals/BRIEF.md`. Both match the launch message. I read both from the working tree, common brief first.
- **Commit.** In the real repository, `git rev-parse HEAD` and `git rev-parse dev/tbs-stabilization-cycle-05` both print `1087174e75b08dc759ee4a251197a4d83638cd46`. `git cat-file -t` gives `commit`. `git merge-base --is-ancestor dde1634 1087174` succeeded, so `dde1634`, which the proposals cite for FINAL:N, is an ancestor.
- **Clean copy.** `/tmp/claude-501/s08rev-proposals/tree`. My `scratch/verify_tree.py` recomputes the git blob SHA-1 of each file against `git ls-tree -r 1087174`. It printed `commit_files 1226, match 1226, missing 0, different 0, extra 0` before my work (`verify_tree.out`) and the same again after it (`verify_tree_end.out`).
- **Where I ran code.** I ran `sample_size.py` read-only in the clean copy (`-I -B`). Tests, the mutation check, the CLI and my imports ran in `scratch/work`, a `cp -R` of the clean copy. I made no writes to the clean copy or the repository and no git writes.
- **Reading rule.** I did not read any `orchestrator/state/handoff*`. I read development checks only after my own checks were done, and only to verify citations: the severity headings of `session06-prereg-check/FINDINGS.md` and `session06-prereg-fixcheck/FINDINGS.md`, and line 10 of `session04-factcheck-csv/FINDINGS.md`.

## 3. Checks

| Id | What was checked | Command or file | Observed | Outcome |
|---|---|---|---|---|
| R1 | Taskbook §10 (lines 718–768) against `CONTEXT_SELECTION_VNEXT.md` | Both files read in the clean copy | **Pipeline:** raw intent → elicitation → selection → coverage verification → rendering, at proposal lines 91–92, with the stage table at 117–122. **Six statuses:** line 104. **EXP-0047 lesson:** C4 at lines 76–82 and §5 at line 150. **Four renderings:** line 122. **Evaluation principle:** lines 146–148. **Targeted questions:** line 119. **Line 736:** lines 154–156. **Why the linkers omitted values:** §3. **Gaps:** line 762 is not restated (F7); the coverage check is optional (F8) | PASS |
| R2 | Taskbook §11 against the preregistration, and its appendix | Preregistration read in full; appendix lines 770–795 checked row by row | **Arms A–D:** §3. **C and D carry identical facts:** the identity rule, lines 117–128. **The 11 controls (802–812):** §5.1, §7, §8, §9, §10, §11. **The 11 metrics (824–834):** all in the §4.3 table, lines 245–257, with TCA primary in §4.1. **The 7 steps (842–848):** §4.2, §4.1/§4.3, §4.2, §5.2, §5.1/§7/§10.7, §9/§10.7, §12. **Scope (854–858):** status block, lines 9–14. Every appendix row points at a section that answers it | PASS |
| R3a | Re-run `sample_size.py`, byte for byte | `python3 -I -B research/experiments/C05/session06/sample_size.py` from the clean copy root | Exit 0, stderr empty. `cmp` reports identical. Both files have sha256 `cac159310a7c8019ed44fb6cc5758e73c767e9fc5a98dbe52da552d630c64f0a` | PASS |
| R3b | Power and sample size, computed independently | `scratch/exact_power.py` and `exact_n_table.py` (my own code: exact noncentral t and exact TOST by integrating over the χ² of s²; χ² mass check `1.000000`) | **Exact superiority power at δ 0.10, SD 0.25:** 51 tasks 0.7999, 52 tasks 0.8078, 60 tasks 0.8616 (quoted 0.864). At 60 tasks and SD 0.20: 0.9678 (quoted 0.969). **Non-inferiority at 60 tasks:** 0.9678, 0.7190, 0.4781 (quoted 0.969, 0.719, 0.474). **TOST ±0.10:** 60 tasks 0.8437 and 0.9710 (quoted 0.847, 0.972); 54 tasks 0.7911 and 0.9525 (quoted 0.794, 0.955). **TOST ±0.05 at 60 tasks:** 0.9710, 0.6358, 0.2145 (quoted 0.972, 0.638, 0.209). Every quoted power is within 0.004 of exact, as §5.2 says. **Bonferroni:** the exact n at SD 0.25 is 62, as quoted. **§5.2 table:** 13 of its 15 cells are the exact smallest n (F9) | PASS |
| R3c | Decision rules that could favour one arm | §4.2, §3, §5.3, §8; `exact_power.out` (H1's full rule) | **H1 order:** "C worse" is decided before the ceiling guard, so a C loss cannot become "not informative". **H1's +0.05 floor** leaves power the same at SD 0.25 (0.8616) and slightly lower at SD 0.20 (0.9653 against 0.9678). **Tasks without a valid SFS:** C scores 0 in H1 and H2, which works against C; they are left out of H3, so they cannot push it toward "equivalent". **H1 then H2:** a fixed sequence, so the error rate stays at 0.025. **Disclosed tilts toward C:** the repair turn (lines 161–163), the pilot ladder (650–653) and the gold mirroring the SFS (654–656). **Not, or only partly, disclosed:** F4 and F5 | PASS |
| R4 | Design validity (taskbook §17 D) | Code `vnext_harness.py:144-182`; `cli_checks.out`; `git ls-tree` | **Selection and format can be separated:** D against C uses one SFS, and `assemble` refuses unless `identity` passes (lines 163–168; smoke identity PASS). C against C\* uses the same renderer. **Ceiling risk:** handled by the difficulty rules (286–296), the pilot rule B ≤ 0.90 (367–373) and the H1 guard. **Leakage:** receivers run in fresh contexts (421–422); only C's word count reaches B; the answer key goes only to the stand-in (282–285). **Frozen intent:** the harness half refuses a different intent and a different task as `harness_defect` (exit 1 each); the driver half is not built, as disclosed at 558–559. **C\*:** reported only. **Length:** C is matched to B by the 0.9N–1.1N band plus H1's condition. **H3:** has no length rule (smoke D 954 against C 610 characters), but lengths are reported (§6.2). **No confirmatory step:** `research/benchmarks/data` holds only `elicitation_v1.jsonl` and `elicitation_holdout_v1.jsonl`; vNext files at the commit are the harness, its tests, the smoke SFS, the two proposals and a brief; no seed was drawn | PASS (F4, F5, F8) |
| R5 | Names, commands, schemas and hashes in §3, §7, §9, §10 and the dated notes | `git show <c>:<f> \| shasum -a 256`; `assign_checks.out`; `cli_checks.out`; `unit_two_modules.out`; `mutate_check_rerun.out` | **Hashes:** all 8 in the §9 tables match (`352760b`: `a546490d…`, `35fd5a2b…`, `f73eb63b…`, `cc6215b2…`; `1087174`: `a546490d…`, `4e2ba197…`, `f73eb63b…`, `22c037e1…`), and `session05/final_hashes.txt` agrees. **Signatures:** `assemble(task_id, context, sfs, summary=None, *, intent)`, `verify_assignment(record, expected_hash=None)`, `verify_manifest(root, manifest, expected_hash=None)`. **Constants:** `ASSIGNMENT_ALGORITHM` is the quoted string; `_SEED` accepts 64 characters and refuses 65, empty and a space. **Ids:** `T1` refused with "items must be slugs or single capital letters" (exit 2); `E` accepted and `C*` refused. **Balance at 60 tasks:** every slot 15 (4 arms) or 12 (5 arms); every ordered pair adjacent 15 or 12 times; dropping E from the 5-arm rows gives exactly 12/18/18/12 and 18/12/12/18. **`--verify`:** right hash PASS (exit 0), wrong hash FAIL (exit 1), no `--expect` a usage error (exit 2). **Smoke:** A 259, C 610, D 954 characters. **Docs:** the §9 CLI block equals docstring lines 45–49. **Pinned digests** at `test_selected_fact_set.py:769` and `test_vnext_harness.py:703`. **`render_packet`** calls `packet02.build` and `render_markdown` (lines 556–557). **Tests:** `Ran 116 tests … OK`. **Mutants:** `survivors: 1 of 35`, which is N5. **Not recomputable:** the intermediate hashes `c725e488…` and `b55e1714…` agree with `session07/README.md:101`, but no commit holds that version | PASS |
| R6 | Governance | Greps; both status blocks; proposal §7; preregistration §12 | Both titles say "PENDING the founder", both statuses say PROPOSED, and §12 says "all PENDING". "approved" occurs 4 times in the preregistration (lines 3, 16, 265, 628), each negative or conditional. Every occurrence of "registered" or "frozen" describes a future step. §12 item 1 puts the whole document to the founder, but some choices are not itemised (F6) | PASS |
| R7 | Citations | `citations_extract.txt` (every cited range printed) and greps | **Correct:** every FINAL line (127–130, 176–179, 222–224, 520–526, 581–588 at `dde1634`); E34 1029–1044, 1050–1058, 1114–1115; E34 plan 52–56, 67–74, 80; E44 121–123, 158–159, 814–832, 854 (header: column 2 is 108/108, column 5 is 123/124), 881–882; EXP-0024 1529–1537 (4+4+4+8 = 20); H-0001 lines 13 and 19; EXP-0019 line 92; EXP-0044 plan lines 82 and 148; taskbook lines 713/714, 736, 740, 751, 766/768, 796, 807, 811, 814, 816/818, 850, 854, 856, 858, 959, 1057, 1061; D-07 at taskbook line 167; REV-0008 F1 (the possessive cut); `cycles_c05.json` objective 4; the `model_elicitor` docstring; `by_task` `{2: 144}`; the development-check counts. **Quotes:** verbatim. **One imprecise attribution:** F10 | PASS |
| G10 | Is this an independently reviewable benchmark preregistration (taskbook line 959)? | All of the above | This review was carried out from the commit alone. Every figure reproduces from a committed script over committed records. Hypotheses, thresholds, analysis, randomization and hashes are explicit and checkable. What does not exist yet is listed in §10, and every decision is PENDING in §12. **Not blockers for G10, but blockers for registration:** §10 items 1–7 must be built and reviewed; F5 should be settled before prompts are frozen | **PASS** |

## 4. Findings

**F1 (Low). The session 6 record still describes the first version without a marker.**
- `research/experiments/C05/session06/README.md:13` says "the sample-size reasoning (40 tasks)" and "19 decisions for the founder".
- Line 33 says "The proposal's §5.2 takes 0.20 as its design point."
- The final document uses SD 0.25, 60 tasks and 20 decisions. The change is recorded later, in §6 (P8, P19), but nothing at §1 or §2 points there.
- *Fix:* add a dated note below §1 and §2 pointing to §6 and §8. Do not edit the original text.

**F2 (Low). H2's power at the design-point SD is not stated.**
- §4.2 (line 217) and §5.2 (lines 329–330) quote H2's power only at SD 0.10, 0.15 and 0.20.
- At the design point, SD 0.25, `sample_size.out:76` prints 0.326; my exact value is 0.3314.
- H2 is also tested only if H1 is supported, so its unconditional chance of "non-inferior" is lower still.
- *Fix:* state 0.326 at SD 0.25, and note the gating.

**F3 (Low). The call counts leave out B's re-prompt.**
- §3 (line 90) gives the summarizer "one more" prompt when its length falls outside 0.9N–1.1N.
- §5.2 (line 349) and `sample_size.out:91` count only "120 calls, plus at most 60 selector repairs and up to 2 retries per sender call".
- *Fix:* add "at most 60 summarizer re-prompts", in a new version of the script with a new output file.

**F4 (Low). Arm B is the only arm without the frozen intent, and no default is proposed.**
- Arms A, C and D open with the frozen intent: `render_full_context` (`vnext_harness.py:100-105`) and `render_prose` (`selected_fact_set.py:442`, `paragraphs = [sfs["intent"]]`).
- B is "the summary text alone" (`vnext_harness.py:28-29`, lines 172–173).
- §3 says "the arms differ only in the message". §12 item 9 (lines 719–720) raises the question but recommends nothing, and §11 does not list it as a risk to H1.
- B's target N is C's word count, which includes C's intent words.
- *Fix:* propose a default (for example, B also opens with the frozen intent, counted the same way), or list the asymmetry in §11 as a risk to H1.

**F5 (Medium). Nothing anchors the quality of B's summarizer prompt, though B is H1's comparator.**
- B is "the sender model … with a frozen summarizer prompt" (line 90). §10 item 3 (line 614) only says the prompt must exist and be reviewed. §5.3 controls revisions, not the starting quality.
- The people who write that prompt also designed C. Nothing requires B to be a strong conventional baseline.
- The project's own conventional digest reached 0.992 (E44:831). A weaker B would make H1's "supported" easier to reach without any real selection gain.
- *Fix:* require B's prompt to be the arm-5 digest writer's prompt from EXP-0034/EXP-0044 with only the word target added, or have it written and reviewed by a context that did not design the selector. State the rule in §3 and §10 item 3, and add it to §12.

**F6 (Low). Some choices are not itemised for the founder.** §12 item 1 covers the whole document, which mitigates this.
- §10 item 7 (line 633) requires "the model ids for every role", but §12 item 3 names only the two receivers and the sender. Missing: the labeller, the stand-in (§6.1, lines 396–397) and the task authors.
- Also missing: who authors the tasks ("blind authors in fresh contexts", line 265), the interactive condition's limit of 3 questions (§6.1), the minimal important difference of 0.10 behind n (line 311), and any token or cost ceiling (§5.2 says these are UNKNOWN).
- *Fix:* add these to §12.

**F7 (Low). The context selection proposal overstates which renderings exist, and does not restate taskbook line 762.**
- Proposal line 137 says "the other renderings are candidates in `tbs/candidates/`".
- That folder holds compact and values renderings of packet 0.2 (`compact_render.py`, `render02_compact.py`, `render02_values.py`, `render02_values_0_2.py`) plus linker and elicitation candidates. None is a structured task handoff.
- The SFS code has only `render_prose` and `render_packet`.
- Line 762 ("Do not prefer a more elaborate format merely because it is more structured") appears in neither document: grepping for `elaborate|more structured|merely because` exits 1. Neither document says how a rendering is chosen for a recipient.
- *Fix:* add a dated note listing which renderings exist and which are new, and add line 762 as a design rule (for example, prose by default, any other format only on measured benefit).

**F8 (Low). Coverage Verification only optionally checks that the required facts are present.**
- Proposal line 121 makes the "model-backed check that the task's needs are covered" optional, yet says the stage answers C3.
- Taskbook line 740 asks the stage to "Check whether required facts are present". The deterministic checks cannot detect a missing required fact.
- The preregistration discloses that C3 is not tested (lines 135–143, §12 item 10). The proposal's §7 does not list this.
- *Fix:* make the check a required part of the stage, with its own measured recall, or reword "Meant to answer" to say C3 is answered only if the optional check is adopted, and add it to §7.

**F9 (Low). Two cells of §5.2's approximate table are not the exact smallest n, and one of them is not disclosed.**
- The table is labelled "normal approximation with a t correction". `exact_n_table.out`:
  - δ 0.10, power 0.80, SD 0.25: the table says 51, but the exact power at 51 is 0.7999, so the exact n is 52. The text discloses this.
  - δ 0.05, power 0.80, SD 0.25: the table says 198, but the exact power at 198 is 0.7997. Not disclosed.
- In `sample_size.out`, at cells the proposal does not quote, the exact n is also larger:
  - Bonferroni (§2b): 13 at SD 0.10 (table 12) and 89 at SD 0.30 (table 88).
  - TOST ±0.10 (§2c): 11 at SD 0.10 (table 10).
- Line 222's "62 rather than 51" compares an exact-agreeing 62 with the approximate 51.
- *Fix:* print the exact noncentral-t n in a new script version, or footnote the cells.

**F10 (Low). One bound is cited to a line that does not hold it.**
- Proposal line 34 says "(the bound was 0.5)" and cites FINAL:128.
- FINAL:128 at `dde1634` gives 0.531 but no bound. E34:963 does: "cost (needs ≤ 0.5 of arm 2) … 0.5309: fails".
- *Fix:* add E34:963 to the source cell in a dated note.

**About my own scripts.**
- In `exact_power.out`, the sixth quantile cross-check compares 2.2981 with a reference value of 2.2958 that I typed myself and got wrong. The other five reference values match to 4 decimals. My Bonferroni n of 62 at SD 0.25 matches the session's script, which computes its own quantile.
- In `cli_checks.out`, the label "(curly quote)" is wrong. The intent I passed was `Ship the fix!`.

## 5. Commands run (exit codes)

1. `date -u; shasum -a 256` of both briefs: 0.
2. `git rev-parse HEAD`, `git rev-parse` of the branch, `git log -5`, `git cat-file -t`: 0.
3. `python3 -I -B verify_tree.py`, before (0) and after (0).
4. `sample_size.py` re-run: 0. `cmp`: 0.
5. `git show <commit>:<file> | shasum -a 256` for 4 files at 2 commits, plus `shasum` in the clean copy: 0.
6. `cp -R tree scratch/work`: 0.
7. `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness`: 0 (116 tests, OK).
8. `python3 -I -B exact_power.py`: 0 (191 s).
9. `python3 -B exact_n_table.py`: 0.
10. `python3 -B assign_checks.py`: 0.
11. `python3 -B research/experiments/C05/session07/mutate_check.py` in `scratch/work` (in memory): 0.
12. CLI runs (`cli_checks.out`):

   | Run | Exit |
   |---|---|
   | `assign` | 0 |
   | `--verify`, right hash | 0 |
   | `--verify`, wrong hash | 1 |
   | `--verify`, no `--expect` | 2 |
   | `T1` ids | 2 |
   | `arms`, right intent | 0 |
   | `arms`, different intent | 1 |
   | `arms`, wrong task | 1 |

13. `grep -rn --include=*.py`: failed in zsh ("no matches found"). Re-run without `--include`: 0.
14. Citation extraction with awk and `git show dde1634:reports/FINAL_RESEARCH_REPORT.md`: 0.
15. Read-only greps and `python3 -I -B -c` over `by_task`, `cycles_c05.json` and `REV-0008.json`: 0.
16. Severity greps of the development checks, after my own checks: 0 (the first pattern matched nothing).
17. The line-762 grep: 1 (no match, which is the evidence for F7).

## 6. Finished

`date -u` before writing: Fri Nov 6 12:25:10 UTC 2026. Finished at about 12:35Z on 2026-11-06, before the 13:00Z deadline.

**Scratch files to copy** (all in `/tmp/claude-501/s08rev-proposals/scratch/`):
- `verify_tree.py`, `verify_tree.out`, `verify_tree_end.out`
- `sample_size.rerun.out`
- `exact_power.py`, `exact_power.out`, `exact_n_table.py`, `exact_n_table.out`
- `assign_checks.py`, `assign_checks.out`
- `cli_checks.out`, `cli_assign.json`, `cli_arms_ok.json`
- `unit_two_modules.out`, `mutate_check_rerun.out`
- `citations_extract.txt`

Do not copy `FINAL_dde1634.md` (a copy of a committed file) or `work/` (a full tree copy).
