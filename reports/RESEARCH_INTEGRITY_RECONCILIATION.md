# Research integrity reconciliation (Cycle 05)

**Kind:** reconciliation record (taskbook v3.1 §2, §7, §9 and §14). Written 2026-11-06 by runner
session 4 of Cycle 05 (`run-28617b6b`). Its first version was hashed at 07:57:47Z
(`research/experiments/C05/session04/brief_hashes.txt`) and fact-checked by a fresh context, whose 19
findings (none high) this version answers (`research/review/c05/session04-factcheck/FINDINGS.md`).
A third fresh context then checked the fixes: all answered, 8 new problems in the two documents it
read (none high), also answered (`research/review/c05/session04-factcheck-fixes/FINDINGS.md`).
**Not yet independently reviewed** (the cycle's independent_review phase starts at 13:04:01Z).

**What it does.** It lists each statement of an earlier report that later evidence corrects or
qualifies, and links each one to its original line and to the record that corrects it. It also
says which of three kinds each item is (historical record, proposed rule, approved rule; taskbook
§7 and `governance/FOUNDER_DECISIONS_C05.md`, "Three kinds of record"). It edits no earlier record:
every original stays as written, and each correction is a record added after it.

**Where the originals are.** The first 48-hour run's reports (`reports/FINAL_RESEARCH_REPORT.md`
and `reports/CYCLE_01.md` to `CYCLE_04.md`) are cited at `dde1634`, the reported final commit
(taskbook line 17). They are unchanged at `13062db`: `git diff --stat dde1634 HEAD` over those five
files printed nothing (session 4). "FINAL:N" below means `reports/FINAL_RESEARCH_REPORT.md` line N.
Cycle 05's own records are cited at `13062db`, unless the row says otherwise.

## 1. Statements of the first run's reports, reconciled

| # | Original | What it said | What the evidence says now | Correcting record | Kind and state |
|---|---|---|---|---|---|
| H1 | FINAL:326-327 (taskbook line 247: "approximately 2.63 billion tokens across its recorded scope") | sessions 1 to 64 and the calls of EXP-0001 to EXP-0048: **2,634,054,006** tokens, smoke runs excluded | The same scope reconstructs to **2,634,397,343**, higher by 343,337 tokens: session 38's cut-off call, which the cost state never added. Sessions 65 to 67 (126,836,046 tokens) were outside the figure (taskbook line 255: "excluded from the reported aggregate"). The whole run, sessions 1 to 67 plus the same calls, reconstructs to **2,761,233,389**; like the final report's figure, this leaves out the 7 smoke calls and two small Claude Code sessions that were not runner sessions (21,840 and 21,850 tokens), which the audit reports apart (TOKEN_LEDGER_AUDIT lines 72-78). The calls' input tokens include cache reads and writes, as the drivers recorded them (FINAL:274-275) | `reports/TOKEN_LEDGER_AUDIT.md` §3 (lines 49-78); `research/experiments/EXP-0050-usage-ledger-v2.md`; the sums: `research/experiments/C05/session04/token_figures.out` | historical; the reconstruction is a new record. EXP-0050 reproduces byte for byte (ledger review L6 PASS) |
| H2 | FINAL:237-242, 262-267, 305-308 | the ledger missed 49.2% of sessions 1 to 54 (13.3%, **58.3%** and 54.1% for Cycles 1 to 3) and 11.1% of sessions 55 to 64 | 49.2% stands at one decimal (49.24% against the reconstruction). Cycle 2's share is **58.4%** (648,075,917 reconstructed, not 647,732,580; session 38 again). 11.1% for sessions 55 to 64 stands (their totals match). Over the whole run, sessions 1 to 67, the ledger held 1,631,887,489 of 2,743,426,123 tokens and missed 1,111,538,634, **40.5%** (TOKEN_LEDGER_AUDIT lines 3-5). Cause: the runner kept only the `usage` of a session's last result, which leaves out subagents and earlier result segments | TOKEN_LEDGER_AUDIT §3 and §4 (lines 51-57, 68-71, 82-84); `token_figures.out` | historical. Ledger v2 is implemented; its review is **FAIL** (F4 high: a lineage-span report hides open resumes; no current caller writes that form) |
| H3 | FINAL:240 and 258-259 | "Its dollars are complete"; "The dollars are the cost state's, which equal each session's ledger row" | The cost state missed session 38's cut-off call, so that session's dollar figure is low by that call. Every dollar figure is the CLI's list-price estimate, not a bill | TOKEN_LEDGER_AUDIT lines 42-44 and 63-67 | historical; qualified |
| H4 | FINAL:85-87, 343, 590-593; `research/candidates/pool.json`:278 (first written in `1581a0f`, session 49) | values 0.2 is "proposed for promotion and waiting for the owner" | The founder's decision D-02: **values 0.2 is not approved for promotion**. The registry now says so in an appended note (no status step; status `scored`). REV-0006 F1 is fixed only in a separate candidate, values 0.3 (`candidate/values-0.3-f1`, `a6f6d64`, EXP-0049), which is not promoted either | `research/candidates/AUDIT-0002-values-0.2.md` (session 4); `reports/VALUES_02_SECURITY_REVIEW.md` §9 and its addenda | the proposal: historical. D-02: **approved** (founder). Promoting any values rendering: **proposed**, PENDING the founder (VALUES_02 §9) |
| H5 | FINAL:130-131 | "Values 0.2 showed no loss at about 22% fewer input tokens" (x0.7773 haiku, x0.7756 sonnet, EXP-0042), read "as no loss at fewer tokens, not as a gain"; REV-0006's 10 findings unfixed | Unchanged and kept: the taskbook forbids altering it (line 485) and says (line 487) a fix is "not proof that the earlier token-saving result remains valid". Values 0.3 is byte-identical to 0.2 on EXP-0040's 62 and EXP-0042's 24 packets (x0.6844 characters on the 62); tokens were not remeasured, and no receiver has read 0.3's escaped text. On EXP-0046's 810 seeded packets, the 60 that differ grow by 300 characters (x1.0116; follow-up finding F3) | VALUES_02 §5 (lines 73-80) and the session 3 addendum (lines 169-171) | historical; stands as recorded, for 0.2 only |
| H6 | FINAL:343-349 | linker v2's pool entry "is still at `preregistered`: no session took the `scored` step" after Q9 | Two steps appended: `scored` (EXP-0044 Q9: not better; condition 3, size ratio 1.534 above 1.25, and condition 4, 26 forbidden matches against 14, fail) and `rejected`: **REJECTED FOR PROMOTION** (D-03). EXP-0044's results, thresholds and files are unchanged; the driver's unfrozen test now asserts that the frozen driver refuses the rejected linker (AUDIT-0001 lines 75-81), and that edit makes 13 tests error in a copy without git history (governance F6; the gate is unaffected) | `research/candidates/AUDIT-0001-linker-v2.md` (preflight); governance review **PASS** (its F5: the pool check does not enforce append-only) | the verdict: historical. D-03: **approved** (founder) |
| H7 | FINAL:581-588 | EXP-0047: all 32 of EXP-0034 arm 3S's wrong values are checker misses (an old or rejected value mentioned under the packet's own "previous" or "rejected" framing); "EXP-0034's registered results stand" | Stands. The taskbook asks the next sender's coverage verification to avoid this error (§10, line 751). The registered numbers of EXP-0024, EXP-0034 and EXP-0044 stay as recorded; a corrected reading is a new record. EXP-0044's Q9 condition 4 also counts forbidden-pattern matches; whether some of its 26 and 14 are mentions of that kind was **not checked** here. A "better" verdict needs all four conditions, and condition 3 fails on its own, so the registered verdict does not depend on condition 4; D-03's stated ground ("failed its preregistered improvement criteria") holds through condition 3 | `governance/GATES_AND_DATA_INVENTORY.md` §8 (lines 316-318); AUDIT-0001 lines 41-49 | historical |
| H8 | FINAL:88-90, 231-233, 364-365 | "No JavaScript has been parsed or run by any session"; browser compatibility unverified | True of the 48-hour run's sessions. In the attended Cycle 05 preflight the parity test ran under Node.js v24.22.2 and under jsc: 415/415 each, reproduced by the js-browser Reviewer (J1, J2 PASS). A headless Chrome 156 passed 7 of 7 automated smoke steps; the Reviewer's re-run was blocked by its sandbox (J5b UNKNOWN). A physical toolbar click, the real shortcut, chat sites and other browsers were never tested. The 415-case fixture misses 5 of 8 one-line mutants (F1, medium) | `reports/JS_BROWSER_VALIDATION.md` (line 12; addendum lines 316-354) | historical; superseded by new evidence. G06 PASS, G07 PASS for the automated headless steps (not reproduced), the rest UNKNOWN |
| H9 | FINAL:351-352, 357-361 | runner defects R1, R2, R3 (the rest), R4, R5, E6, E7 and E9 open; E9: "a push that fails at the end of the run is never retried" | Runner v2 repairs all eight, and the runner Reviewer found every cited source line matching; branch delivery passes (U4). The review is still **FAIL**: F5 (high) counts paused time twice when an outage overlaps a backoff pause; F3 (medium) commits a failed session as "verified progress"; F6 and F7 (medium) leave R4's reattach and R2's tag retry untested; the SIGKILL exercise cannot run inside a runner session (U3 UNKNOWN) | `reports/RUNNER_RECOVERY_AUDIT.md` §1 (lines 13-31) and addendum (lines 143-195); `research/proposals/runner_patches/README.md` | historical defects; the fixes of F3, F5, F6 and F7: **proposed**, PENDING the founder (runner code is write-protected for this run) |
| H10 | FINAL:250-251, 362-363 | the frozen registry "is checked by a unit test, which a change could edit too, so it is not pinned"; pinning is the owner's | Runner v2 runs the gates from a snapshot of the trusted commit. The sandbox review is still **FAIL**: a root-level `json.py` or a planted `.pyc` can forge the gates, and gating runs agent-written tests and `tbs/` code unsandboxed (F1 to F3, high). The current manifest predates the run (`a962713`); no owner approval of it is recorded. Session 3 found no planted file in the working tree at 07:18Z | `reports/INDEPENDENT_REVIEW_C05.md` (sandbox section, from line 157); `governance/GATES_AND_DATA_INVENTORY.md` lines 300-302; `governance/PIN_PROPOSAL_C05.md` | the manifest: historical. The pin and the gate fixes: **proposed**, PENDING |
| H11 | FINAL:248-249 | "The owner has not reviewed anything. No file in the repository records an owner decision" | True at the time. The founder's taskbook v3.1 now records decisions D-01 to D-07 (verbatim in `docs/directives/v3.1-cycle05.md`; summary in `governance/FOUNDER_DECISIONS_C05.md` lines 24-34), and the launch authorization is `docs/directives/v3.1-cycle05-launch.md`. No later decision is recorded (`FOUNDER_DECISIONS_C05.md` lines 58-60: "(none yet)") | `governance/FOUNDER_DECISIONS_C05.md` | D-01 to D-07 and the launch authorization: **approved** (founder); everything else stays unapproved |
| H12 | FINAL:52-53, 83-84, 229-230, 341-342, 366-368 | ADR-0004, ADR-0005 and ADR-0006 "are all still **proposed**"; D1 to D8 and draft 7's choices are unreviewed draft defaults | Unchanged: all still proposed. A review package for D1 to D8 exists | `governance/PROTOCOL_D1_D8_REVIEW.md` (PENDING; addendum from line 602); `FOUNDER_DECISIONS_C05.md` lines 36-50 | **proposed**, PENDING |
| H13 | FINAL:101-106 and 222-224 | a result counts as "verified" when a committed command and harness case reproduce it, its evaluators were frozen first, and "a Reviewer who was not given the Developer's conclusions reproduced it or found no problem"; "Reviewer independence is partial" | That yardstick is ADR-0005 §1 with ADR-0006 §1, both **proposed** (H12), and its Reviewers are Claude models. So "verified" in that report means "meets a proposed yardstick", and no result of the first run counts as independently validated (taskbook lines 45 and 656). The same limit applies to Cycle 05's own reviews | taskbook §0 and §8 | historical; qualified |
| H14 | FINAL:350 and the taskbook header (line 18: release candidate `d550233`, `v0.2.0rc1`; that label is not a git ref, `research/experiments/C05/preflight_git.txt` lines 69-71) | merging the release candidate into `main` and any release tag are the owner's | The founder's D-04: no production release, no merge of an unreviewed release candidate into the default branch, no stable release tag, no public extension | `FOUNDER_DECISIONS_C05.md` line 31 | D-04: **approved** (founder) |

Carried unchanged, with no new evidence: the handoff comparisons stay observational (FINAL:234-236);
runner v2 still alternates the handoff form by session parity.

## 2. Corrections of Cycle 05's own records

The independent reviews (session 3, `reports/INDEPENDENT_REVIEW_C05.md`) found these. Each
correction is a record added after the original, which stays unchanged: a dated addendum under the
record (C1 to C5, C7, C8, C11 to C13), a second matrix section (C9), a section of the cycle report
(C10, whose originals are commits), or a new record (C6; its original is a first-run record, H4, and
session 4 corrected it). C14 is corrected by this report.

| # | Original | What was wrong | Correction |
|---|---|---|---|
| C1 | `reports/TOKEN_LEDGER_AUDIT.md` lines 29-31 | the probe figures 196,410, 152,124 and 56,901 are not in the committed file the text cites | addendum lines 171-178: the committed `EXP-0051/sandbox_probe.json` holds 178,785, 133,206 and 58,201, from a later run; the equalities the text draws hold there (ledger F8) |
| C2 | `reports/RUNNER_RECOVERY_AUDIT.md` lines 58, 64 and 104; `research/experiments/EXP-0051-runner-recovery.md` lines 40, 67, 73, 84 and 92 | times and figures from earlier runs than the committed `sigkill.json` and `sandbox_probe.json` | addendum lines 173-185, from the committed files (runner F1, sandbox F5); the 20 PASS verdicts are not affected; the EXP-0051 record is not edited. Also runner F2 (low, not re-checked by session 3): the recorded code hashes, said to equal `1837fa6`'s (RUNNER_RECOVERY_AUDIT lines 72-73; EXP-0051 record lines 40-41), equal them for 13 of 14 files, and `supervisor.py` matches `b0d4cd6` (addendum lines 186-187) |
| C3 | `reports/RUNNER_RECOVERY_AUDIT.md` lines 113-116 ("Remaining limits") | it names the gates as the control but not the findings under which they can be forged | addendum lines 167-171 |
| C4 | `reports/VALUES_02_SECURITY_REVIEW.md` lines 52-53 | "the protocol allows every string in keys and values" (§2 and §7.2 do not say that) | addendum lines 161-167 (follow-up F2); the protocol defines no valid input domain, which taskbook §5 requires: a founder decision, PENDING |
| C5 | `reports/VALUES_02_SECURITY_REVIEW.md` lines 97-99 | pre-launch findings F3 to F5 had no disposition | addendum lines 144-159: all three open, to the promotion review |
| C6 | `research/candidates/pool.json`:278 | D-02 not recorded in the registry (follow-up F5) | `research/candidates/AUDIT-0002-values-0.2.md` and the VALUES_02 addendum from line 180 (session 4) |
| C7 | `governance/GATES_AND_DATA_INVENTORY.md` lines 41 and 53; `governance/PIN_PROPOSAL_C05.md` | the runner references describe runner v1 at `85dbf86` (governance F1) | addenda: inventory lines 328-342; pin proposal from line 399 (each loophole's status at `bf3ad7f`) |
| C8 | `reports/JS_BROWSER_VALIDATION.md` | low findings F2 to F6: the parity script exits 0 even when cases differ; line 137's "76,170 bytes" is the six files' total (the zip measured 76,790); three lists leave items out | addendum lines 335-345 |
| C9 | `reports/CYCLE_05_STABILIZATION.md` lines 202-219 (matrix at launch: G02, G03, G08 "PASS; review pending") | written before any review | the matrix after the reviews, lines 237-253: G02, G03 and G08 **FAIL**; both matrices are kept |
| C10 | commits `da8aa56` and `bf3ad7f`, titled "Cycle 5 session N: verified progress" | sessions 1 and 2 failed authentication in about 2 s; the runner's default title is misleading (runner F3) | `reports/CYCLE_05_STABILIZATION.md` lines 185-189; title patch P01 under `research/proposals/runner_patches/`, PENDING. The commits are not rewritten (taskbook §2) |
| C11 | `reports/TOKEN_LEDGER_AUDIT.md` lines 21 and 100 (the resume lineage form) and line 118 ("resumed session ... pass") | a report that covers a whole lineage hides the lineage's other invocations, so that form is not fail-closed (ledger F4, high) | addendum lines 159-167: until it is fixed, the form is not fail-closed and line 118 holds only for the cases its test covers; the fix is PENDING the founder |
| C12 | the three governance packages | they never used the word PENDING; the status appeared only in the cycle report (governance F2, low) | a status line in each: `governance/GATES_AND_DATA_INVENTORY.md` line 330, `governance/PIN_PROPOSAL_C05.md` line 401, `governance/PROTOCOL_D1_D8_REVIEW.md` line 604 |
| C13 | `governance/PROTOCOL_D1_D8_REVIEW.md`, the D5 and D8 rows | the D5 and D8 quotes leave out parts of their spec rows without marking the cut, and D5 drops the draft's stated reasons (governance F3, low) | the full D5 and D8 rows in its addendum (from line 602) |
| C14 | `reports/VALUES_02_SECURITY_REVIEW.md` lines 7-8 and line 96 | (a) "one decision is the founder's (§9)", while §9 lists four; (b) "no registered threshold on P1 exists", where the pre-launch Reviewer wrote "I found no registered threshold on P1 (searched `governance/`, `research/hypotheses`, `research/decisions`, `docs/`)" (`research/review/c05/values-0.3/REVIEW.md` line 22; values follow-up F4, both parts, `research/review/c05/values-0.3-followup/REVIEW.md` lines 119-124) | (a) noted in the addendum at line 171; (b) not corrected in the addenda: **corrected here**, the claim is the Reviewer's scoped search, not an absolute statement |

Session 3's summary, its seven addenda and the session-3 sections of the cycle report were
fact-checked before they were committed, and the nine problems found were corrected in the
uncommitted text (`research/review/c05/session03-factcheck/FINDINGS.md`), so no historical record
changed there.

A note on line numbers: `reports/VALUES_02_SECURITY_REVIEW.md` line 147 holds a raw U+2028, between
`p` and `q` in the F3 example of the session 3 addendum (found by this report's fact-checker; the
character is left as committed). Tools that split lines on Unicode line boundaries count one line
more after it. Every line number in this report counts newlines only, as git does.

## 3. The three kinds of record, now

`governance/GATES_AND_DATA_INVENTORY.md` §8 (lines 292-318) classifies the gates, the data and the
rules as of the preflight; it stays as written. Changes and additions since:

- **Approved (a human decision is on record):** D-01 to D-07 and the launch authorization, nothing
  else. D-02 is now also recorded in the registry (AUDIT-0002); D-03 already was (AUDIT-0001).
- **Proposed (PENDING the founder):** besides the inventory's list, the runner, ledger and gate fixes
  found by the reviews (`research/proposals/runner_patches/README.md`, including P01); values 0.3's
  promotion review (VALUES_02 §9); the protocol's valid input domain for keys and values (C4); how a
  pin commit is to be authenticated (governance F4); an append-only check of the pool inside the
  pinned gates (governance F5); Chrome's crash-folder upload setting before any further browser test
  (js-browser F7); and the login for any future launchd run (`reports/CYCLE_05_STABILIZATION.md`
  lines 190-196 and 262). `research/proposals/CONTEXT_SELECTION_VNEXT.md` (session 4) is a proposal
  too.
- **Historical (kept as they are, not endorsed):** every record of the 48-hour run, including its
  registered thresholds and results, its reports, its ledger (`orchestrator/token_ledger/ledger.jsonl`)
  and the pool's earlier steps.
- **Not one of the three kinds, but kept as written all the same** (taskbook §2: corrections are new
  records): Cycle 05's own records, such as the preflight reports as reviewed, and commits `da8aa56`
  and `bf3ad7f` with their titles. Their corrections are §2's rows.
- **Not written yet:** the next benchmark's preregistration (`research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`;
  G10 is UNKNOWN because it is not written yet, `reports/CYCLE_05_STABILIZATION.md` line 253).

## 4. What this reconciliation did not check

- `reports/CYCLE_01.md` to `CYCLE_04.md` were not re-read line by line. Only the final report and the
  lines other records cite were compared with the Cycle 05 evidence.
- Whether EXP-0044's forbidden-pattern counts (Q9 condition 4) include historical mentions (H7).
- The dollar value of session 38's cut-off call (H3): the audit gives its tokens, not its price.
- Records outside `reports/`, `research/candidates/` and `governance/` were not searched for further
  misstatements. A statement not listed here is not thereby confirmed.

## 5. Taskbook §14 fields

1. **Original failure:** §1 and §2, the "Original" and "What it said" columns.
2. **Root cause:** per row (for example H2: the runner kept only the last result's `usage`; C1 and
   C2: figures copied from earlier runs than the committed files).
3. **Relevant source commit:** `dde1634` for the first run's reports; `13062db` for Cycle 05's
   records; `1581a0f` for the values 0.2 proposal.
4. **Proposed change:** no earlier text is edited. New records: this report and AUDIT-0002.
   Appended by session 4: a dated note in `research/candidates/pool.json` (the item before it gains
   the comma JSON needs; the change is append-only in content, `pool_append_only.out`), the
   addendum at the end of `reports/VALUES_02_SECURITY_REVIEW.md` (from line 180), a dated note at
   the end of `reports/INDEPENDENT_REVIEW_C05.md` (from line 394), and session 4's narrative at the
   end of `reports/CYCLE_05_STABILIZATION.md` ("Work log, continued", from line 271). The other corrections of §2
   were appended by session 3; C14 (b) is corrected here.
5. **Verification commands:** `git diff --stat dde1634 HEAD -- reports/FINAL_RESEARCH_REPORT.md
   reports/CYCLE_01.md reports/CYCLE_02.md reports/CYCLE_03.md reports/CYCLE_04.md` (printed nothing);
   `python3 research/experiments/C05/session04/token_figures.py` (reads each of its 17 input figures
   back from its cited report line, then prints the sums); `python3 -m research.pool check`.
6. **Test inputs and hashes:** the cited files at the commits above. `research/candidates/pool.json`:
   sha256 `c882263ace3a06fb...` at `13062db`, `bfb53c403708b776...` after AUDIT-0002.
7. **Observed results:** `research/experiments/C05/session04/token_figures.out` (17 of 17 figures found
   on their lines; the sums in H1 and H2); `pool_check_after.txt` (`ok: 8 candidates, 0 problems`).
8. **Remaining limitations:** §4.
9. **Reviewer decision:** PENDING (independent_review phase).
10. **GitHub commit and push status:** committed and pushed by the runner at the end of session 4;
    not yet verified when this was written.

## Addendum, 2026-11-06: fields 6, 9 and 10 (added by runner session 7; the text above is unchanged)

Session 7 checked §5 against taskbook §14 (lines 989 to 998): all ten fields are present. A fresh
fact-check of this addendum's first text (`research/review/c05/session07-addenda-check/FINDINGS.md`)
asked for the two changes marked A13 and A14. A check of that revision
(`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`) asked for the heading to name
field 6 too (B10), and a third check for this mention of the second (C8).
- **Field 6, in part by the other addenda's standard** (A13). §5 gives only 16-digit prefixes, and
  only for `pool.json`. The full sha256 values, printed by session 7 with
  `git show <commit>:research/candidates/pool.json | shasum -a 256`:
  - at `13062db`: `c882263ace3a06fb1d33e90dff83f43fd6e21cfc96034dad7c33e845be54577d`;
  - at `dad4d48`: `bfb53c403708b7769db6cf88f29b22dd3ed984465e7178dc02e6954f9eb5d745`, unchanged at
    `2fa5041`.
- **Field 10, now checked.** `git log` gives `dad4d48` ("Cycle 05 session 4: D-02 in pool
  (AUDIT-0002), integrity reconciliation, context selection proposal") as the only commit of this
  file. The runner's log has, at line 22, "[2026-11-06T08:34:45Z] pushed: session 4: remote
  dev/tbs-stabilization-cycle-05 = dad4d48ce0 (verified)" (`orchestrator/state/runner/runner.log`).
- **Field 9** stays PENDING: the independent_review phase starts at 13:04:01Z.
- **This addendum** is to be committed and pushed by the runner at the end of session 7. That was
  not verified when this was written (A14).

## Addendum, 2026-11-06: the independent review (added by runner session 8; the text above is unchanged)

- **Field 9, the Reviewer decision.** `research/review/c05/integrity/REVIEW.md`, topic
  `integrity`, of commit `1087174`: **PASS**.
  - Every check, I1 to I8, passed. It has nine low findings, answered below. F2 and F3 concern
    AUDIT-0002 and are answered in its own addendum.
  - This replaces field 9's "PENDING" above, and the session 7 addendum's "stays PENDING".
  - These answers have had no check of their own.
- **F1 (low), field 5.** `python3 -m research.pool check` passes only in a git checkout with
  history. In a `git archive` copy its 17 git checks fail, and it exits 1.
- **F4 (low), the launch authorization's provenance.**
  - H11 and §3 class "D-01 to D-07 and the launch authorization" as approved.
  - D-01 to D-07 are recorded at `governance/FOUNDER_DECISIONS_C05.md` lines 28 to 34.
  - The launch authorization is recorded at `docs/directives/v3.1-cycle05-launch.md` lines 3 and 4
    ("Recorded verbatim from the project owner's message ... received at about 05:01Z"). The founder
    decisions file does not mention it.
  - So H11's "No later decision is recorded" holds for that file only.
- **F5 (low), a new row H15.** It belongs in §1's table; it is given here because the table is
  not edited. The review also asks for a new arithmetic script beside `token_figures.py`. That
  script is not written, so that part is open; the row cites the Reviewer's scratch script
  instead.

| # | Original | What it said | What the evidence says now | Correcting record | Kind and state |
|---|---|---|---|---|---|
| H15 | FINAL:286-288; FINAL:243-247 | "Total recorded use, sessions 1 to 54 and the calls of EXP-0001 to EXP-0043: 2,120,969,836 tokens (35.3% of the 6B soft ceiling) and $1021.84"; Cycle 4's cost rows: "no check covers them" | The total is low by session 38's cut-off call (343,337 tokens, H3): it is 2,121,313,173 tokens, 35.3552% of 6B, which rounds to 35.4%. The dollars are low by that call's price, which is not known (§4). Cycle 4's cost rows were matched once, by the ledger audit: sessions 55 to 64 equal the final report's Cycle 4 table (511,527,025). `final_report_numbers` still does not check them | `reports/TOKEN_LEDGER_AUDIT.md` lines 63 and 68-70; the Reviewer's `final286_check.py` and `final286_check.out` in `research/review/c05/integrity/` | historical; qualified |

- **F6 (low), §3's last bullet.** "Not written yet: the next benchmark's preregistration" was true
  at `dad4d48`.
  - Session 6 wrote it (`2fa5041`). It is a proposal, PENDING the founder.
  - Session 8 had it independently reviewed: `research/review/c05/proposals/REVIEW.md`, PASS,
    with G10 PASS.
- **F7 (low), fields 2 and 6.**
  - **Field 2.** Its "per row" holds only for the rows that state a cause. The Reviewer names H1,
    H2, H3, C1, C2, C7, C9, C10 and C11 as rows that state one, and H4, H6, C3 to C6, C8 and C12 to
    C14 as rows that state none.
  - **Field 6.** It gains the sha256 of `token_figures.py`'s two input files, printed by session 8
    with `git show <commit>:<path> | shasum -a 256`:
    - `reports/FINAL_RESEARCH_REPORT.md` at `dde1634`:
      `4db6a94820da4743a08cf35de3d8381c028be5e5f7b59621691abf8e0f6cc1fa`;
    - `reports/TOKEN_LEDGER_AUDIT.md` at `13062db`:
      `c45649afe9b3a614f1b376d160205041c8107648e7d7475996b0047cbba1dfdc`.
- **F8 (low), the figure check.**
  - `token_figures.py` checks that each figure is on its cited line, not that it is in the right
    cell. Swapping two cells of FINAL:308 still passes.
  - No result is affected, because those cells are in the right columns at the commit.
  - A cell-level check needs a new script, and `token_figures.py` stays as committed. This is open.
- **F9 (low), for the founder.** The preflight commit `16afd47` reworded two first-run sentences of
  `extension/INSTALL.md` in place:
  - "so none of the JavaScript below has been run." became "... had been run in those sessions.";
  - "(not run in any session so far)" became "(first run in Cycle 05, ...)".

  The first rewording has no Cycle 05 marker; the original is at
  `git show dde1634:extension/INSTALL.md`. The file is an instructions file that FINAL:231-233
  cites, not a run record. Whether rule 7 (history is immutable) covers it is the founder's decision.
- **Field 10 for this addendum.** The runner is to commit and push it at the end of session 8. That
  was not verified when this was written.
