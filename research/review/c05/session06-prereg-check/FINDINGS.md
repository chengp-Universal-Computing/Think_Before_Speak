# Fresh-context check of the preregistration proposal: the checker's reply

Saved verbatim by session 6 from the Agent-tool result. The checker reported at about 10:21:43Z:
795,460 ms, 41 tool uses, 172,253 tokens (Agent-tool figures). Its brief is `BRIEF.md` in this
folder, and its inputs are in `brief_hashes.txt` (10:08:55Z). One change to the text: the
notification showed the character `>` as `&gt;`, and it is restored as `>` below.

---

# Fresh-context check: `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`

The surface facts are almost all accurate, and the governance language is clean. The design and statistics have real problems, though: several rules could tilt the result toward arm C, and C against B does not isolate selection.

What I confirmed:
- The four file hashes in §9 match the files and `final_hashes.txt` (09:36:48Z).
- The pinned digest and assignment hash are in the tests (`test_selected_fact_set.py:769`, `test_vnext_harness.py:369`).
- `sample_size.py` rerun with `-I -B` gives output byte-identical to `sample_size.out`. Every number in §4.2 and §5.2 matches it.
- The SD anchors (0.198 to 0.294; 0.207; 0.000 to 0.073) match.
- All 144 EXP-0034 `by_task` entries have `"rows": 2`, and E44 plan line 82 says 2 repeats.
- Every taskbook line citation and quote is correct: 713/714, 751, 766/768, 796, 804, 807, 811, 816/818, 850, 858, 959, 1057, 1061, the appendix lines, and 772 to 858.
- Every E44:N citation is correct: 158-159, 816-818, 825, 829-832, 854, 881-882.
- The D-07 quote is taskbook line 167.
- All function names, the algorithm string and the schemas exist.
- The Williams balance holds: 40 tasks give 10 per slot for 4 arms (each pair adjacent 10 times) and 8 per slot for 5 arms.
- Every §N cross-reference points to the right place.
- I checked the power approximation against exact noncentral-t and TOST integration (`$TMPDIR/checker.jFksr3/exact_power.py`). It is optimistic by at most 0.004: 0.8728 approximate against 0.8694 exact at 40 tasks and SD 0.20; 0.8604 against 0.8562 for TOST. No conclusion changes.

## Findings

**P1 (medium). Arm A and the intent line of C and D come from the selector's output, unchecked.**
- Where: §3 arm A, "the sender's intent, then every permitted document"; §4.3, "A is the context itself, so 1 by definition".
- Evidence: `vnext_harness.py:110` builds arm A from `sfs["intent"]`. `selected_fact_set.py:199-201` only checks the intent's format; lines 442 and 556 put it at the head of arms C and D. I put "The budget is now 90000 EUR…" into the smoke SFS's intent: `assemble` passed identity, and the claim appeared in A, C and D.
- Effect: unsourced content gets past the span check. Arm A depends on the C/D sender. A's fidelity is not 1 by definition.
- Fix: the task file holds a frozen intent, and `assemble` refuses any SFS whose intent differs from it byte for byte. Add this to §3 and §10 item 3.

**P2 (medium). C against B does not isolate selection.**
- Where: §1, "an automated, verified selection against an ordinary model summary"; §3, "compares methods…".
- Evidence: C also differs from B in its rendering. It is a fixed template with status words, role-intro sentences and "Ask:" lines (`selected_fact_set.py:436-463`). It also gets verification, fact removal and a repair turn.
- Effect: a C > B result cannot be credited to selection alone.
- Fix: say so in §1 and §11. Use C against C\* (gold facts, same renderer) as the selection-only contrast, and consider making C\* required.

**P3 (medium). H1's precedence protects C from a negative verdict.**
- Where: §4.2 H1, "Length not matched (not decided) if that token condition fails".
- Effect: as written, this applies whatever the accuracy result. A C that is worse than B but more than 1.10× longer gets "not decided" instead of "not supported".
- Fix: apply the length verdict only when the accuracy conditions hold. Otherwise report "not supported", noting the length mismatch.

**P4 (medium). The token conditions are diluted by shared prompt overhead.**
- Where: §4.3, "input plus cache writes plus cache reads"; H1's ratio of 1.10 and H2's of 0.5.
- Effect: the receiver instruction, task statement and any CLI preamble are the same in every arm, so they shrink the gap between arms. Example: 3,000 tokens of overhead, B 600, C 900 gives a ratio of 1.083, which passes, although C's message is 1.5× B's.
- Further risks:
  - B is set a word limit while the check is in tokens.
  - C's keys and values tokenize densely.
  - A model may write well under its limit.
  - Either can trip the 1.10 condition for reasons unrelated to content.
- Fix: put the conditions on the message alone (its tokens, or `measure` words), and check the C/B ratio in the pilot.

**P5 (medium). Sender failures are handled unequally, in C's favour.**
- Where: §3, "one repair turn…"; "B is treated the same way if the summarizer returns no text".
- Evidence: the selector gets automatic fact removal and a repair turn; the summarizer gets no retry. EXP-0044 gave its digest writers "at most one retry each" (`EXP-0044/analysis_plan.md:148`).
- Gaps:
  - Errors or refusals by either sender are not handled.
  - B's word limit is undefined when C has no valid SFS.
- Fix: one retry rule for both senders. Define B's limit for that case, for example from the gold SFS's rendered length.

**P6 (medium). Zero-scoring sender failures biases H3 toward "equivalent".**
- Where: §3, "arms C and D of that task score 0".
- Effect: those tasks have d(D, C) = 0, which pulls the 90% interval inward.
- Fix: decide H3 only on tasks with a valid SFS, and report how many failed.

**P7 (medium). H3's outcomes overlap.**
- Where: §4.2 H3.
- Evidence: "D better" (95% interval above 0) and "equivalent within ±0.10" can both be true, for example at d = 0.04 with SE 0.015. No order between them is stated.
- Fix: define outcomes that cannot overlap, or a combined outcome.

**P8 (medium). The design-point SD is the most favourable anchor.**
- Where: §5.2, "The design point: SD 0.20".
- Evidence: 0.198 is the minimum of the 14 "different values" rows; their median is 0.2525. At SD 0.25, H1 has power 0.694 at 40 tasks (`sample_size.out:61`).
- The claim that R = 3 lowers the SD is not quantified.
- Fix: justify SD ≤ 0.20 (for example from A against B in the pilot), or adopt 52 tasks.

**P9 (medium). Three choices contradict the companion proposal, and none is in §12.**
- Proposal §6 (line 155): "Selection recall is therefore a primary measure". Here Critical Fact Coverage "decides" nothing (§4.3).
- Proposal §4.2 (line 120): the selector "expands dependencies through the concept graph". Arm C has no such step.
- Elicitation is replaced by gold sender answers.
- Fix: realign with the proposal, or record the changes and add them to §12.

**P10 (medium). "Coverage Verification" here checks no coverage.**
- Where: §3, "deterministic only… `problems` and `span_problems`".
- Evidence: the taskbook (line 740) says "Check whether required facts are present". The only part that does this, the optional model-backed check, is excluded from every arm. So the tested C does not answer the proposal's cause C3 (proposal lines 71-75).
- Fix: make it a founder decision, or rename the stage and state that C3 is not tested.

**P11 (low-medium). Pilot calibration targets B only, and prompt-freeze timing is unstated.**
- Where: §5.3, "arm B's is at most 0.90".
- Effect: the ladder (more changed keys, longer documents, more distractors) uses the very difficulties the SFS design addresses. The pilot runs C and D and reports them in full, but nothing says whether pilot results may change the selector or summarizer prompts.
- Fix: freeze both prompts before the pilot, or allow equal, recorded revisions to both. Note in §11 how the tasks are selected.

**P12 (low-medium). The ceiling guard has gaps.**
- Where: §4.2, "both arms… 0.98 or more".
- Effect: H1's +0.05 is out of reach once B > 0.95, so a ceiling-limited result is reported as "not supported". For H2 and H3 the guard would turn a real non-inferiority or equivalence finding into "not informative".
- Fix: for H1, trigger the guard on B ≥ 0.95. State whether it applies to H2 and H3.

**P13 (low-medium). The missing-data rule is anti-conservative for H2.**
- Where: §8, "scores 0 on every check".
- Effect: if A (the longest message) fails more often, scoring failures as 0 favours C's non-inferiority. It is also unstated whether sender failures count toward the 10% limit, and whether the 10% is per receiver.
- Fix: require the exclusion sensitivity analysis to agree for H2, and define the denominator.

**P14 (low). Amendments close too late.**
- Where: §8, "before the first confirmatory receiver output is read"; §3, "fixed before the run".
- Effect: the SFS outputs and B's lengths are visible before any receiver output exists. An identity failure can only appear during the run.
- Fix: close amendments at the first confirmatory sender output, and finish all sender calls and identity checks before any receiver call.

**P15 (low). The bootstrap and the power calculation use different methods.**
- Where: §8. The decision uses a percentile bootstrap, which at n = 40 tends to be slightly narrower than a t interval. Power and α are computed for a t test.
- Separately, n = 51 at SD 0.25 gives exact power 0.7999 (just under 0.80), so the exact n is 52; the proposed 52 is unaffected.
- Fix: say which interval governs when they disagree.

**P16 (low). The documented CLI command fails as written.**
- Where: §7 `--tasks T1 ... T40`; §9 `--tasks T1 T2 ...`.
- Evidence: task ids must be lowercase slugs (`tbs/canonical.py:45`, `vnext_harness.py:135-136`). Running it gives a traceback, "ValueError: items must be slugs or single capital letters"; `t1 t2 t3 t4` works. The error is copied from the harness docstring (line 33).
- Fix: use `t01 ... t40`.

**P17 (low). p = 0.72 is attributed loosely.**
- Where: §2 and the H3 prediction, "H-0001 was not supported (p = 0.72)".
- Evidence: the p-value is EXP-0019's Rule 2 (carried values by senders, H-0007's test; `EXP-0019…md:92`), which H-0001's status row repeats. It is not a receiver-success result.
- Fix: cite EXP-0019 and say what it measured.

**P18 (low). "On the same tasks" is not exact.**
- Where: §2. Haiku's full-context arm (arm 2) covers 7 tasks, the digest arm 8 (E44:814-819).
- Fix: give both task counts.

**P19 (low). §12 leaves out open choices the body makes.**
- B's word-limit rule.
- The difficulty thresholds other than the word band.
- The domain spread (at least 8 families, at most 5 tasks each).
- The pilot size (8 development tasks).
- Holding elicitation fixed.
- The removal, repair and retry rules.
- The bootstrap method and its 10,000 resamples.
- When amendments close.
- P9 and P10.
- Fix: add them.

**P20 (low). The appendix misses a requirement, and one is undefined.**
- The appendix leaves out taskbook line 814, "identical task definitions across treatment arms", which §3 answers in substance.
- The receiver's "output budget" is never given a number.
- Fix: add the row and define the budget.

**P21 (low). The alternative sizes lose the 5-arm balance.**
- Where: §5.2. The 52 and 44 alternatives are not multiples of 10, which is the reason given for choosing 40. The next size that fits both designs is 60.
- Fix: note this.

**P22 (low). Some wording is imprecise.**
- §12 item 12: proposal §4.1 says the source may be empty "only for missing facts and sender answers", which contradicts the reading that "Proposal §6 would allow any derived value".
- §12 item 15: "Default-ignorable… characters are not refused" is wrong for ZWNJ, ZWJ and the soft hyphen, which are category Cf and are refused.
- Status block: the "no pilot" rule follows from line 856 and D-07, not line 858.
- Fix: correct the wording.

**P23 (low). Critical Fact Coverage is measured differently by arm.**
- Where: §4.3. It is computed deterministically from the SFS for C and D, but by a labeller for B.
- The gold's structure (keys, statuses, spans) mirrors the SFS's.
- Fix: report the labeller's figure for every arm, and mention the alignment in §11.

## Answers

| Question | Verdict | Why |
|---|---|---|
| Q1 Accuracy | **FAIL** (minor) | Everything checked matches, except the assign command, which fails as written (P16), and two loose attributions (P17, P18). |
| Q2 Coverage | **PASS** | Every §11 item is answered and mapped correctly, apart from line 814 and the undefined output budget (P20). |
| Q3 Statistics | **FAIL** | The formulas are right, but H1's precedence, overlapping H3 outcomes, unequal failure rules, an optimistic SD and ceiling and missing-data gaps can tilt verdicts (P3 to P8, P12, P13, P15). |
| Q4 Design validity | **FAIL** | C against B mixes selection with rendering and verification, the intent is an unchecked channel into A, C and D, and the coverage check and recall measure differ from the proposal (P1, P2, P9 to P11). |
| Q5 Governance | **PASS** | Nothing claims an approval, run or measurement. It is PROPOSED throughout, keeps the D-06/D-07 limits, uses no paid API and leaves pins to a human. |
| Q6 Internal consistency | **FAIL** | Cross-references and repeated numbers are right, but §12 misses several open choices (P19, P21). |

Finished: Fri Nov 6 10:21:43 UTC 2026.
