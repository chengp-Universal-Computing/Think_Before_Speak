Every hash, commit, date and log line in the revision is right, and `addenda_facts.txt` matches a rerun of its script. But the answers are incomplete: of B1 to B10, six are fixed, three are fixed in part and one is not fixed. There are nine new low findings, C1 to C9, and none medium or high. I edited nothing.

**What I checked against**
- **The copy:** all 9 hashes in `brief_hashes.txt` match the clean copy.
- **The diff:** I reverse-applied `addenda_fixes2.diff` to the current reports. The result equals the previous checker's copy (`/tmp/claude-501/c05s07-fixcheck.XX8JD3`) for all four reports, so the diff is exact. VALUES is unchanged in this round.
- **Appended only:** the first 183, 195, 138 and 190 lines of the four reports equal `git show 2fa5041:<file>`.
- **The facts script:** I ran a copy of `addenda_facts.py` against the real repository, with the root path pointed there. Its output equals `addenda_facts.txt` line for line, except the `git diff` section, which I left out (see check 3).
- **The README:** `research/experiments/C05/session07/README.md` is not in the clean copy or the brief's hash list. I did not read it.

## B1 to B10

| Id | Status | Note |
|---|---|---|
| B1 | fixed | RUNNER 247–253; wording issues in C1–C3 |
| B2 | fixed | RUNNER 254–257; the heading still says only "R4 row (line 24)" (C4); "does not hold" is stronger than its source (C5) |
| B3 | fixed | RUNNER 199 "Three", 213 "**in part**"; fields 3, 5 and 6 are the three |
| B4 | fixed in part | The addenda now cite `addenda_facts.py`/`.txt`, where the command and its output are saved. The README's line 175 account is UNKNOWN (not in the copy). "Exactly these paths" is wrong (C6) |
| B5 | not fixed | TOKEN 189, RUNNER 201 and VALUES 196 still cite the README without a sha256. The README's "Answered by committing it" is UNKNOWN (not in the copy) |
| B6 | fixed in part | The commands and outputs for the git facts are now saved. The README §4 table is UNKNOWN. `85dbf86`'s "1,385 tests" is not in `addenda_facts.txt` (C9) |
| B7 | fixed | TOKEN 258: `94b3b9ec…` at `cba8a18` is right; "1581a0f is the change before" is right; "as EXP-0050 ran it" is an inference (C7) |
| B8 | fixed | TOKEN 254. Verified: `exp_0050_reconcile.py` never names the file, and `session_usage.build()` reads only the ledger, the session records and the transcripts. EXP-0050 lines 59–60 say a rebuild reproduced the audit |
| B9 | fixed in part | The id lists are corrected and A4 is marked. But B9's own change carries no "(B9)", while TOKEN 195 and RUNNER 207 say "the changes marked … B9" (C8) |
| B10 | fixed | The reconciliation heading now names fields 6, 9 and 10. Control `runner.py` line 214 is `return self.ledger.totals()["total_tokens"]` and line 292 is `if self.tokens_used() >= self.cfg["token_budget"]:`. Line 387 is the ledger append. The B10 change is unmarked, and that report never mentions the second check (C8) |

## Check 2: the R4 correction against its sources

These hold:
- U2-4 is rated UNKNOWN at `REVIEW.md` line 39.
- F8 is rated low and reproduced.
- U1-test is FAIL, with the R4 and R2b mutants surviving (line 35).
- The U7 quote at line 51 is exact.
- The Outcome quote is on line 4, and the R4 row is line 24.
- Report §3, line 60 says the runner was killed while the agent ran. `sigkill.json` backs "does not cover it" more strongly: its `inflight_at_kill` already holds pid 35350, so the kill came after the pid was saved.
- "A gap in R4's repair itself" holds: F8's code lines (agent.py:213-216, watchdog.py:62-65, runner.py:847-863) are the R4 repair lines listed in the Reviewer's U1-fix check.

## New findings (all low)

**C1 (low). RUNNER line 249–250: "the save of the agent's pid" names the wrong pid.**
- **Evidence:** `_on_spawn` (runner.py:713-717) saves `proc.pid`. That is the watchdog's pid (agent.py:213-216 starts the watchdog with `start_new_session=True`). The agent's own pid is `child_pid` in `watchdog.json` and is never saved. `REVIEW.md` line 128 says "`on_spawn`'s save", and lines 132 and 137 speak of the watchdog's pid.
- **Fix:** write "the save of the watchdog's pid (`on_spawn`)".

**C2 (low). RUNNER line 249: "lines 128 to 134" cuts F8 short.**
- **Evidence:** F8 runs from line 128 to 138. The quoted reproduction result ends on line 135, which also says the positive control could not run (`ps` was refused).
- **Fix:** cite lines 128 to 138.

**C3 (low). RUNNER line 253: "The session 3 addendum names F5, F3, F6 and F7, but not F8" is incomplete.**
- **Evidence:** that addendum's corrections also name runner F1 (line 175) and F2 (line 186). Runner F4 (low, `REVIEW.md` 88–93) is not named either, so F8 is not the only one left out.
- **Fix:** write "Its review summary (lines 148 to 157) names F5, F3, F6 and F7; its corrections name F1 and F2 (lines 175, 186); F4 and F8 are not named."

**C4 (low). RUNNER lines 237–238: the correction's heading still limits it to "§1, the R4 row (line 24)".**
- **Evidence:** the body now also corrects lines 3 and 4 (lines 254–257).
- **Fix:** make the heading "A correction to the Outcome (lines 3 and 4) and §1's R4 row (line 24)".

**C5 (low). RUNNER line 254–255: "does not hold" claims more than its sources show.**
- **Evidence:**
  - U7 says only "not reproduced" (line 51).
  - U1-test ran 55 tests from six named test files against v2 mutants (lines 35 and 111), not the whole suite and not v1.
- **Fix:** write "is not shown for R4 or for R2's tag retry".

**C6 (low). TOKEN line 242 and RUNNER line 282: "`git diff --stat HEAD --` over exactly these paths".**
- **Evidence:** `addenda_facts.py` line 76 runs one diff over `AT_2FA`. That is 22 paths: both tables plus `pool.json`, not exactly either table. The conclusion still holds, since the diff covered every path in each table.
- **Fix:** write "over the 22 paths of `addenda_facts.py` (both tables and `pool.json`)".

**C7 (low). TOKEN line 258: "as EXP-0050 ran it, at `cba8a18`" is inferred, not recorded.**
- **Evidence:**
  - The inference rests on commit order. `call_costs.py`'s commits are `1581a0f` (2026-11-04) and then `b0d4cd6` (06:15:54Z). The run was at 05:49:05Z, and its outputs were committed in `a302fe6` (05:51:45Z).
  - Nothing records the working-tree copy that actually ran. In this same cycle, the Reviewer's F2 found a run that used an uncommitted file.
- **Fix:** write "the committed version when EXP-0050 ran (`cba8a18`, unchanged since `1581a0f`); the copy it ran is not recorded".

**C8 (low). The lists of what each check asked for are incomplete or unmarked.**
- **Evidence:**
  - TOKEN 195 and RUNNER 207 leave out B5, which asked for the README's sha256 in TOKEN 188–189, RUNNER 200–201 and VALUES 196–197.
  - No "(B9)" mark appears anywhere in either report.
  - VALUES does not mention the second check, `addenda_facts.txt` or the B5 point.
  - The reconciliation report does not mention the second check, and its B10 heading change is unmarked.
- **Fix:** mark B9 and B10 in the text. Answer B5 in all three reports, or record it as declined. Add the second-check line to the VALUES and reconciliation addenda.

**C9 (low). RUNNER line 243: "where 1,385 tests passed" is not in `addenda_facts.txt`.**
- **Evidence:** RUNNER lines 200–202 say the outputs are in `addenda_facts.txt`, but its source is only `85dbf86`'s commit subject ("baseline 1,385 tests and 5 gates pass"). The script never prints it, and a commit subject is the committer's statement, not a test record.
- **Fix:** print `git log -1 --format=%s 85dbf86` in the script, and write "whose commit message says 1,385 tests passed".

## Verdicts
1. **Each answer: FAIL.** B5 is not fixed, and B4, B6 and B9 are fixed only in part. The README parts of B4, B5 and B6 are UNKNOWN because the README is not in the copy.
2. **The runner report's correction: FAIL.** Every cited line and quote is right, but C1 names the wrong pid, and C2 to C5 are imprecise or claim more than the sources show.
3. **New facts: PASS.** Every hash, blob, commit, date, ancestor statement, `runner.log` line and line reference I recomputed is right; only one range is short (C2). `addenda_facts.txt` matches the rerun in every section except `git diff`. I did not run that one: it is not on the brief's list and can rewrite `.git/index`. The git status taken at 11:49Z shows none of the 22 paths changed, which agrees with it.
4. **New errors: FAIL.** C1 and C3 to C9 are new unsupported or imprecise claims; C2 is the short range. All are low.

My scratch files (the facts rerun and the reverse-applied reports) are in `$TMPDIR/c05fc2/`.

Finished at 2026-11-06T11:57:12Z (`date -u`).
