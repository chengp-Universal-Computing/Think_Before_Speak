I found no wrong fact in the four addenda. The maps and the "unsupported claims" check have gaps: two medium findings and fourteen low ones. Nothing was edited.

**What I checked against:** the clean copy at `/tmp/claude-501/c05s07-addenda.NqnJVr`. All six hashes in `brief_hashes.txt` match. In each report, the text above the new addendum is byte-identical to `git show 2fa5041:<file>`, and the added lines in `addenda.diff` equal the appended bytes. In the real repository I ran only `git log`, `show`, `rev-parse`, `merge-base --is-ancestor` and `ls-tree`, and read `runner.log`. Scratch files are in `/tmp/claude-501/c05s07-check-scratch`.

**Recomputed and correct:**
- **Hashes:** all 19 sha256 values, via `git -C <repo> show <c>:<path> | shasum -a 256`.
- **Blobs:** all four (`48334ab…`, `c84528c…`, at `dde1634` and in the control copy).
- **Commit ids and subjects:**
  - `cba8a18` and `dad4d48`: subjects exact.
  - `442e3d0`: subject prefix right; date 06:57:51-06:00 is 12:57:51Z. Its body says "cycle 3, session 47". It is the only commit that adds or touches `render02_values_0_2.py`, on any branch.
  - `a6f6d64…`: full id right.
  - `candidate/values-0.3-f1` and `origin/candidate/values-0.3-f1` are both `a6f6d64`; `origin/dev/tbs-stabilization-cycle-05` is `2fa5041`.
- **Ancestors:** `cba8a18`, `1837fa6` and `b0d4cd6` are each ancestors of `origin/dev/tbs-stabilization-cycle-05`.
- **Runner log:** the line 22 quotation is exact. Line 28, "[2026-11-06T10:55:08Z] pushed: session 6: … = 2fa5041480 (verified)", supports the 10:55:08Z claims.
- **13:04:01Z:** the window starts at 06:28:01Z (log line 2), and the independent_review phase starts at 0.55 × 12 h in `orchestrator/config.cycle05.json`.
- **Taskbook:** §14 begins at line 969 and its ten fields are lines 989–998. Line 17 is "Reported Final Commit: `dde1634`". Lines 247–258 hold the reported shares.
- **Commits of the reconciliation report:** `dad4d48` is its only commit (HEAD and `--all`).
- **Line citations:** every one in the three maps lands on the stated content.
- **Commands:** all 15 quoted commands are the exact text at the cited lines.
- **Re-check of runner finding F2:** of the 14 code hashes in `sigkill.json`, 13 equal `1837fa6`'s and all 14 equal `b0d4cd6`'s.

## Findings

**A1 (medium)** — `reports/TOKEN_LEDGER_AUDIT.md` lines 225–238, Field 6.
- The table leaves out the one committed historical input, `orchestrator/token_ledger/ledger.jsonl`, which is the "Ledger (reported)" side.
- Evidence: `research/experiments/session_usage.py` lines 31–32 set `LEDGER` and `SESSIONS = orchestrator/state/sessions` (git-ignored). `exp_0050_reconcile.py` line 44 imports it, and `build()` calls `session_usage.build()`.
- Line 237 ("The historical inputs, the 48-hour run's transcripts, are not in the repository") reads as if the transcripts were the only historical input.
- sha256 at `2fa5041` of what is missing:
  - `ledger.jsonl`: `65d8c133adad92dc0794881b2ab9136924c51475c8892d6f81c64d744e4421ca` (last changed `6b8690e`, before `dde1634`)
  - `exp_0050_reconcile.py`: `da6b69aa…6470`
  - `session_usage.py`: `2c9bbb63…f280`
  - `call_costs.py`: `516ac8dc…d9a5`; it changed in `b0d4cd6`, after EXP-0050 ran.
  - `cost_state_audit.json`: `5bc0f379…0cd9`
- Fix: add these rows, and say that the git-ignored session records are not in the repository either.

**A2 (medium)** — `reports/RUNNER_RECOVERY_AUDIT.md` lines 242–243 and 252.
- `tests/test_agent.py` is listed as a test of the repair, but it is runner v1's own test.
- Evidence: `git rev-parse dde1634:tests/test_agent.py 85dbf86:tests/test_agent.py 2fa5041:tests/test_agent.py` gives `19a7b26c9171ae0e16877e6b2d2ad61653ca7db7` all three times. `git log 2fa5041 -- tests/test_agent.py` lists only `309ee8c` and `e92365f`.
- At `85dbf86`, `agent.py` is v1 (`c84528c…`), and that commit's subject says the 1,385-test baseline passes. So v1 passes this test, which contradicts §1's R4 row (line 24, "Test that v1 fails").
- The addendum carries this forward without a caveat. It is consistent with runner finding F6 (R4's reattach has no test).
- Fix: state that R4 has no unit test and rests on the SIGKILL exercise, which is U3 UNKNOWN inside a runner session.

**A3 (low)** — Field 10 rows: TOKEN line 202, RUNNER line 214, VALUES line 211.
- Field 10 is marked as given, but the cited session 3 sentence ("This addendum is committed and pushed … at the end of session 3") was written before the fact.
- VALUES' session 4 addendum (lines 180–190) has no commit or push statement at all.
- The reconciliation addendum checks exactly this kind of sentence for its own report.
- Evidence: `git log` on each report gives `13062db` and `dad4d48`. `runner.log` line 19: "[2026-11-06T07:45:34Z] pushed: session 3: … = 13062db947 (verified)". Line 22 covers `dad4d48`.
- Fix: add these two checks.

**A4 (low)** — TOKEN line 187. "Three it gives only in part" contradicts the table, where two fields are "in part" and one is "missing". Fix: reword to say so.

**A5 (low)** — TOKEN lines 195 and 205–207, Field 3.
- The map says "no commit", but lines 133 and 147 give `cba8a18`.
- "The defect" names only v1's `agent.py`. Root causes 2 and 4 are in v1's `runner.py`: the ledger is written only after the session (control copy lines 379–390), and the budget check reads the ledger (lines 213–214 and 292). That file's blob is `48334ab…`.
- v1's `ledger.py` is also involved (blob `73d50e2a4247bf6e530a06d1d4be0d908583aba3`, the same in the control copy).
- Fix: cite lines 133 and 147, and add both blobs.

**A6 (low)** — TOKEN line 208. "The fix. `cba8a18`" is unqualified, while lines 154–167 say the review is FAIL and F4 is unfixed. Fix: "repair commit (review FAIL; F4 open, PENDING the founder)".

**A7 (low)** — TOKEN line 199, Field 7. The map omits §1's empirical check (lines 28–33) and its session 3 correction (lines 171–178, finding F8). The RUNNER map does include its corrections under Field 7. Fix: add them.

**A8 (low)** — RUNNER lines 207 and 216–225, Field 3.
- `cba8a18`, whose subject says it repaired R1–R5, E6, E7 and E9, is never named in this report or its addendum.
- The blob check covers `runner.py` and `agent.py` only, although row R2 cites v1's `gitops.py`. `git ls-tree` shows all 9 control files equal `dde1634`'s, including `gitops.py` at `43545e038a5e515c4425ec5fda24dfedd16d560a`.
- Fix: add `cba8a18` (it is an ancestor of the dev ref) and the `gitops.py` blob. Optionally add that `sigkill.json`'s code equals `b0d4cd6`'s, 14 of 14.

**A9 (low)** — RUNNER lines 227–243 and 248–257.
- EXP-0051 part E is not mentioned. It is in record lines 153–159: `exp_0051_launch_env.py`, plus the `git ls-remote` and `git push --dry-run` it reports.
- Field 6 hashes `e2e_smoke_2.json` but not `e2e_smoke.json`. That is the file line 120 names, which the addendum itself calls "its result (line 120)".
- Missing hashes: `e2e_smoke.json` `2c9f2cc54e957982975e6ae09eff0752267f7cdf39e9763258b1cbe657086eec`, `launch_env.json` `641014d8…3b76`, `all_sessions.json` `b30a866b…2406`.
- Fix: add them, or say why they are left out.

**A10 (low)** — VALUES lines 220–232, Field 5.
- The record names three scripts it ran without giving a command line, and the addendum does not say so. The RUNNER addendum does say so for its smoke test.
  - the driver `exp_0049_values03.py` with `--check` (record lines 19–21); it produced `results.json`, which Field 6 hashes
  - `EXP-0049/probe_0_2.py` (line 43)
  - `EXP-0049/make_f1_inputs.py`, with its `cmp` (lines 54–56)
- Fix: add a bullet saying so.

**A11 (low)** — TOKEN lines 188–189, RUNNER 200–201, VALUES 195–196.
- The claim that session 7 printed every commit and hash cites `research/experiments/C05/session07/README.md`.
- That file is untracked (`??` in git status) and not in the clean copy, so I could not check it: UNKNOWN.
- Fix: put it in the checker's copy, or cite its sha256.

**A12 (low)** — TOKEN lines 225–226 and RUNNER lines 245–246.
- `git diff --stat` compares the working tree with the index, not with `2fa5041`.
- The session's git status lists none of these paths, so the substance holds. I did not re-run it, because the brief doesn't allow that command.
- Fix: name `git diff --stat HEAD -- <paths>` and its empty output.

**A13 (low)** — reconciliation report, line 142.
- "All ten fields are present" is true. But by the other addenda's standard, §5's field 6 is "in part": it gives only 16-hex-digit prefixes and no hash for the other cited files.
- The prefixes are correct: `c882263ace3a06fb1d33e90dff83f43fd6e21cfc96034dad7c33e845be54577d` at `13062db`, and `bfb53c403708b7769db6cf88f29b22dd3ed984465e7178dc02e6954f9eb5d745` at `dad4d48`.
- Fix: say so and give the full values.

**A14 (low)** — reconciliation report, line 148. "This addendum is committed and pushed … at the end of session 7" states a future event as fact; §5 had added "not yet verified". Fix: "is to be … (not verified when this was written)".

**A15 (low)** — VALUES lines 196–198. The remote-tracking ref only shows what the last fetch or push saw. Unlike the TOKEN and RUNNER addenda, there is no note that no `git ls-remote` was run. Fix: add that caveat.

**A16 (low)** — TOKEN line 238. "Lines 51 to 54": the Files paragraph of the EXP-0050 record runs to line 57. Fix: "lines 51 to 57".

## Verdicts

1. **Field maps: FAIL.** Every cited place is right and no field is missing. But some fields marked as given are not complete (A3, A8), there is a miscount (A4), and there are omissions (A5, A7, A13). All are low.
2. **Facts in the completions: PASS.** All ids, hashes, dates, ancestor statements and the log quotation are correct. Only A11 and A12 could not be re-run within the brief.
3. **Quoted commands: PASS.** All 15 are exact, and no full command line is missing. Script runs that have no command line go unmentioned (A9, A10).
4. **Unsupported claims: FAIL.** Two medium findings (A1, A2), and low ones A6, A14, A15.

Finished at 2026-11-06T11:22Z (last `date -u` read 11:20:59Z).
