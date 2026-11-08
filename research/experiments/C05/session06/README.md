# Cycle 05, runner session 6: commands and outputs

Run `run-28617b6b`, session 6, 2026-11-06. First `date -u`: 09:54:32Z; the session's limit is
11:24:26Z. Phase: stabilization_work (until 13:04:01Z). Work: objective 4's preregistration
proposal, the handoff's open item 1. Nothing here is approved, frozen, registered or run. No model
call was made for the benchmark, and no benchmark data was read or written. The only extra context
was one Agent-tool checker (§3).

## 1. What was written

| File | What |
|---|---|
| `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` | The preregistration proposal of taskbook §11, PROPOSED and PENDING the founder. It covers the arms A to D with the C/D identity rule; H1 (C against B), H2 (C against A) and H3 (D against C) with their decision rules; the primary outcome (Task Completion Accuracy, uses not mentions) and the eleven metrics of taskbook lines 824 to 834; the task rules against a ceiling; the sample-size reasoning (40 tasks); a pilot on development tasks; the randomization and the seed; the analysis; the infrastructure's hashes; what must exist before a run; risks; 19 decisions for the founder; and an appendix mapping each requirement of taskbook §11 to its section |
| `research/experiments/C05/session06/sample_size.py` | Stdlib only; reads committed records only. It prints the SDs of the first run's per-task differences, the sample-size tables (a normal approximation with a t correction; equivalence by two one-sided tests), and the design's call counts |
| `research/experiments/C05/session06/sample_size.out` | Its output |

## 2. Commands and outputs

| When (UTC) | Command | Result |
|---|---|---|
| about 09:56 | `shasum -a 256` of the four infrastructure files; `git log -1` | identical to `research/experiments/C05/session05/final_hashes.txt` (09:36:48Z); HEAD `352760bb2a499ed3ca5afdae4363a972ee351a8a` |
| 09:59:36 | `python3 -I -B research/experiments/C05/session06/sample_size.py` (first version) | did not finish within the 120 s foreground limit and was moved to the background. Stopped with TaskStop and no output kept. The cause was the t quantile, recomputed by bisection over a 2,000-step integral for every candidate n |
| 10:02:17 to 10:02:18 | the same, after memoising the t quantile, cutting the integral to 400 steps and starting each search at the normal-approximation n | exit 0, output `sample_size.out`. Spot checks against the usual values: 34 tasks for a difference of 0.10 at SD 0.20, one-sided 0.025, power 0.80; 36 for equivalence within ±0.10 at SD 0.20, power 0.80 |
| about 10:06 | a check of the repeats behind the SD anchors (`python3 -I -B -c ...` over EXP-0034's `by_task`) | `EXP-0034 by_task rows: {2: 144}`; EXP-0044's `analysis_plan.md` line 82: "2 repeats per held-out task, arm and receiver" |
| about 10:06 | `ls tbs/model_elicitor.py`; its first line | exists; "Model-backed Concept Elicitation (candidate, opt-in)." |

What `sample_size.out` §1 shows (historical records, read only):

- SDs of per-task differences between arms that carry different values: 0.198 to 0.294.
- 3L2 against 3L: 0.207.
- Arms at the ceiling (3 against 2): 0.000 to 0.073.

The proposal's §5.2 takes 0.20 as its design point. The tables and powers it quotes are copied from
`sample_size.out` §2a to §2e.

## 3. Fresh-context check

- **The brief** is `research/review/c05/session06-prereg-check/BRIEF.md`. It was hashed at
  10:08:55Z, with the three files it covers, before the checker started (`brief_hashes.txt` in that
  folder).
- **The clean copy:** `git archive` of `352760b` plus the three files as hashed, in a new temporary
  directory. The brief was pasted into the checker's first message verbatim, since the clean copy
  does not hold it.
- **Its instructions:** edit nothing, start no subagents, report by 10:45Z.
- **Launch:** shortly after 10:08:55Z, as a general-purpose Agent-tool subagent.

## 4. Early checks on the working tree (while the checker ran)

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 10:12:31 to 10:17:30 | `python3 -m gates check` | `gates_check_early.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1555 tests in 298.483s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` |
| 10:12:32 | `python3 -B research/experiments/C05/session03/pyc_and_shadow_check.py` | `pyc_and_shadow_check.txt` | no shadowing name at the root; 318 `.pyc` files checked, 0 that Python would load with code that differs from the source. The same 3 stale caches as in sessions 4 and 5 are listed; Python recompiles them rather than loading them |

No code under `tests/`, `tbs/`, `gates/` or `research/benchmarks/` was changed in this session, so the
suite is session 5's (1,555 tests).

## 5. Changes made from the session's own re-read (before the checker reported)

The working tree was edited after the hashed version (10:08:55Z); the checker reads the clean copy,
so its quotes refer to the hashed text.

- **H3's outcomes could overlap.** A 95% interval above 0 and a 90% interval inside ±0.10 can hold
  together. Both are now reported ("D better, by less than 0.10").
- **Sender failures pushed H3 toward "equivalent".** A task with no valid SFS scores 0 in both C and
  D, which adds a difference of 0 that says nothing about format. H3 now leaves such tasks out and
  reports how many. Above 10% of the tasks, H3 is "not decided: data quality". H1 and H2 still
  count them, with C at 0.
- **B's word limit had no value for a task without a valid SFS.** Every selector now runs before
  any summarizer, and such a task takes the median of C's word counts over the other tasks.
- **The seed's form.** §7 now states the harness's `_SEED` pattern: 1 to 64 characters from
  `A-Z a-z 0-9 . _ -` (`vnext_harness.py` lines 58 and 143).
- **Missing facts and the stand-in.** The hashed text gave the interactive stand-in "the gold answers
  for missing facts" without saying where those answers live. §5.1 now defines a missing fact (one
  that no permitted document states, the sender answers included), and the **answer key** of the
  answers the sender gives when asked. The key is in no arm's message or context; only the stand-in
  holds it. Unsupported Inference counts a value taken from the stand-in's answer as supported.
- **Smaller wording fixes.** Critical Fact Coverage is labelled for B, C and D, since A carries every
  stated fact by construction. Cycle 1's paired-handoff domains are excluded too (E44:121-123).

## 6. The first check's report and the answers

- **Its report.** It came at about 10:21:43Z: 795,460 ms, 41 tool uses, 172,253 tokens (Agent-tool
  figures). The reply is saved verbatim as `research/review/c05/session06-prereg-check/FINDINGS.md`;
  the only change is `&gt;` restored to `>`.
- **What it confirmed.**
  - Every hash, taskbook line and E44 line it checked.
  - Byte-identical output from rerunning `sample_size.py`.
  - The Williams balance at 40 tasks.
  - It computed the exact noncentral-t power: the approximation is optimistic by at most 0.004.
- **Its answers.** Q1 accuracy FAIL (minor); Q2 coverage PASS; Q3 statistics FAIL; Q4 design
  validity FAIL; Q5 governance PASS; Q6 internal consistency FAIL.
- **Its findings.** 23 in all, none high: ten medium (P1 to P10), three low to medium (P11 to P13)
  and ten low (P14 to P23).
- **Found by both.** P6 and P7 were found by the session's own re-read (§5) and by the checker.
- **The answers** are below. The document was rewritten in one pass at about 10:28Z to 10:31Z,
  because many answers touch the same sections. Every answer is a change to the text. Two code
  defects in the harness are recorded for a later session, not fixed here (P1, P16).

| Finding | Severity | Answer |
|---|---|---|
| P1 the intent is unchecked text from the selector, at the head of A, C and D | medium | **Accepted.** The intent is now the task's frozen intent (§3). `assemble` must take it and refuse an SFS whose intent differs; that harness change is in §10 item 3, and no run may start before it. A's fidelity is 1 only once that rule holds (§4.3). A code defect in `vnext_harness.assemble`, recorded for a later session |
| P2 C against B does not isolate selection | medium | **Accepted.** §1 now calls C against B a test of the pipeline as a whole. Arm C\* (gold facts, same renderer) is recommended as the selection-only contrast (§1, §3, §11, §12) |
| P3 H1's "length not matched" shields C | medium | **Fixed.** It applies only when both accuracy conditions hold; otherwise "not supported", with any mismatch noted |
| P4 token conditions diluted by shared prompt parts | medium | **Fixed.** H1's and H2's length conditions use the message's words (`measure`), before any call. Provider prompt tokens are reported, and the pilot reports the C/B word ratio |
| P5 sender failures handled unequally | medium | **Fixed in part.** There is one retry rule (2 retries) for both senders, and B's limit for a task without an SFS is the median of C's word counts (§5's change). The selector's repair turn stays: it is part of method C, and B has no machine check to repair against. That is stated in §3 |
| P6 zero-scored sender failures push H3 toward equivalence | medium | **Fixed** (also found in §5). H3 uses only tasks with a valid SFS, with a 10% data-quality limit |
| P7 H3's outcomes overlap | medium | **Fixed** (also found in §5). A direction and equivalence can both hold, and are then both reported |
| P8 the design-point SD is the smallest anchor | medium | **Fixed.** The design point is now SD 0.25. The median of the 14 rows is 0.2524 (`sample_size.out` §1, added). The proposal is 60 tasks, with power 0.864 for H1 at SD 0.25 (§2f, added). R = 3 is not relied on |
| P9 three departures from the companion proposal | medium | **Recorded** in §3, §4.1, §11 and §12 item 10. Critical Fact Coverage is now the primary sender-side measure, reported first but not deciding. The absence of concept-graph expansion, and elicitation held fixed, are listed for the founder |
| P10 "Coverage Verification" checks no coverage | medium | **Fixed.** Renamed "Verification", with what it does and does not check. C3 is stated as not tested, and a coverage-checked arm is a founder decision |
| P11 the pilot calibrates on B; prompt freezing unstated | low-medium | **Fixed.** Prompts are frozen before the pilot; any revision applies to selector and summarizer alike, is recorded, and is frozen again before confirmatory authoring (§5.3). The ladder's bias is in §11 |
| P12 gaps in the ceiling guard | low-medium | **Fixed.** H1's guard is B ≥ 0.95, checked first. H2 and H3 have no guard, and report the means beside the result |
| P13 the missing-data rule is anti-conservative for H2 | low-medium | **Fixed.** H2 needs the exclusion analysis to agree. The 10% limit is per arm and receiver, over receiver runs, with sender failures counted apart |
| P14 amendments close too late | low | **Fixed.** They close at the first confirmatory sender output. All sender calls and identity checks finish before any receiver call |
| P15 bootstrap against t | low | **Fixed.** t intervals decide, the bootstrap is reported, and a disagreement is marked "method-sensitive". The exact-power note is in §5.2 |
| P16 the `assign` example fails | low | **Fixed in the document** (`t01 ... t60`). The harness docstring's own example (`vnext_harness.py` line 33) is a code defect, listed in §10 item 6 for a later session |
| P17 p = 0.72 attributed loosely | low | **Fixed.** It is now EXP-0019's sender-side result: 32.50 against 32.83 carried values, H-0007 (`research/hypotheses/H-0001-tbs-handoffs.md` line 19, EXP-0019's record line 92, both read by this session) |
| P18 "on the same tasks" | low | **Fixed.** 7 tasks for full context and arm 3S, 8 for the digest and 3S2 (E44:814-819) |
| P19 §12 is missing choices | low | **Fixed.** §12 now has 20 items, including every choice the finding lists |
| P20 line 814; no output budget | low | **Fixed.** The appendix row is added, and §3 defines the output limit (set before the pilot, a founder decision) |
| P21 the alternatives lose the 5-arm balance | low | **Fixed.** Each alternative states its Williams rows: 52 is a multiple of 4 only; Bonferroni gives 64 or 70 |
| P22 wording errors | low | **Fixed.** §12 item 14 now quotes proposal §4.1 and §6 and says how the module is narrower; item 16 lists what Cf includes and what it misses; the status block takes "no pilot" from line 856 and D-07 |
| P23 Critical Fact Coverage measured differently by arm | low | **Fixed.** The labeller's figure is used for every arm, with the SFS figure beside it as a cross-check. The gold-structure risk is in §11 |

- **One change was not asked for.** With 60 tasks, the domain rule is now at least 12 families of
  at most 5 tasks each. The first text had 8 families of at most 5 tasks each, which allowed only
  40 tasks.
- **`sample_size.py`** gained the median SD, the 52- and 60-task power rows and the revised call
  counts. It was rerun at 10:26:59Z and again at 10:27:13Z, both with exit 0. The first output is
  kept as `sample_size_v1.out`, whose hash is the one the checker received (`4f612aa7...`), and
  `diff` shows that only lines were added.

## 7. Checks on the revised tree, and the second check

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 10:31:29 to 10:36:28 | `python3 -m gates check` | `gates_check.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1555 tests in 299.133s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` |

From about 10:31:46Z, while the unit tests ran, markdown files in this folder and in `reports/` were
edited. No code was touched, and the gates list the file scans before the unit tests. The runner
gates the final tree again after the session.

**The second check.**
- **Its inputs:** the revised proposal, the first check's findings, the two diffs
  (`research/review/c05/session06-prereg-fixcheck/prereg_fixes.diff`, `sample_size_fixes.diff`),
  and both outputs of `sample_size.py`.
- **The brief** is `research/review/c05/session06-prereg-fixcheck/BRIEF.md`, hashed at 10:31:17Z with
  all its inputs (`fixcheck_brief_hashes.txt`).
- **The clean copy:** `git archive` of `352760b` plus those files.
- **It was launched** at about 10:31:30Z, with a deadline of 10:56Z.
- **Its report.** It came at about 10:39:14Z: 512,015 ms, 19 tool uses, 125,422 tokens (Agent-tool
  figures). The reply is saved verbatim as
  `research/review/c05/session06-prereg-fixcheck/FINDINGS.md`.
- **What it confirmed.**
  - All nine input hashes.
  - Byte-identical output from rerunning `sample_size.py`.
  - Every new number, citation and quotation.
  - Its own exact powers: 51 tasks give 0.7999 and 52 give 0.8078; at 60 tasks, H1 0.8616. The
    approximation is optimistic by at most 0.0034.
- **Its verdicts.** Of P1 to P23, 20 fixed, 3 in part (P4, P11, P20), none unfixed. Check 1 FAIL
  (minor); check 2, new errors in the fixes, PASS; check 3, new design problems, FAIL; check 4
  consistency, FAIL (minor).
- **Its new findings.** R1 to R13: two medium (R1, R2), one low to medium (R4), ten low.

## 8. The second check's answers

The answers were applied from about 10:41Z to 10:44Z.

| Finding | Severity | Answer |
|---|---|---|
| R1 the ceiling-first rule hides a clear C loss; H2 has no verdict when H1 fails | medium | **Fixed.** H1 now has a "C worse" outcome (the 95% interval below 0), checked before the ceiling guard. If H1 is not supported, H2 is "not tested", and d(C, A) is reported as an estimate only |
| R2 a B that writes short blocks "supported" | medium | **Fixed.** B gets a target of about N words with a 0.9N to 1.1N band and one more prompt. The pilot's calibration rule adds a C to B word ratio of at most 1.10. The power figures are stated to assume the length condition holds |
| R3 who writes the SFS intent | low | **Fixed.** The sender driver writes the frozen intent into the SFS; the model's own line is recorded and discarded |
| R4 no route for defects after amendments close | low-medium | **Fixed.** A failed identity or intent check stops the run before any receiver call. The stored sender outputs are assembled again after a reviewed fix, with no new sender calls. Later defects become dated deviations, with both analyses reported, and they cite the registered hash |
| R5 §5.3 contradicts itself; no parity in prompt revisions | low | **Fixed.** Revisions are allowed only for listed defect kinds, made alike to both senders' prompts where the defect is shared, and never tuned on accuracy. The calibration rule "never uses the accuracy of C, C\* or D" |
| R6 the interactive condition's order is unbalanced | low | **Fixed.** It gets its own seeded 4-arm assignment from the same seed, balanced at 60 tasks, with its hash registered (§6.1, §7) |
| R7 the README pointer could not be checked | low, UNKNOWN | **Noted.** This README is committed with the session. The handoff asks the review phase to include it, hashed, in any check of the proposal |
| R8 "token conditions"; token density | low | **Fixed.** Renamed "length conditions". The message's own token count (prompt tokens less one fixed call with an empty message) and the C to B token ratio are reported beside the words |
| R9 §12 misses the new rules | low | **Fixed.** Items 5, 6, 8 and 9 now list the receiver retries, H2's sensitivity rule, the model re-run rule, the sender order, B's band, the intent rule, C\*'s statements and the interactive assignment |
| R10 C against C\* is not selection alone either | low | **Fixed in the text.** C\*'s statements are the gold's own, checked in the gold review, and missing facts carry no answers. §1 and §11 now say "selection, nearly alone": wording and length still differ |
| R11 two sections labelled "2f"; stale ±0.05 reasoning | low | **Fixed.** The script labels 52 tasks §2f and 60 tasks §2g, and adds ±0.05 at 60 tasks: 0.972 at SD 0.10, 0.638 at 0.15, 0.209 at 0.20 |
| R12 H3's power once failed tasks are dropped | low | **Fixed.** The script adds §2h: at 54 tasks, ±0.10 has power 0.794 at SD 0.25 and 0.955 at SD 0.20. §4.2 says H3 measures format on tasks where selection succeeded |
| R13 sender calls not counterbalanced | low | **Fixed.** The senders run task by task in the seeded task order, selector then summarizer; summarizers for tasks without an SFS run last |

- **The script rerun.** `sample_size.py` was rerun at 10:41:44Z, with exit 0. The previous output is
  kept as `sample_size_v2.out`, the one the second checker received. `diff` shows a single changed
  line, the 60-task heading moving from 2f to 2g; every other change is an added line.
- **No check of these answers.** They have had no third check. The review phase's independent review
  is the next check of this document.

## 9. Final checks

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 10:44:13 to 10:49:14 | `python3 -m gates check` | `gates_check_final.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1555 tests in 300.320s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` |
| 10:46:12 | `python3 -B research/experiments/C05/session03/pyc_and_shadow_check.py` | `pyc_and_shadow_check_final.txt` | no shadowing name at the root; 318 `.pyc` files checked, 0 that Python would load with code that differs from the source |
| 10:46:12 | `shasum -a 256` of the session's final files | `final_hashes.txt` | the proposal, the script, its three outputs and the two checkers' replies |

- **Edits while the gates ran.** Two wording edits to the proposal (arm C\*'s description in §3,
  "nearest to selection alone"), and markdown edits to this record and to `reports/`. The gates list
  the file scans before the unit tests. The runner gates the final tree again.
- **The proposal's hash** in `final_hashes.txt` is of its final text.
- **The handoffs.** `orchestrator/state/handoff.md` and `handoff.json` (a TBS packet; `python3 -B -m tbs
  verify`: `ok sha256:4378309d19c03f98 status=ready`) were written at about 10:46Z, and rebuilt at
  10:49:42Z after the finish time was corrected to about 10:50Z.
- **The commit title** is in `orchestrator/state/commit_message.txt`.

## Note, 2026-11-06 (added by runner session 8; the text above is unchanged)

The independent review of the preregistration (`research/review/c05/proposals/REVIEW.md`, F1, low)
found that §1 and §2 above still describe the first version, without a marker:
- line 13 gives "40 tasks" and "19 decisions for the founder";
- line 33 says the proposal's §5.2 "takes 0.20 as its design point".

The final document uses SD 0.25, 60 tasks and 20 decisions. The change is recorded in §6 (P8 and
P19) and §8 of this record. §1 and §2 stay as written. This note is at the end of the file, not
below §2, so that the line numbers other records cite stay valid.
