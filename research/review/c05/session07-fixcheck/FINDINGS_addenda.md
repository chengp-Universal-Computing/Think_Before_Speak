I found no wrong value in the revisions: every new hash, commit, date, ancestor statement, line reference and log quotation is right. 14 of the 16 answers are fixed and 2 are fixed in part. There are ten new findings: one medium, about the R4 correction, and nine low. I edited nothing.

**What I checked against**
- **The copy:** all 15 hashes in `fixcheck_brief_hashes.txt` match the clean copy.
- **Appended only:** in each report, the text above the session 7 addendum is byte-identical to `git show 2fa5041:<file>`.
- **The diff:** I applied `addenda_fixes.diff` to the first checker's copy of the reports (`/tmp/claude-501/c05s07-addenda.NqnJVr`, whose hashes equal its `brief_hashes.txt`). The result equals the current text exactly, for all four reports. I only read that copy.
- **Real repository:** I ran only `git log`, `show`, `rev-parse`, `merge-base --is-ancestor` and `ls-tree`, and read `runner.log`.
- **One test run:** I ran v1's own `tests/test_agent.py` against v1's `orchestrator/agent.py`, both taken with `git show dde1634:…`, in my scratch folder `$TMPDIR/c05fixcheck-b` with `python3 -I -B`. Result: `Ran 6 tests`, `OK`. So "v1 passes it" is confirmed directly.

## New findings

**B1 (medium).** `reports/RUNNER_RECOVERY_AUDIT.md` lines 233–242, the R4 correction.
- **Problem:** it says R4's repair "rests on the real SIGKILL exercise (§3)" and that this "agrees with the runner Reviewer's F6". It leaves out the same Reviewer's verdict on R4's guarantee.
- **Evidence:** `git show 2fa5041:research/review/c05/runner/REVIEW.md`:
  - Line 39, U2-4 "No duplicate execution after restart": **UNKNOWN** (F6, F8).
  - Lines 128–134, F8, reproduced: "A kill between the watchdog's spawn and `on_spawn`'s save leaves a live agent that the resumed runner does not wait for … start a second agent beside the first."
  - The reproduction says "_reattach returned after 0.0s; agent group still alive afterwards: True".
- **Why it matters:** F8 is a gap in R4's repair itself. Neither the session 3 addendum (lines 145–157 list F5, F3, F6, F7) nor the correction names it. The SIGKILL exercise killed the runner while the agent ran (§3, line 60), not in that window.
- **Fix:** add "The Reviewer rated no duplicate execution UNKNOWN (U2-4) and reproduced F8 (low): a window in which R4's reattach leaves a live agent unwaited. The SIGKILL exercise does not cover it."

**B2 (low).** RUNNER lines 3–4 against the correction at 233–242.
- **Problem:** the Outcome still says "each repair has a test that runner v1 fails". The correction shows this is false for R4 but is limited to "the R4 row (line 24)".
- **Evidence:** `REVIEW.md` line 35 (U1-test FAIL: the R4 and R2b mutants survive) and line 51 (U7: "not reproduced for R4 and the R2 retry (F6, F7)").
- **Fix:** extend the correction to lines 3–4, naming R4 and the R2 retry.

**B3 (low).** RUNNER line 199, "Two it gives only in part are completed below".
- **Problem:** the field 3 row (line 209) now says the repair's commit "is not named in the report (A8); it is below". By the TOKEN addendum's own rule (line 197 marks field 3 **in part** when the commit is missing), RUNNER's field 3 is also in part. That makes three fields completed below, the same kind of miscount as A4.
- **Fix:** mark field 3 **in part** and say "Three".

**B4 (low).** The A12 command in `research/experiments/C05/session07/README.md` line 175 does not match the addenda (TOKEN line 237, RUNNER line 267).
- **Problem:** the addenda say `git diff --stat HEAD -- <these paths>` "printed no change to any of them". The README says the rerun at 11:26:15Z "printed only the runner's usage ledger, which is not among them". A diff limited to the hashed paths cannot print `usage-run-28617b6b.jsonl`, so the command that was run is not the one named. No output was saved.
- **The substance holds:** the git status at the start of my check (11:31Z) lists none of the hashed paths as changed.
- **Fix:** save the exact command and its output under `research/experiments/C05/session07/`, and name that command in the addenda.

**B5 (low).** README line 174, A11, "Answered by committing it with this session".
- **Problem:** this states a future commit as fact, the kind A14 flagged. The README is untracked (`??`).
- **Also:** TOKEN 188–189, RUNNER 200–201 and VALUES 196–197 still cite it without a sha256.
- **Fix:** write "is to be committed (not verified when written)", and cite its sha256 (`cdd4c1e3…`).

**B6 (low).** README §4 (lines 110–132) was not updated after the revision.
- **Stale table:** it still says these were "given in full before": TOKEN field 10, RUNNER fields 3 and 10, VALUES field 10, and all ten of the reconciliation report's fields. The revised addenda now say:
  - each of the three field 10 sentences stated a push before it happened (A3);
  - VALUES' session 4 addendum gives no push statement;
  - RUNNER never names `cba8a18` (A8);
  - the reconciliation report's field 6 is "in part" (A13).
- **Missing commands:** §4's list lacks the commands behind the revision's new values (the `ledger.py`, `gitops.py` and `test_agent.py` blobs, the `85dbf86` commands, the reports' `git log`, the `pool.json` hashes). §5 (lines 158–160) lists them only by kind and saves no outputs. So "Session 7 printed every commit and hash given here" cannot be checked against the README: UNKNOWN.
- **Fix:** add a dated note to §4, list the commands and save their outputs.

**B7 (low).** TOKEN line 251, `call_costs.py`.
- **Problem:** the hash given is the file after `b0d4cd6`. The addendum says the file changed after the run, but gives no hash for the version EXP-0050 ran with.
- **Evidence:** `git show cba8a18:research/experiments/call_costs.py | shasum -a 256` gives `94b3b9ecf8a099e726211730af52edc56e1157e3574f256f4fb556a7628be742`, and `a302fe6` gives the same. The change before `b0d4cd6` was `1581a0f`.
- **Fix:** add a row for that version.

**B8 (low).** TOKEN line 248 (`cost_state_audit.json`) and lines 253–255.
- **Problem:** the closing sentence ("Two of the reconstruction's inputs are not in the repository") implies the table rows are inputs of the reconstruction. `cost_state_audit.json` is not one.
- **Evidence:**
  - `exp_0050_reconcile.py` never mentions `cost_state_audit` (grep). It rebuilds the audit with `session_usage.build()` (its line 59; `session_usage.py` lines 31–32 and 149).
  - The EXP-0050 record (lines 59–60) calls the file "the earlier audit … (sessions 1 to 64), left as it was", which a rebuild reproduced.
- **Fix:** label its role, and note that the reconstruction does not read it.

**B9 (low).** The id lists in the addenda intros.
- **Problem:** TOKEN line 191 "(A1 to A16)" and RUNNER line 203 "(A2 to A12)" give ranges that include ids not about those reports. TOKEN's A4 change (lines 187–188) carries no id, yet README line 158 says "Each change is marked with its finding's id".
- **Fix:** list the ids (TOKEN: A1, A3–A7, A12, A16; RUNNER: A2, A3, A8, A9, A12) and mark A4.

**B10 (low).** Two small text points.
- The reconciliation report's heading (line 140) still says "fields 9 and 10", though the addendum now also covers field 6. Fix: "fields 6, 9 and 10".
- TOKEN line 213 cites line 214 (where the ledger is read) as the budget check. The comparison itself is line 292 of the control copy. Fix: cite 214 and 292.

## A1 to A16

| Id | Status | Place |
|---|---|---|
| A1 | fixed | TOKEN 247–251, 253–255 (see B7, B8) |
| A2 | fixed | RUNNER 233–242; v1 passing confirmed by a test run (see B1, B2) |
| A3 | fixed | TOKEN 204, RUNNER 216, VALUES 214 |
| A4 | fixed | TOKEN 187–188 (unmarked; the same kind of miscount now in RUNNER, B3) |
| A5 | fixed | TOKEN 197, 207–216 |
| A6 | fixed | TOKEN 217–219 |
| A7 | fixed | TOKEN 201 |
| A8 | fixed | RUNNER 209, 224–227 (field 3 not marked in part, B3) |
| A9 | fixed | RUNNER 255–258, 274–276 |
| A10 | fixed | VALUES 237–239 (record lines 19–21, 43, 54 verified) |
| A11 | fixed in part | README is in this copy, but untracked, cited without a hash, and "committing it" is stated as done (B5, B6) |
| A12 | fixed in part | TOKEN 237, RUNNER 267; the README's account contradicts the named command (B4) |
| A13 | fixed | reconciliation report 145–150 |
| A14 | fixed | reconciliation report 156–157 |
| A15 | fixed | VALUES 199–201 |
| A16 | fixed | TOKEN 255 |

## Facts recomputed, all right
- **sha256:**
  - `ledger.jsonl` `65d8c133…`, `cost_state_audit.json` `5bc0f379…`, `exp_0050_reconcile.py` `da6b69aa…`, `session_usage.py` `2c9bbb63…`, `call_costs.py` `516ac8dc…`;
  - `e2e_smoke.json` `2c9f2cc5…`, `launch_env.json` `641014d8…`, `all_sessions.json` `b30a866b…`;
  - `pool.json` `c882263a…` at `13062db`, and `bfb53c40…` at both `dad4d48` and `2fa5041`.
- **Blobs:** `ledger.py` `73d50e2a…` and `gitops.py` `43545e03…` (the same at `dde1634` and in the control copy); `test_agent.py` `19a7b26c…` at `dde1634`, `85dbf86` and `2fa5041`; `85dbf86`'s `agent.py` is `c84528c4…`.
- **Commits:**
  - This file's commits per report: TOKEN `a302fe6`, `13062db`; RUNNER `6103048`, `13062db`; VALUES `a302fe6`, `13062db`, `dad4d48`.
  - `test_agent.py` has only `e92365f` and `309ee8c`, both ancestors of `dde1634`.
  - `85dbf86`'s subject says "baseline 1,385 tests … pass".
  - `ledger.jsonl` last changed in `6b8690e`, an ancestor of `dde1634`.
  - `cba8a18` is an ancestor of `origin/dev`, which is `2fa5041`.
- **Dates:** `b0d4cd6` is 00:15:54-06:00, which is 06:15:54Z. 05:49:05Z is EXP-0050 record line 36.
- **Line references:** EXP-0050 51–57; EXP-0051 120 and 155–159 (the part E heading is 153); control `runner.py` 387 and 214; TOKEN 28–33, 133, 147, 171–178; RUNNER 24.
- **runner.log:** lines 19, 22 and 28 are quoted exactly.

## Verdicts
1. **Each answer: FAIL.** 14 of 16 are fixed; A11 and A12 are fixed only in part.
2. **New facts: PASS.** Every value is right. That session 7 itself printed them is UNKNOWN (B6).
3. **New unsupported claims: FAIL.** B1 (medium) on the R4 correction, with B2, B3, B7 and B8 (low).
4. **The README: FAIL.** §4's table is stale (B6); A11 is stated as done (B5); the A12 command does not match (B4); "each change is marked" is not quite true (B9). Its other claims are right: the brief was hashed at 11:09:22Z; the first checker's verdicts and finding counts are as stated; the diff is exact; the edits are appended only; no test reads the four reports. The Agent-tool figures and the "verbatim" claim are UNKNOWN.

Finished at 2026-11-06T11:38:55Z (`date -u`).
