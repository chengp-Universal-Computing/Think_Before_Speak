# Fact-check findings: reports/RESEARCH_INTEGRITY_RECONCILIATION.md (version sha256 366a8dc2...)

Saved by runner session 4 from the fact-checker's final reply (2026-11-06; launched about 07:58Z,
reported at about 08:10Z, 37 tool uses, 703,556 ms by the Agent tool's figures). The harness refused
the checker's own Write of this file ("Subagents should return findings as text"), as it did in
session 3. The text below is the reply as received; the checker's scripts and outputs are the
`fc_*` files in this folder.

---

I checked about 320 statements in the report and found 19 problems: none high, 6 medium, 13 low. Every number in it is right, and so is every `FINAL:N` reference. No row presents anything as approved beyond D-01 to D-07 and the launch authorization.

The harness refused my `Write` of `FINDINGS.md` ("Subagents should return findings as text"), so the list is below and I did not write that file another way. My scripts and their outputs are in `research/review/c05/session04-factcheck/`. Use `fc_lines2_*.out` for line numbers: `fc_lines_*.out` counts lines with `str.splitlines()`, which runs one line ahead after a raw U+2028 at line 147 of `reports/VALUES_02_SECURITY_REVIEW.md`. Under git's newline numbering, the report's VALUES_02 citations are correct.

Report hash `366a8dc2…` throughout, the same as in `session04/brief_hashes.txt`. Line numbers are newline-based. "Report:N" means `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` line N.

## Findings

**K1 (low). Report:23, H1:** "The whole run, sessions 1 to 67 plus the same calls, reconstructs to 2,761,233,389."
- The sum is right, but `TOKEN_LEDGER_AUDIT.md:72-76` reports two items apart that this leaves out: the 7 smoke calls, and two non-runner Claude Code sessions of 21,840 and 21,850 tokens.
- Fix: "…sessions 1 to 67 plus the calls, smoke calls and the two non-runner sessions excluded".

**K2 (medium). Report:24, H2:** "the ledger missed **40.5%** (1,631,887,489 of 2,743,426,123)".
- 1,631,887,489 is what the ledger held: 59.5% of the total. It missed 1,111,538,634 (`TOKEN_LEDGER_AUDIT.md:3-5`).
- Fix: "(it held 1,631,887,489 of 2,743,426,123 and missed 1,111,538,634)".

**K3 (low). Report:27, H5:** cites taskbook line 485 for both points. The quote "not proof that the earlier token-saving result remains valid" is on line 487.
- Fix: "(lines 485 and 487)".

**K4 (low). Report:28, H6:** "EXP-0044's results, thresholds and files are unchanged."
- This holds for EXP-0044's own files (governance G4).
- But `AUDIT-0001-linker-v2.md:75-81` records an edit to `tests/test_exp_0044_driver.py`, and `exp_0044 pins` now reports the rejection.
- Governance F6 (`INDEPENDENT_REVIEW_C05.md:339-340`): the edited test makes 13 tests error in a copy without git history.
- Fix: add "(the driver's unfrozen test now asserts the refusal; governance F6)".

**K5 (low). Report:29, H7:** "the error the next benchmark must avoid (line 751)".
- Line 751 is in taskbook §10, under "Coverage Verification" (line 738) of the Proposed Sender Architecture (line 718). It is not in §11, the benchmark redesign (line 772).
- Fix: "the taskbook asks the sender's coverage verification to avoid this (§10, line 751)".

**K6 (low). Report:29, H7:** "the registered verdict, and D-03, do not depend on condition 4".
- The verdict part is right: all four conditions must hold (AUDIT-0001:24-34).
- D-03 is the founder's decision, worded "failed its preregistered improvement criteria" (`FOUNDER_DECISIONS_C05.md:30`). Saying what it depends on is interpretation.
- Fix: "the registered verdict does not depend on condition 4; D-03's stated ground holds through condition 3".

**K7 (low). Report:30, H8, Kind column:** "G07 PASS for the automated headless steps".
- The matrix says "PASS for the automated headless steps (not reproduced)" (`CYCLE_05_STABILIZATION.md:250`).
- Fix: add "(not reproduced)".

**K8 (low). Report:32, H10:** "a root-level `json.py` or a planted `.pyc` forges the gates".
- The sources say "can forge" / "can be forged" (`CYCLE_05_STABILIZATION.md:251`, `INDEPENDENT_REVIEW_C05.md:14-15, 160-161`). It is a capability; no planted file was found.
- Fix: "can forge".

**K9 (low). Report:33, H11, Kind column:** "D-01 to D-07: approved (founder); everything else stays unapproved".
- This leaves out the launch authorization, which the same row names and §3 (report:68) lists as approved.
- Fix: "D-01 to D-07 and the launch authorization: approved".

**K10 (low). Report:36, H14:** "taskbook header (lines 17-18: release candidate `d550233`, `v0.2.0rc1`)".
- Line 17 is the reported final commit; the release candidate is on line 18.
- `v0.2.0rc1` is not a git ref: `research/experiments/C05/preflight_git.txt:69-71` shows `git rev-parse --verify` exit 1, and `git tag --list` shows only `tbs-cycle-01` to `04`.
- Fix: cite line 18 and add "(`v0.2.0rc1` is a label; no such ref, preflight_git.txt:69-71)".

**K11 (low). Report:43-44 and 53, the §2 intro and C6:** "The independent reviews (session 3) found these. Each correction is a dated addendum under the record."
- C6's correction is session 4's (AUDIT-0002 plus an appended pool note).
- C9's correction is a second matrix section.
- C10's original is two commits, which cannot take an addendum.
- C6's original (`pool.json:278`, written in `1581a0f`, session 49) is a first-run record already in H4, not one of "Cycle 05's own records".
- Fix: reword the intro, and mark C6 as a first-run record or move it to H4.

**K12 (medium, omission). C2:** lists runner F1 and sandbox F5 only. It leaves out runner F2.
- The correction is at `RUNNER_RECOVERY_AUDIT.md:186-187`: the recorded code hashes equal `1837fa6`'s for 13 of 14 files; `supervisor.py` matches `b0d4cd6`.
- It corrects lines 72-73 of that report and `EXP-0051-runner-recovery.md:40-41`.
- `INDEPENDENT_REVIEW_C05.md:363` lists "runner F1, F2" among the corrections done.
- Fix: add F2 and lines 186-187 to C2.

**K13 (medium, omission). §2 / C1:** C1 lists only `TOKEN_LEDGER_AUDIT.md` lines 29-31.
- The same addendum (lines 164-166) qualifies more of that report: line 21 (§1) and line 100 (§5) describe a lineage form that is not fail-closed, and the "resumed session … pass" row on line 118 (§6) holds only for the cases its test covers. This is ledger F4.
- Fix: add a row for these.

**K14 (medium, omission). §2 / C7:** covers governance F1 only.
- Governance F2 (the packages never said PENDING; `INDEPENDENT_REVIEW_C05.md:337-338`) was answered by status lines at `GATES_AND_DATA_INVENTORY.md:330`, `PIN_PROPOSAL_C05.md:401` and `PROTOCOL_D1_D8_REVIEW.md:604`.
- Governance F3 (cut D5 and D8 quotes) was answered by the full rows at `PROTOCOL_D1_D8_REVIEW.md:607-616`.
- Both are listed as done at `INDEPENDENT_REVIEW_C05.md:367-369`.
- Fix: add rows for both.

**K15 (low, omission).** Values follow-up F4 corrects VALUES_02 lines 7-8 ("one decision is the founder's (§9)", while §9 lists four). The correction is at VALUES_02 line 171, and §2 does not list it.
- Fix: add it to C4 or C5.

**K16 (low). Report:59:** "Session 3's own summary was fact-checked".
- The check covered the summary, the seven addenda and the session-3 sections of the cycle report (`INDEPENDENT_REVIEW_C05.md:378-380`; `session03-factcheck/FINDINGS.md:8-10`).
- Fix: name all three.

**K17 (medium, classification). Report:77-80, §3 "Historical":** includes "the Cycle 05 preflight records as reviewed; and commits `da8aa56` and `bf3ad7f`".
- "Historical record" is defined as what the first 48-hour run did (`FOUNDER_DECISIONS_C05.md:15-17`; taskbook lines 580-584). Cycle 05 records are not in that kind.
- Fix: list them separately as "kept as written (taskbook §2: corrections are new records)", or say plainly that the term is being extended.

**K18 (low). Report:75-76, §3 "Proposed (PENDING the founder)":**
- "the next benchmark's preregistration, which is not written yet" is an unwritten deliverable, not a rule awaiting a decision. The cycle report carries it as G10 UNKNOWN (`CYCLE_05_STABILIZATION.md:253`).
- "the login for any future launchd run" has no citation (its source is `CYCLE_05_STABILIZATION.md:190-196, 262`).
- Fix: move the preregistration to a "not yet written" note, and cite the launch-incident lines.

**K19 (medium). Report:98-99, §5 field 4:** "none to any earlier record. New records only: this report and AUDIT-0002; the corrections of §2 were already appended by session 3."
- Session 4 also appended a note to `research/candidates/pool.json`. To do so it changed line 279 by adding a comma, then added line 280 (`git diff HEAD`). The change is append-only in content (`pool_append_only.out`) and AUDIT-0002:42-43 discloses the comma.
- Session 4 also added an addendum to `VALUES_02_SECURITY_REVIEW.md`, lines 180-190.
- C6's correction is session 4's, not session 3's.
- Fix: "New records: this report and AUDIT-0002; appended: a dated note in pool.json (the previous item gains a JSON comma) and the VALUES_02 addendum from line 180; the other corrections in §2 were appended by session 3."

## Checked and found correct
- **First-run reports:** the five are byte-identical at `dde1634`, at HEAD and in the working tree. `git diff --stat` prints nothing.
- **Taskbook lines** 17, 18, 45, 247, 255, 477, 485, 656 and 751, and §2, §5, §7, §9 and §14 (all ten fields).
- **Every FINAL:N range** in H1 to H14 and in the "carried unchanged" line.
- **Token figures:**
  - `token_figures.py` re-run in a clean copy (with `-I`) gives the same output as the working tree's `token_figures.out`, and all 17 inputs are found on their lines.
  - The census shows no stray line separators in the files it reads, so its `splitlines()` numbering is safe there.
  - 2,634,397,343, 343,337, 2,761,233,389 and 126,836,046 are right.
  - The percentages round correctly: 49.24%, cycle 2 at 58.351% (so 58.4%), 40.516% and 11.06%.
- **Line references** in all of these: TOKEN_LEDGER_AUDIT, RUNNER_RECOVERY_AUDIT, VALUES_02 (newline numbering), JS_BROWSER_VALIDATION, GATES_AND_DATA_INVENTORY, PIN_PROPOSAL (from line 399), PROTOCOL_D1_D8 (from line 602), CYCLE_05_STABILIZATION (185-189, 202-219, 237-253), FOUNDER_DECISIONS (24-34, 31, 36-50, 58-60), AUDIT-0001 (41-49), EXP-0051 (40, 67, 73, 84, 92).
- **Finding ids, severities and outcomes** against INDEPENDENT_REVIEW_C05, including the nine fact-check problems K1 to K9.
- **Commits and refs:**
  - `da8aa56` and `bf3ad7f` titles; `a962713` is the manifest's only commit.
  - `a6f6d64` is on `candidate/values-0.3-f1`.
  - `git blame` puts `pool.json:278` in `1581a0f`, and that commit's line 215 holds the same text.
- **Registry state:** linker_v2 has `scored` then `rejected`; values 0.2 stays `scored`.
- **Hashes:** pool.json is `c882263a…` at HEAD and `bfb53c40…` in the working tree.
- **Session 4 outputs:** `pool_check_after` and the append-only check outputs read as the report says.
- **Other:** handoff parity is at `runner.py:609-610`. `BENCHMARK_VNEXT_PREREGISTRATION.md` does not exist. The launch file exists.

## Not checked
- The Reviewers' own `REVIEW.md` files. I checked finding ids against the summary and the addenda only.
- The committed `sigkill.json` and `sandbox_probe.json` themselves.
- EXP-0042, EXP-0044, EXP-0049 and EXP-0050 data.
- I did not re-run `research.pool check` or any tests; I only read the recorded outputs.
- CYCLE_01 to CYCLE_04 content, beyond confirming they are unchanged.
- AUDIT-0002's claims that the report does not use.
- The header's "from about 07:55Z" beyond file times: the report was last modified at 07:56:56Z and `token_figures.out` at 07:54:11Z.
- Push status.
