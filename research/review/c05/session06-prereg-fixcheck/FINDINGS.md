# Fresh-context check of the fixes: the checker's reply

Saved verbatim by session 6 from the Agent-tool result. The checker reported at about 10:39:14Z:
512,015 ms, 19 tool uses, 125,422 tokens (Agent-tool figures). Its brief is `BRIEF.md` in this
folder, and its inputs are in `fixcheck_brief_hashes.txt` (10:31:17Z).

---

# Fix-check of `BENCHMARK_VNEXT_PREREGISTRATION.md` (Cycle 05, session 6)

The revision fixes 20 of P1 to P23, fixes 3 in part (P4, P11, P20), and leaves none unfixed. Every new number and quotation checks out, but the fixes bring in new design problems: two medium (R1, R2) and one low-medium (R4). I edited nothing in the clean copy. My scratch scripts are in `/tmp/claude-501/fixchecker.6Z310Z/s/` (`exact.py`, `extra.py`, `wb.py`).

**What I confirmed**
- **Inputs:** all nine hashes in `fixcheck_brief_hashes.txt` match the files.
- **Script rerun:** `python3 -I -B research/experiments/C05/session06/sample_size.py` gives output byte-identical to `sample_size.out`. Every number in §4.2 and §5.2 matches it: the table, 0.2524, 0.864/0.969, 0.969/0.719/0.474, 0.847/0.972, 0.810, 62, 0.873/0.694, 0.860/0.328, and 1,800, 2,160 and 120 calls.
- **Exact power (my own calculation):**
  - 51 tasks gives 0.7999 and 52 gives 0.8078, so "52 is the smallest" holds.
  - At 60 tasks: H1 0.8616, H2 0.9678/0.7190/0.4781, H3 (TOST) 0.971/0.8437.
  - Bonferroni: 62 tasks gives 0.8004, 61 gives 0.793.
  - "Optimistic by at most 0.004" holds at every point (largest gap 0.0034).
- **Citations and quotes, all correct:** taskbook lines 167, 713, 714, 740, 751, 766, 768, 796, 804, 807, 811, 814, 816, 818, 850, 856, 858, 959, 1057, 1061 and §15; E44:121-123, 158-159, 814-819, 825, 829-832, 854, 881-882; the EXP-0044 plan lines 82 and 148; H-0001 lines 13 and 19; EXP-0019 line 92; the companion proposal lines 106, 120, 130, 155-158, 161, 163-164 and §7.
- **Code claims, all correct:** `measure` counts whitespace words; `t01` is a valid slug; the `_SEED` pattern; Cf characters are refused; ZWNJ, ZWJ and the soft hyphen are Cf; U+FE0F and U+034F are Mn, U+3164 and U+115F are Lo, U+2800 is So, U+E000 is Co; SFS choice 4.

## New findings

**R1 (medium). Checking the ceiling first turns a clear C loss into "not informative".**
- Where: §4.2 H1, "The ceiling verdict below is checked first … Ceiling: not informative if B's mean TCA is 0.95 or more"; §11, "reports 'not informative' for H1, not a null".
- Evidence: take B = 0.96 and C = 0.80, with the 95% interval of d(C, B) entirely below 0. The verdict is "not informative" although the pipeline clearly lost accuracy. This is P3's pattern moved into the guard.
- Also: H2 is "tested only if H1 is supported" (line 182). So when B ≥ 0.95, neither H1 nor H2 gives any verdict, whatever §4.2's "H2 … no guard" says.
- Fix: add an H1 outcome "C worse" (upper bound below 0) and check it before the ceiling guard. Say what is reported for H2 when H1 is not supported.

**R2 (medium). B's word limit is a cap and H1's length test is one-sided, so a B that writes short blocks "Supported".**
- Where: §3 arm B, "Its word limit is arm C's word count … never truncated"; H1, "C's mean message words are at most 1.10 times B's … Length not matched (not decided)".
- Evidence: if B obeys its limit, C/B is at least 1, and a mean undershoot of about 9% pushes it past 1.10. P4 raised "A model may write well under its limit"; the revision only adds a pilot report (§5.3 item 4) and no rule.
- The stated power (0.864) ignores this condition.
- Fix: give B a target ("about N words") with a preregistered band (for example 0.9N to 1.1N) and one re-prompt if it falls outside. Make the pilot's C/B ratio a calibration condition. Say that the power figures assume the length condition holds.

**R3 (low). The frozen-intent rule does not say who writes the SFS intent.**
- Where: §3, "refuses any SFS whose intent is not byte for byte the same"; §10 item 3.
- Evidence: today only the form is checked (`selected_fact_set.py:199-201`), and `vnext_harness.py:110` uses `sfs["intent"]`.
- Effect: if the model must copy the intent, a changed quotation mark or space voids the SFS. By §3, C and D then score 0, a "selection failure" that has nothing to do with selection. It is also unclear whether the repair turn applies.
- Fix: the driver writes the frozen intent into the SFS and records and discards the model's version. The byte check then guards the driver.

**R4 (low-medium). Amendments now close earlier, but nothing covers defects found after that.**
- Where: §8, "Allowed only before the first confirmatory sender output … After that, nothing about … the analysis changes"; §3, the identity rule.
- Effect: a task whose SFS passes `problems` and `span_problems` but fails the identity or intent check has a harness defect. Read literally, it has "no valid SFS", so C = 0 in H1. P14 said "An identity failure can only appear during the run"; the revision moved the check earlier but gave it no handling.
- No route exists for checker or labeller bugs either, and the text does not say where amendments are recorded relative to the registered hash of this document.
- Fix: an identity or intent failure stops the run before any receiver call. The stored sender outputs are re-assembled after a reviewed fix, with no new sender calls, and the fix is recorded as a dated deviation. Later defects are reported as deviations, with both the registered and the corrected analyses.

**R5 (low). §5.3 contradicts itself on whether the pilot looks at C, and the prompt-revision rule has no parity.**
- Item 6 says the pilot "never looks at C, C\* or D". But items 1, 3 and 4 revise prompts after the pilot, run the whole pipeline, and report the C/B word ratio.
- "Both may be revised" does not require equal treatment, which P11's fix asked for.
- Fix: item 6 should read "its calibration rule never uses C's, C\*'s or D's results". Allow revisions only for listed defect kinds, applied to both prompts, and never tune a prompt on pilot accuracy.

**R6 (low). The interactive condition's arm order is not defined, and taking C\* out of the 5-arm rows unbalances it.**
- Where: §6.1 "arms A to D"; §7 "each arm takes each slot equally often".
- Evidence: `wb.py` ran `vnext_harness.assignment` on t01 to t60 with arms A to E, for 3 seeds. With 5 arms each slot is used 12 times. With E dropped, arms A to D take the four slots 12/18/18/12 or 18/12/12/18.
- Fix: register a separate 4-arm assignment for the interactive condition, or say that its order is not balanced.

**R7 (low, UNKNOWN). The status block's pointer to the answers cannot be checked.**
- Where: status block, "the answers are in `research/experiments/C05/session06/README.md`".
- Evidence: the clean copy's `session06/` holds only the sample-size script and its two outputs, and the README is not in the hash list.
- Fix: include the README, hashed, in the next check's copy.

**R8 (low). Measuring length in words leaves token density unchecked, and one leftover phrase still says "token".**
- Where: §4.2, "The token conditions use the words …"; `vnext_harness.py:67` counts `len(text.split())`.
- Effect: a date, an id or a "key: value" pair counts as one or two words. A key-dense C can carry more tokens per word than B's prose, and the provider's prompt tokens include the shared parts.
- Fix: call them "length conditions". Report a token count for the message alone (prompt tokens minus a fixed call with no message), and the C/B token ratio beside the word ratio.

**R9 (low). §12 leaves out rules the revision added.**
- Missing: the receiver retry rule (§8, "retried up to 2 times"; item 9 lists only the senders' rules); H2's requirement that the sensitivity analysis agrees; "Every selector runs before any summarizer"; the model-version re-run rule; how C\*'s fact statements are written.
- Fix: add them to items 5, 6 and 9.

**R10 (low). C against C\* is not selection alone either.**
- Where: §1, "selection alone … through the same renderer"; §3, "gold facts, written as an SFS".
- Evidence: the renderer prints each fact's free-text statement (SFS docstring choice 1). C's statements come from the selector model and C\*'s from the gold authors, and C\*'s length is not matched to C's.
- Fix: specify how C\*'s statements are produced (a template or the gold span), say that missing facts carry no answers, and note what still differs in §1 and §11.

**R11 (low). Labels and stale reasoning.**
- `sample_size.out:67` and `:73` are both headed "2f", and §5.2 cites "§2f" for both 52 and 60 tasks.
- §5.2 justifies the ±0.10 equivalence margin with 40-task figures. At 60 tasks the ±0.05 margin has power 0.971 at SD 0.10 and 0.636 at SD 0.15 (my calculation).
- Fix: rename one section 2g and add the ±0.05 figures at 60 tasks.

**R12 (low). H3's power once tasks without a valid SFS are dropped.**
- Dropping up to 10% of tasks leaves 54. TOST ±0.10 at SD 0.25 then has power 0.791 (0.953 at SD 0.20), below 0.80 at the design point.
- What H3 measures also becomes the format effect on tasks where selection succeeded.
- Fix: state this and show the power at 54 tasks.

**R13 (low). Sender calls are not counterbalanced.**
- "Every selector runs before any summarizer" (§3), but the assignment balances drift only across receiver calls (§7).
- Fix: run each task's selector and then its summarizer in turn, and run the summarizers for tasks without a valid SFS last.

## P1 to P23

| Id | Verdict | Where in the revised text |
|---|---|---|
| P1 | fixed | §3 "The frozen intent"; §10 item 3 (no run until made); §4.3 Semantic Fidelity. See R3 |
| P2 | fixed | §1 table; §3 "Same sender model"; §11 first bullet; C\* recommended (reported only). See R10 |
| P3 | fixed | §4.2 H1, length verdict only when the accuracy conditions hold. See R1 |
| P4 | in part | §4.2 "Length is measured on the message alone"; §5.3 item 4. B's undershoot and token density have no rule (R2, R8) |
| P5 | fixed | §3 "Sender failures" (2 retries for both); arm B row, the median limit |
| P6 | fixed | §4.2 "Tasks without a valid SFS" (excluded from H3, counted, 10% limit) |
| P7 | fixed | §4.2 H3, combined outcome ("D better, by less than 0.10") |
| P8 | fixed | §5.2 design point SD 0.25; 60 tasks; R = 3 not relied on |
| P9 | fixed | §3 (concept graph, elicitation); §4.1 (Critical Fact Coverage); §12 item 10 |
| P10 | fixed | §3 "Verification in this benchmark"; §11; §12 item 10 |
| P11 | in part | §5.3 item 1 freezes the prompts, but revision parity is missing and item 6 conflicts (R5); §11 ladder noted |
| P12 | fixed | §4.2 H1 guard at B ≥ 0.95; H2 and H3 have no guard. See R1 |
| P13 | fixed | §8 "Missing data" (denominator; H2 needs the sensitivity analysis to agree) |
| P14 | fixed | §8 "Order of the calls", "Amendments"; §3. See R4 |
| P15 | fixed | §8 "Intervals" (t decides, method-sensitive flag); §5.2 exact n of 52 (verified) |
| P16 | fixed | §7, §9 (`t01 … t60`); §10 item 6 (docstring) |
| P17 | fixed | §2 (EXP-0019 Rule 2, H-0001:19, EXP-0019:92) |
| P18 | fixed | §2 (7 and 8 tasks; 108/108, 123/124) |
| P19 | fixed | §12 items 3 to 10. New omissions in R9 |
| P20 | in part | Appendix row for line 814 added; the output limit still has no number and is deferred to §12 item 3 |
| P21 | fixed | §5.2 (60 is a multiple of 4 and 10; 52 of 4 only; 64 or 70 under Bonferroni) |
| P22 | fixed | §12 items 14 and 16; status block (line 856 and D-07) |
| P23 | fixed | §4.3 Critical Fact Coverage (labeller for B, C, C\*, D); §11 |

## Overall verdicts

| Check | Verdict | Why |
|---|---|---|
| 1. Each answer | **FAIL** (minor) | 20 fixed, 3 in part (P4, P11, P20), 0 not fixed |
| 2. New errors in the fixes | **PASS** | Every number matches the rerun and my exact power calculation; every new citation and quote is correct. Only the README pointer is UNKNOWN (R7) |
| 3. New design or statistics problems | **FAIL** | The ceiling-first rule protects C (R1); B's undershoot can block H1 (R2); nothing covers defects after amendments close (R4); plus lower items |
| 4. Consistency | **FAIL** (minor) | Section references and the appendix match the body, but §12 misses the new rules (R9), §5.3 contradicts itself (R5), and "token conditions" is a leftover (R8) |

Finished: Fri Nov 6 10:39:14 UTC 2026.
