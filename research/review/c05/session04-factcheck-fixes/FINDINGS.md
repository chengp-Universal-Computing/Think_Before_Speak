# Fact-check of the fixes: reports/RESEARCH_INTEGRITY_RECONCILIATION.md (c30f5071...) and research/proposals/CONTEXT_SELECTION_VNEXT.md (0726ce82...)

Saved by runner session 4 from the fact-checker's final reply (2026-11-06; launched about 08:17Z;
the checker says it finished at about 08:26Z; 19 tool uses, 450,310 ms by the Agent tool's figures).
The brief told the checker the harness might refuse a findings file, so it wrote none. The text below
is the reply as received. Session 4 answered R1 to R8 after it (R4: `grep -n` confirmed the
checker's numbering). The checker's scripts and outputs are the `fc_*` files in this folder.

---

I checked the current text of both documents against the clean HEAD copy (`13062db`, at `/tmp/claude-501/fc_fix_head`) and the working-tree files. All 38 findings (K1 to K19, S1 to S19) are answered, but the fixes added 8 new problems: none high, 1 medium, 7 low. No new sentence reads as an approval. Finished at about 08:26Z, before the 08:36Z deadline.

Line numbers count newlines only. "RIR:N" is a line of `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`, "CSV:N" a line of `research/proposals/CONTEXT_SELECTION_VNEXT.md`, and "TB" is the taskbook.

## Findings

**R1 (medium, omission). RIR:118-122, §5 field 4.** "Appended by session 4: a dated note in `research/candidates/pool.json` … and the addendum at the end of `reports/VALUES_02_SECURITY_REVIEW.md` (from line 180). The other corrections of §2 were appended by session 3."
- `git diff HEAD -- reports/INDEPENDENT_REVIEW_C05.md` shows that session 4 also appended "## Note, 2026-11-06 (added by runner session 4; the text above is unchanged)" at working-tree lines 393-400. The note marks line 372's "Still open" item as done and lists the RIR, CSV and AUDIT-0002 as not yet reviewed.
- `git diff --stat HEAD` also shows 38 lines added to `reports/CYCLE_05_STABILIZATION.md` (session 4's narrative).
- This is the same kind of omission as K19.
- Fix: add "and a dated note at the end of `reports/INDEPENDENT_REVIEW_C05.md` (from line 393)", and optionally session 4's narrative in the cycle report.

**R2 (low, missing reference). RIR:66, C14(b).** It quotes the pre-launch Reviewer and calls the point "values follow-up F4", but gives no file or line for either.
- The content is right. The quote is verbatim at `research/review/c05/values-0.3/REVIEW.md:22`.
- F4 has parts (a) and (b), both at `research/review/c05/values-0.3-followup/REVIEW.md:119-124`.
- Fix: cite both files.

**R3 (low, inference stated as fact). RIR:100.** "G10 stays UNKNOWN until it exists."
- `CYCLE_05_STABILIZATION.md:253` says only "the preregistration is not written yet (objective 4) | UNKNOWN".
- Fix: "G10 is UNKNOWN because it is not written yet (line 253)".

**R4 (low, reference). CSV:35** cites "E34:1028-1031, 1050-1058".
- Line 1028 is blank, and "sonnet passes 61 of 62" runs onto E34:1032.
- Fix: "E34:1029-1032, 1050-1058".

**R5 (low, scope). CSV:66-67, C1.** "On the same workspaces, linker v2 alone raised success from 0.287 to 0.597 (E44:825)."
- The sentences before it describe EXP-0034's arm 3S workspaces (E34 plan:53-69), where 3S scored 0.378 (FINAL:128).
- E44:825 is EXP-0044's held-out Q9: "3S2 (linker v2) against 3S (linker v1), the same sender workspaces". Those workspaces are shared by EXP-0044's two arms; they are not EXP-0034's.
- Also, "No record measures what the blind workspaces lacked" is a blanket negative that nobody can have checked against every record.
- Fix: "In EXP-0044, with both linkers over the same blind sender workspaces, linker v2 raised success from 0.287 to 0.597 (E44:825)", and "No record cited here measures …".

**R6 (low, reference). CSV:58-60, C2.** "a possessive cut that yields false links (F1) … (F2; FINAL:524-526)".
- FINAL:524-526 says only "a possessive cut (F1)".
- "False links" comes from `research/review/records/REV-0008.json:34` (the F1 entry).
- Fix: cite REV-0008 for F1's effect.

**R7 (low, reference). CSV:38, and C4 at CSV:73-74.** "These counts use checker v1's forbidden patterns, which EXP-0047 found to count mentions on arm 3S" is cited only to E34:1039-1044 and 1056. Those lines name neither the checker nor EXP-0047.
- The support is FINAL:584-588. Line 585 says "checker v1's forbidden pattern matches the mention"; line 588 says "Its 'forbidden kept out' counts understate arm 3S".
- C4 cites only "(EXP-0047)", and it drops "or rejected" from the framing.
- Fix: add FINAL:584-588 in both places, and restore "or rejected".

**R8 (low, conclusion presented as following from evidence). CSV:76-77, C4.** "So a sender that carries history must mark which value is current, and an evaluator must score uses, not mentions."
- The first half does not follow from the evidence cited. In EXP-0047 the packets already framed the old value as "previous" or "rejected", and the right value was used (FINAL:584-585).
- The arm 5 point is the record's suggestion, not a registered result (E34:1043-1044).
- Fix: "This design therefore requires …", so it reads as a design rule rather than a finding.

## Findings checked as answered

**K1 to K19 (reconciliation report):**
- K1: matches TOKEN_LEDGER_AUDIT:72-76.
- K2: matches TOKEN_LEDGER_AUDIT:3-5. The sums are consistent: 2,761,233,389 − 2,743,426,123 = 17,807,266, which is 10,725,988 + 7,081,278 (TOKEN_LEDGER_AUDIT:73-74).
- K3: TB:485 and 487.
- K4: AUDIT-0001:75-81, and INDEPENDENT_REVIEW_C05:339-340, including "the gate is unaffected".
- K5: TB:751 is under §10's "Coverage Verification" (lines 707 and 738).
- K6: the FOUNDER_DECISIONS:30 quote is verbatim.
- K7: CYCLE_05:250.
- K8, K9: answered.
- K10: TB:18 and preflight_git.txt:69-71.
- K11: `git blame` shows that every addendum or section the §2 intro relies on is from `13062db`, so the claim that session 3 appended the other corrections holds.
- K12: RUNNER_RECOVERY_AUDIT:72-73 and 186-187 ("low; not re-checked by session 3"), and EXP-0051:40-41.
- K13: now C11, matching TOKEN_LEDGER_AUDIT:21, 100, 118 and 159-167.
- K14: now C12 (inventory line 330, pin proposal line 401, protocol review line 604) and C13 (INDEPENDENT_REVIEW_C05:337-339; addendum from line 602).
- K15: now C14(a), matching VALUES_02:171.
- K16: session03-factcheck FINDINGS:8-10.
- K17: TB:220, in §2.
- K18: CYCLE_05:190-196, 253 and 262.
- K19: the pool note and VALUES_02:180-190 are now listed (but see R1).

Other new reconciliation text that is correct:
- The 07:57:47Z hash time (`brief_hashes.txt`).
- The raw U+2028 at VALUES_02:147 sits between `p` and `q` in the F3 bullet of session 3's addendum.
- H10's "no planted file … at 07:18Z" (INDEPENDENT_REVIEW_C05:216-225).
- C14's quotes (VALUES_02:96 and values-0.3/REVIEW.md:22).

**S1 to S19 (proposal):**
- S1: all four comparison numbers are at E44:825 and 829-832.
- S2: FINAL:128 and E34:1105-1106.
- S3: FINAL:127.
- S4: the numbers and the quote are verbatim at E34:1039-1044.
- S5: FINAL:524-526 (but see R6).
- S6, S7: E34:1031-1032, 1054-1055 and 1058.
- S8, S12: answered.
- S9: E34 plan:53-56, 67-69 and 70-74 (but see R5).
- S10: FINAL:129.
- S11: FINAL:582-587.
- S13: E34:1052-1053, and the E34:1115 quote is verbatim; EXP-0024:1537.
- S14: FINAL:130 gives the 16%.
- S15: `cycles_c05.json` line 17 is the fourth entry of "objectives"; TB:854.
- S16: the docstring says "(candidate, opt-in)", and `tbs/candidates/` holds the four renderers.
- S17: TB:736 is quoted verbatim.
- S18: the wording now uses "would" and "meant to".
- S19: TB:858 is quoted verbatim.

## What I did not check
- Text that no finding touched, for example RIR:7's 13:04:01Z and the proposal's design sections §4.1 to §7.
- I took arm 2 to be full context in EXP-0044 (CSV:37) from FINAL:127 and the matching arm design; I did not open EXP-0044's arm definitions.
- REV-0008 beyond its F1 entry.
- The content of `pool_append_only.out` (the first checker read it).
- Tests, gates and push status.
- CSV:5, "No experiment was run for it", cannot be verified.

My scripts and their outputs (`fc_rir`, `fc_csv`, `fc_more`, as `.py` and `.out`) are in `/Users/user/Think_Before_Speak/research/review/c05/session04-factcheck-fixes/`. Following my instructions, I wrote no findings file; this reply is the only copy of the findings.
