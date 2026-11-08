# Fact-check findings: research/proposals/CONTEXT_SELECTION_VNEXT.md (version sha256 34730b3d...)

Saved by runner session 4 from the fact-checker's final reply (2026-11-06; launched about 08:04Z;
the checker says it finished at 08:12Z; 40 tool uses, 533,671 ms by the Agent tool's figures). The
harness refused the checker's own Write of this file, as for the other checkers. The text below is
the reply as received; the checker's scripts and outputs are the `fc_*` files in this folder.

---

I found 19 problems in `research/proposals/CONTEXT_SELECTION_VNEXT.md`: none high, 8 medium, 11 low. Every number I checked is printed in its source. The problems are references that don't hold what they're cited for, causes stated more strongly than the records support, and some present-tense wording. Finished at 08:12Z, before the 08:38Z deadline.

**The running FINDINGS.md was not written.** The harness refused the write ("Subagents should return findings as text, not write report files"), and I did not route around it, so this reply is the only copy of the findings. My only files are the helper scripts `fc_setup`, `fc_scan` and `fc_scan2` (`.py` and `.out`) in `research/review/c05/session04-factcheck-csv/`, plus the clean copy of HEAD 13062db at `/tmp/claude-501/fc_csv_clean`. FINAL is unchanged between dde1634 and HEAD (the diffstat printed nothing).

"P:N" is the proposal's line N; "TB" is the taskbook `docs/directives/v3.1-cycle05.md`.

## Findings

**S1 (P:34, medium, reference).** Arm 3S2 against 3S, and the verdict "not better ... (size and forbidden conditions failed)", are cited to E44:829-832.
- They are in the Q9 row at E44:825 ("Condition 3 fails ... Condition 4 fails ... Not better"). Lines 829-832 are Q5r, Q5v2, Q6r and Q6v2.
- AUDIT-0001:38 itself cites "EXP-0044 record line 825".
- Fix: cite E44:825, 829-832. Also, the heading "helped" should not hide the registered verdict "not better".

**S2 (P:30, medium, omission).** "success 0.976 against ... 0.963, at 0.531 of its input tokens", under the heading "the closure works".
- FINAL:128 says in the same sentence "Q1 is not replicated, on tokens only". E34:1105-1106: 0.53 "narrowly misses the registered 0.5". FINAL:226: "missed it by 0.031".
- Fix: add "Q1 not replicated, on tokens only (0.531 > 0.5)".

**S3 (P:28, low, scope).** FINAL:127 limits this result to "on the authors' workspaces", "haiku receivers at G0" and 8 held-out tasks. The row drops all three. Fix: add them.

**S4 (P:35 and P:60, medium, overclaim).** "mentions more old ones"; "more mentions of old ones (E34:1039-1043)".
- E34 measures what receivers got wrong on forbidden-value checks (80 of 144 kept out on arm 5; 64 let in, E34:1119). It counts no old-value mentions in the digests.
- Mentions appear only as "may let a receiver copy them" (E34:1043).
- The record calls this "a reported difference; no registered question compares arm 5 with arm 3" (E34:1044), and says the counts "are not in the analysis files" (E34:1122-1124).
- Fix: say receivers kept out fewer old values on arm 5 (reported, not registered), and that the record suggests a cause.

**S5 (P:52-54, medium, misattribution).** "heads that swallow verbs and a possessive cut, so a second concept named in the same phrase is never linked (REV-0008 F1, F2)".
- The REV-0008 record says F1 is a "contract break that yields false links ... links the modifier or source concept".
- Only F2 leaves a second concept unlinked. FINAL:524-526 ties that consequence to F2 alone ("in the tail").
- No cited record links F1 or F2 to the values omitted in EXP-0044.
- Fix: "a possessive cut that yields false links (F1), and heads that take in verbs, so a second concept in the tail is never linked (F2)". Mark these as code-review defects, not measured causes.

**S6 (P:57-58, low, scope).** "Receivers then passed exactly what was carried (E34:1055)".
- That row is arm 3S, haiku only (E34:1047). Sonnet passes 61 of 62 (E34:1031-1032, 1115-1116).
- Arm 3L, named in the same paragraph, passes 18 of 62 checks on values it did not carry (E34:1054).
- Fix: "On arm 3S, haiku passed 62/62 carried and 0/102 not carried (sonnet 61/62)".

**S7 (P:32, low).** The heading "Receivers pass what the packet carries, and almost nothing else" generalises from arm 3S. In the same table, arm 3L passes 18/62 not carried, and arms 2 and 3 pass 22/24 and 24/24 (by computing derived values, E34:1058). Fix: limit the heading to arm 3S.

**S8 (P:59-62, medium, overclaim).** C4 is not a cause of omitted values; EXP-0047 is about wrong values, all checker misses (FINAL:581-588).
- Its first clause, "Value status was not explicit enough", is not shown for arm 3S. FINAL:584-586 says the right value was used and the old one appeared "under the packet's own 'previous' or 'rejected' framing", so the status was explicit there.
- Fix: present C4 as a measurement lesson and a risk for digests, or retitle §3.

**S9 (P:46-49, medium, inference stated as a supported cause).** C1, "Selection blind to the message".
- Only the workspace construction was blind (E34 plan:53-56). Linker v1 and the closure then compiled the message over that workspace (plan:67-69).
- The record's own diagnosis is about linking (E34:1036-1037). Its Developer's reading says "What the next candidate must fix is the link between the message's words and the workspace's names" (E34:1114-1115).
- On the same sender workspaces, linker v2 alone raised success from 0.287 to 0.597 (E44:825).
- No record measures what the blind workspaces lacked.
- Fix: label C1 as inferred from the arm design, not measured.

**S10 (P:33, low).** The heading "Linker v1 misses mentions" differs from FINAL:129's own heading ("finds the concepts a message names, but not at the registered precision"). The row also drops "over G0 and G1" and "which no harness case reproduces". Fix: use FINAL's framing and add the caveats.

**S11 (P:36, low).** FINAL:582-587 says two blind readers "classed" all 32 wrong values as checker misses. It also says "old or rejected value", and notes one borderline item (haiku H16 r0 r1). Fix: reflect the classification and the borderline item.

**S12 (P:43-44, with P:55-58, medium, overclaim).** "The records support four causes."
- The records state one cause, linking (C2): E34:1036-1037, E34:1114-1115, EXP-0024:1529-1536, FINAL:129.
- C1 and C3 are inferences from what the arm designs lacked; C3's "no step checked" is consistent with plan:49-69 but is not stated as a cause anywhere.
- C4 is about scoring.
- Fix: "The records state one cause (C2); C1 and C3 are this proposal's inferences; C4 is a measurement lesson."

**S13 (P:64-65, low).** The "not supported as a cause" paragraph is fair overall and could cite E34:1115 directly ("The rendering and the receivers are not the problem"). The 70/82 figure for both arms 2 and 3 is correct (E34:1052-1053). One caveat: EXP-0024:1537 attributes 2 of arm 3L's 30 omitted values to "H04's derived amount, not computed although the concept was linked right", which is on the receiver side. Fix: note the 2 of 30.

**S14 (P:38-39, medium, wrong reference).** RIR H5 (RIR:27) does not say the 22% result is "a rendering result on author packets" or that it "does not bear on selection".
- RIR H5 says it is "Unchanged and kept ... historical; stands as recorded, for 0.2 only".
- The author-packet scope is in FINAL:130, which also reports about 16% for sender-built packets (x0.8374 and x0.8360).
- Fix: cite FINAL:130, mention the 16%, and mark "does not bear on selection" as this proposal's reading.

**S15 (P:117, low, undefined reference).** The taskbook has no "objective 4" (the only uses of "objective" are TB:39 and TB:768). It is the runner's fourth objective, `orchestrator/cycles_c05.json:17`. Fix: name that file, and optionally TB:854.

**S16 (P:114-115, low, docstrings).**
- `tbs/packet02.py`'s docstring covers the 0.2 packets "with their markdown", one rendering. The other renderers are candidates in `tbs/candidates/` (`compact_render.py`, `render02_compact.py`, `render02_values.py`, `render02_values_0_2.py`), and values 0.2 is not approved (D-02).
- `tbs/model_elicitor.py`'s docstring says "(candidate, opt-in)"; the proposal drops "candidate".
- Fix: say "its markdown rendering", and add "candidate".

**S17 (P:131-132, low, misquote).** The quoted words "does not guarantee success" are not in the taskbook. TB:736 reads: "Do not presume that simply replacing deterministic extraction with LLM extraction guarantees success." Fix: quote it verbatim.

**S18 (P:44, P:104-108, P:125-127, low, status wording).** Unbuilt parts are described in the present tense: "a deterministic fact-identity check confirms", "is refused before rendering, which bounds fabrication", "the design answers each", "go into the measures". §4.3 itself says none of these exist. Fix: "would confirm", "would be refused", "is meant to".

**S19 (P:6-7, low).** "until both are approved, no confirmatory run may start (taskbook §11...)". TB:858 says the benchmark waits "until the required frozen evaluation assets and approval are in place"; the proposal drops the frozen-assets condition. Fix: quote TB:858.

## Checked and correct

- **Numbers:** all of them. That covers every figure in the §2 table, the 70/82 figures, and the counts 20, 8 and 28 of 30 (EXP-0024:1529-1536).
- **Quotes:** the three in §2 and §3 (E34 plan:55-56, E34:1036-1037, E34:1043).
- **Line references:** FINAL:127, 128, 129, 176-179, 222-224, 520-521, 524-526 (apart from S5) and 581-588; E34 plan:52, 70-74 and 80.
- **Founder decisions:** the D-01 text and its eight categories (TB:65-76; `FOUNDER_DECISIONS_C05`:28), D-03 "rejected for promotion" (FD:30; AUDIT-0001:67), and D-05.
- **Taskbook:** the two questions (TB:711-716), the pipeline (TB:722), the status list (TB:744-749), the elicitation rule (TB:728), arms A to D and the isolation requirement (TB:778-796), the evaluation principle (TB:766-768) and human-reviewed labels (TB:811).
- **Files:** all nine files named in §4.3 exist and match their docstrings apart from S16. The companion preregistration is absent, as "(to be written)" says. The header status "PROPOSED ... Nothing here is approved, built or measured" holds apart from S18.

**Statements checked:** 47 statement groups, about 135 items (numbers, quotes, line references, ids, file and docstring statements, status sentences). This tally is approximate.

## Not checked

- "No model was called for it" (P:4) cannot be verified: UNKNOWN.
- Design choices (§4.1-4.2, the C-against-B logic in §5, §6, §7), as the brief excludes them.
- EXP-0019, EXP-0042 and EXP-0047's own records: I relied on FINAL's summaries.
- REV-0008 beyond F1 and F2, AUDIT-0001 beyond lines 38-49 and 67-77, and RIR beyond row H5.
- AUDIT-0002: the proposal does not cite it, so there was nothing to check.
