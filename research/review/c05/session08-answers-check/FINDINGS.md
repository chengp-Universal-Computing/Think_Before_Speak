# Check of runner session 8's answers to the four review-phase reviews (Cycle 05)

**Provenance**
- **Brief hash:** `976843184e2f480ac0baf05820ca6c5a36ae6ccebf3bc3d50565c8369486fed0`, which is the expected value.
- **Diff hash:** `5520b928…8861b`, also as expected. Running `git diff 1087174 -- <the eight files>` on the working tree gives the same hash, with 497 insertions and 0 removed lines.
- **Time:** `date -u` printed 12:45:54Z at the start and 12:56:02Z at the finish.
- **Rules:** I used read-only git and `shasum` only. I wrote no files and started no subagents.

## Outcome per check

- **A1 Fidelity: FAIL.** See K1, K2, K4, K5, K6 and K15.
- **A2 Facts: FAIL on three points (K4, K7, K14).** Everything else I checked is correct. The list is at the end.
- **A3 Append-only: PASS.** The diff removes 0 lines. Each hunk's context is the last 3 lines of its file at `1087174` (480, 401, 159, 76, 206, 795, 174 and 61 lines), so every addendum is appended at the end of its file.
- **A4 Governance: PASS.** Nothing proposed is called approved. The new founder items are marked PENDING or "for the founder": preregistration §12 items 21 to 26, context selection items 6 and 7, P01's fix, integrity F9 and governance F5. K11 and K16 are presentation issues only.
- **A5 Completeness: gaps in K9, K12 and K13.** Every other finding has an answer or a stated reason.
- **A6 Wording:** see K3, K8, K10, K16 and K17.

## Findings

**K1 (high): F6 is listed as a C/D identity failure.**
- **Where:** `reports/CYCLE_05_STABILIZATION.md:501-507` (answers.diff 29-35) and the G10 row at `:518` (diff 46). The table row at `reports/INDEPENDENT_REVIEW_C05.md:449` (diff 119) reads the same way.
- **What is wrong:** These lines say "The C/D identity rule fails at the text the receiver reads" and list F1, F2 and F6. The G10 row says "fails the C/D identity rule at the delivered text (F1, F2, F6)". But the review's verdict names two things that break the C/D rule: "Two things break it", F1 and F2. F6 is about arm A's document ids, not about C/D identity.
- **The records disagree with each other.** The preregistration addendum says "FAIL, for two reasons" (`:805`). The "Why FAIL" part of the independent review section also names only two medium findings (diff 197-198).
- **Effect:** The FAIL outcome itself is unaffected.
- **Fix:** Say that the C/D rule fails by F1 and F2, and list F6 (medium, arm A) separately, in both places.

**K2 (low): the `proposals` summary leaves out the citation exception.**
- **Where:** `CYCLE_05_STABILIZATION.md:498-499` (diff 26-27).
- **What is wrong:** It says "Every figure, hash and citation it checked reproduces from the commit." The review found one citation that does not hold (F10). Its own wording also includes "or found it printed in the cited record". The independent review section gets this right ("except one attribution (F10)").
- **Fix:** Add "except one citation (F10)".

**K3 (low): the launch time is given too late.**
- **Where:** `CYCLE_05_STABILIZATION.md:490` (diff 18) and `INDEPENDENT_REVIEW_C05.md:406` (diff 76), both "about 12:10:30Z".
- **What is wrong:** The `integrity` Reviewer printed its brief hashes at 12:10:15Z, and `proposals` printed its at 12:10:21Z (§2 of each report). So the launches came before 12:10:15Z. The 12:10:33Z figure is a `date -u` run after the launches.
- **Fix:** Say "before 12:10:15Z (the first time a Reviewer printed)".

**K4 (high): "within 0.004 of every figure quoted" is false by the review's own numbers.**
- **Where:** `INDEPENDENT_REVIEW_C05.md:487-489` (diff 157-159).
- **What is wrong:** `proposals/exact_power.out` gives 0.4781 for H2 at 60 tasks and SD 0.20 (line 19), where the preregistration quotes 0.474, a gap of 0.0041. It gives 0.2145 for TOST ±0.05 at SD 0.20 (line 26), where the preregistration quotes 0.209, a gap of 0.0055.
- **Where the error comes from:** The review's R3b says "within 0.004 of exact, as §5.2 says". But §5.2 (line 322) says the approximation is "optimistic by at most 0.004", which is one-sided. The one-sided claim holds: both larger gaps are quoted figures that are lower than the exact values.
- **Effect:** The impact is small, but the sentence is false as written.
- **Fix:** "No quoted power is above the exact value by more than 0.004, as §5.2 says. Two quoted powers are below it by 0.0041 and 0.0055." Note that this comes from R3b.

**K5 (low): the F5 mutant summary leaves out M10.**
- **Where:** `INDEPENDENT_REVIEW_C05.md:543` (diff 212), "mutants M8, M18 and R2 survive and are not equivalent".
- **What is wrong:** The review has 4 survivors out of 30: M8, M10, M18 and R2. It calls M10 "probably equivalent ... Not proven".
- **Fix:** "4 of 30 survive. M8, M18 and R2 are not equivalent; M10 is probably equivalent, but this is not proven."

**K6 (low): one condition for registration is left out.**
- **Where:** `INDEPENDENT_REVIEW_C05.md:495-497` (diff 165-167) and the preregistration addendum `:801-802` (diff 423-425).
- **What is wrong:** Both report the review's G10 blockers but not its verdict sentence: "one medium design gap (F5) and nine low findings, and all of them should be fixed before registration."
- **Fix:** Add that sentence.

**K7 (low): "The Reviewer made two mutants" undercounts.**
- **Where:** `research/candidates/AUDIT-0002-values-0.2.md:98` (diff 381).
- **What is wrong:** The Reviewer made six mutants (m1 to m6). m5 and m2 are the two that `research.pool check` and the 107 tests miss.
- **Fix:** "Two of the Reviewer's six mutants, m5 and m2, ..."

**K8 (low): H15 overstates what is now checked.**
- **Where:** `reports/RESEARCH_INTEGRITY_RECONCILIATION.md:183` (diff 320), "Cycle 4's cost rows are now checked".
- **What is wrong:** `TOKEN_LEDGER_AUDIT.md:68-70` matched sessions 55 to 64 once (511,527,025). FINAL:243-247's point was that no repeatable check (`final_report_numbers`) covers those rows, and that is still true. The review says the audit "qualifies" the statement.
- **Fix:** "The ledger audit matched them once (lines 68-70). `final_report_numbers` still does not check them."

**K9 (low): part of integrity F5's fix is neither done nor marked open.**
- **Where:** `RESEARCH_INTEGRITY_RECONCILIATION.md`, the F5/H15 bullet and row (diff 315-320).
- **What is wrong:** The review asks for "a new arithmetic script beside `token_figures.py`". The answer cites the Reviewer's scratch script `final286_check.py` instead, and does not say that the new script is still open. The F8 answer, by contrast, does say "This is open".
- **Fix:** State that the new script is not written, and that the item is open.

**K10 (low): session 6's note does not fix what F1 names, and "under the text it answers" overstates.**
- **Where:** `research/experiments/C05/session06/README.md:208` (diff 401).
- **What is wrong:** F1's fix asks for a note "below §1 and §2". The note is at the end of the file, so a reader of §1 (line 13) and §2 (line 33) still finds no pointer, which is exactly what F1 complains about. Both reports also say each answer is "appended under the text it answers" (`CYCLE_05:523`, `INDEPENDENT_REVIEW:605-606`). In fact all of them are at the ends of their files.
- **Fix:** Insert a one-line dated pointer after §2. That still adds lines only. Or reword the claim to "appended at the end of the file it answers".

**K11 (low): "(PROPOSED)" applies to only two of the six addenda.**
- **Where:** `CYCLE_05_STABILIZATION.md:523` and `INDEPENDENT_REVIEW_C05.md:605`.
- **What is wrong:** Only the preregistration and context selection addenda say PROPOSED. The P01, AUDIT-0002, reconciliation and session 6 addenda do not.
- **Fix:** Drop the label from the summary sentences, or mark each addendum the same way.

**K12 (low): P5f has no answer.**
- **Where:** `INDEPENDENT_REVIEW_C05.md:568` reports P5e and P5f as UNKNOWN. Line 607 and the P01 addendum (`README.md:101`) answer P5e only.
- **What is wrong:** No record answers P5f, the index's "found by the preflight session's handoff" (`runner_patches/README.md`), or says why it is left open.
- **Fix:** Add a line saying P5f is open and why. It needs a handoff that the reading rule kept from the Reviewer; session 8 itself could check it.

**K13 (medium): the preregistration addendum leaves a §3 claim unqualified that vnext-infra F3 contradicts.**
- **Where:** `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md:804-810` (diff 426-432).
- **What is wrong:** The addendum qualifies §3's read-back claim for F1. But §3 lines 107-108 also say "The driver writes the task id and the frozen intent. So a fault in either is a `HarnessDefect`, which stops the run, whatever else is wrong with the SFS." vnext-infra F3 shows that an invalid task id is a `SelectionFailure` at `1087174`, and the addendum does not mention this. It also leaves out F6, which concerns arm A (§3), and its other findings.
- **Fix:** Add F3 as a qualification of lines 107-108, list the remaining vnext-infra findings by id, and point to the review.

**K14 (low): `compact_render.py` is called a rendering of the 0.2 packet.**
- **Where:** `research/proposals/CONTEXT_SELECTION_VNEXT.md:184` (diff 487).
- **What is wrong:** Its docstring at `1087174` reads "Adopted in EXP-0017: compact packet rendering now lives in `ConceptPacket.render_compact`". The module is a shim kept for the EXP-0017 driver. Nothing ties it to `tbs/packet02.py`, the 0.2 packet module. The wording comes from the review's F7. I did not establish which packet version `ConceptPacket` belongs to, so that point is UNKNOWN.
- **Fix:** Describe the file as its docstring does, and note that the compact rendering is in the product.

**K15 (low): the R1 attribution is loose.**
- **Where:** `CONTEXT_SELECTION_VNEXT.md:179-180` (diff 481-482), "Its check R1 found taskbook §10 ... covered, with three low findings on this document".
- **What is wrong:** R1 names two gaps, F7 and F8. F10 comes from R7 (citations).
- **Fix:** "R1 found §10 covered except F7 and F8; R7 found F10."

**K16 (low): the G10 row has two outcomes, and one depends on the founder.**
- **Where:** `CYCLE_05_STABILIZATION.md:518`.
- **What is wrong:** "PASS for the preregistration; the infrastructure FAIL until F1, F2 and F6 are answered and checked" is not a single PASS, FAIL or UNKNOWN. Also, F2 cannot simply be "answered": the records themselves say F2's fix "can only be proposed", because it is founder items 18 and 19 (diff 259-260).
- **Fix:** Give one outcome, following the taskbook's G10 definition (line 959), and put the infrastructure FAIL in the evidence column. Note that F2 waits on the founder.

**K17 (low): an instruction that the append-only rule bars.**
- **Where:** `research/proposals/runner_patches/P01-failed-session-title/README.md:85` (diff 540), "Add both to 'Remaining limitations'".
- **What is wrong:** That section is above the addendum and cannot be edited.
- **Fix:** "Two further limits, not in 'Remaining limitations' above:".

## Checked and correct

- **The integrity numbers:**
  - The two input hashes reproduce: `4db6a948…6cc1fa` and `c45649af…dfdc`.
  - The FINAL:243-247 and 286-288 quotes match the text.
  - H15's arithmetic holds: 2,121,313,173 tokens is 35.3552% of 6B.
  - `TOKEN_LEDGER_AUDIT.md` lines 63 and 68-70 say what the addendum cites.
  - Reconciliation §3's line 101 and §4's line 109 ("not its price") say what the addendum cites.
- **The integrity quotes and changes:**
  - Launch authorization lines 3-4 match.
  - The D-02 row is at line 29.
  - D-01's "measured utility" is at taskbook line 82 and in the founder decisions file at line 28.
  - Taskbook lines 740 and 762 match, as do the four renderings at 756-759.
  - The two `INSTALL.md` rewordings are as described, both in `16afd47`.
- **The preregistration and its script:**
  - Preregistration lines 90, 107-108, 117-121, 135-143, 222, 311-312, 314-319, 349 and 719-720, and §12 items 13 to 20, say what the addenda cite.
  - `sample_size.out` line 76 gives 0.326 at SD 0.25, and line 91 has the same omission as the addendum says.
  - E34:963 is in `EXP-0034-cross-context-v2-preregistration.md`.
- **P01 and the runner:**
  - `runner.py:961` and `:1008-1015` hold what the addendum cites.
  - P01 README lines 5, 30, 46 and 50 and its section names match.
  - Index line 28 matches.
  - Session 6's §1 and §2 lines, and P8 and P19 in its §6, match.
  - AUDIT-0002's "The founder's decision" heading exists.
- **Matrix, briefs and gates:**
  - In session 3's matrix, G01 was "PASS (deterministic check; partly reviewed)" and G10 was "UNKNOWN". Sessions 4 to 7 changed no outcome.
  - All five brief hashes equal `brief_hashes.txt` and each review's §2.
  - `gates_check.txt` shows 1570 tests OK (skipped=1), F1 0.9388 equal to the champion, and `GATES_EXIT0`.
- **The review summaries:** verdicts, severities and finding ids match the four `REVIEW.md` files apart from K1, K2, K4, K5, K6 and K15. The 12:32Z arrival is supported by the session record's 12:31:46Z.

**Not checked (UNKNOWN):**
- the gates' start and end times inside `gates_check.txt`;
- the `evidence_<topic>.txt` file counts;
- whether `16afd47` is "the preflight" commit;
- the brief edits other than the common brief's.
