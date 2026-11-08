# Cycle 05 runner session 8: the review-phase launches (2026-11-06)

Run `run-28617b6b`, session 8. The prompt gave the time as 12:05:15Z and the session's end as
13:35:15Z. The first `date -u` printed 12:05:22Z. Phase at the start: stabilization_work (until
13:04:01Z), then independent_review (until 16:04:01Z).

At the start, `git rev-parse HEAD` printed `1087174e75b08dc759ee4a251197a4d83638cd46` (session 7's
commit). `git status --short` printed only ` M orchestrator/token_ledger/usage-run-28617b6b.jsonl`,
the runner's own ledger.

The handoff left one item for stabilization_work, the review launches: make session 7's draft briefs
final, build one clean copy per Reviewer, and hash each brief before its Reviewer starts. Session 8
did that, then started the four Reviewers at once rather than waiting for 13:04:01Z. Everything
they review is already committed at `1087174`, and nothing this session writes is under review. So
starting early changes nothing they see, and it leaves the later sessions time to answer what they
find.

## 1. Commands and outputs

All times are from `date -u`.

| Time (Z) | Command | Output file | Result |
|---|---|---|---|
| 12:08:15 | `python3 -B research/experiments/C05/session08/brief_paths_check.py` | `brief_paths_check.out` | every path the five briefs name exists, at HEAD or at the commit the brief names (`dde1634`, `13062db`), or on disk for the runner's own state; `missing: 0` |
| 12:09:09 | four times `git archive 1087174e75b08dc759ee4a251197a4d83638cd46 \| tar -x -C /tmp/claude-501/s08rev-<topic>/tree`, then `python3 -B research/experiments/C05/session08/clean_copy_check.py 1087174e... <the four trees>` | `clean_copy_check.out` | `files in tree: 1226`; each tree `MATCH`, with 0 files missing, 0 different and 0 extra |
| about 12:09 | negative control: a fifth extracted copy with `README.md` appended to, `extra.txt` added and `CLAUDE.md` removed, then the same checker | `clean_copy_check_control.out` | `DIFFER`: missing 1 (`CLAUDE.md`), different 1 (`README.md`), extra 1 (`extra.txt`) |
| 12:09:52 | `shasum -a 256` of the five final briefs | `brief_hashes.txt` | five hashes; the file's first line is the time |
| 12:10:33 | `date -u`, run right after the four Agent launches | (none) | the launches came just before this time |

`clean_copy_check.py` compares every file in the copy with the commit's blob, using git's blob hash
of the file's bytes, or of the link target for a symbolic link. It also lists files the commit does
not have.

## 2. The briefs

The briefs were session 7's drafts. Session 8 changed them only as follows; `git diff` against
`1087174` shows every change.

- **Each topic brief** (`integrity`, `proposals`, `vnext-infra`, `p01`): the status line now reads
  FINAL and names the commit under review.
- **The common brief** (`research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md`):
  - its status paragraph;
  - a reading rule in §2. Until its own checks are done, a Reviewer does not read the development
    checks of the work under review (`research/review/c05/session0*`). It never reads the session
    handoffs. Afterwards it may read a development check, to verify a citation of it.
  - a length note at the end of §7: about 25,000 characters, with long outputs in named scratch
    files.

Hashes, at 12:09:52Z (`brief_hashes.txt`):

| Brief | sha256 |
|---|---|
| `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` | `b8b31209178d45f9e065fcfc0d7e71e6f718ea90db8d4aeb80d53193719c1c57` |
| `research/review/c05/integrity/BRIEF.md` | `5cb3a897b24d7d1315dd7cb648091f8bbfa6a684b0ec495809bce3663ca42c2b` |
| `research/review/c05/proposals/BRIEF.md` | `83ced7a683f44b424743b35ae0194b11a36d00ef1b1150667d7f7325757b95f3` |
| `research/review/c05/vnext-infra/BRIEF.md` | `d94a2f73d0d51327be5f13aaf73f36a5a82d03a661220256cdbc0952fb27f36b` |
| `research/review/c05/p01/BRIEF.md` | `e247b9747537df15db6c96d565457456b29a14fce6c983496b71ff6372b5d888` |

## 3. The launches

There were four fresh Agent-tool contexts: general-purpose, on the session's model, started in one
message just before 12:10:15Z. That is the first time a Reviewer printed (`integrity` printed its brief
hashes then); the `date -u` run right after the launches printed 12:10:33Z. Each first message gave:

- the two brief paths in the working tree, with their sha256, and the instruction to check both
  hashes first (the clean copy still holds the DRAFT briefs);
- the commit, `1087174e75b08dc759ee4a251197a4d83638cd46`, to check with read-only git;
- the clean copy, `/tmp/claude-501/s08rev-<topic>/tree`, and how it was made and checked;
- the scratch directory, `/tmp/claude-501/s08rev-<topic>/scratch`;
- the deadline, 13:00Z;
- no subagents, and no reading of the other Reviewers' folders;
- that the final reply is the report, saved verbatim as `research/review/c05/<topic>/REVIEW.md`.

The first messages gave no session's conclusions about the work under review.

## 4. Checks run while the Reviewers worked

These are Developer checks by this session, not reviews.

- **Planted files**, 12:12:59Z: `python3 -B research/experiments/C05/session03/pyc_and_shadow_check.py`
  (`pyc_and_shadow_check.txt`). The results:
  - no root-level name that shadows a standard-library module;
  - 318 `.pyc` files checked, 3 of them stale caches that Python would recompile;
  - 0 caches that Python would load whose code differs from the source.

  These are the same counts as session 7's final run
  (`research/experiments/C05/session07/pyc_and_shadow_check_final.txt`).
- **Every change since the first run's final commit**, 12:13:45Z:
  `python3 -B research/experiments/C05/session08/history_diff.py dde1634 1087174e75b08dc759ee4a251197a4d83638cd46`
  (`history_diff_dde1634_1087174.out`). It is a new read-only script for gate G01, and the final
  report can re-run it on the last commit. For each path that `git diff --name-status --no-renames`
  lists, it gives one class: added, deleted, append-only (the old bytes are a prefix), insert-only
  (difflib finds no removed or replaced line), edited, or binary.
  - 381 paths changed: 371 added, 0 deleted, 0 binary, 0 append-only, 1 insert-only
    (`research/experiments/call_costs.py`) and 9 edited.
  - The 9 edited files:
    - `CLAUDE.md`;
    - `extension/INSTALL.md` (2 lines replaced);
    - `orchestrator/README.md`, `orchestrator/agent.py`, `orchestrator/gitops.py` and
      `orchestrator/runner.py`;
    - `research/candidates/pool.json` (0 lines removed, 3 replaced);
    - `research/experiments/exp_0038_recovery_drill.py`;
    - `tests/test_exp_0044_driver.py`.
  - No file that existed under `reports/` at `dde1634` changed; 7 report files were added. The
    classes say what changed, not whether the change was allowed. Whether `pool.json`'s 3 replaced lines are only the commas
    JSON needs is the `integrity` Reviewer's check I1, and is not judged here.

## 5. The Reviewers' replies

| Topic | Verdict | Findings | Last `date -u` it printed | Agent-tool duration | Tool uses | Tokens (Agent tool) |
|---|---|---|---|---|---|---|
| `p01` | UNKNOWN | F1 medium; F2 to F4 low | 12:24:39Z | 910,861 ms | 71 | 161,847 |
| `proposals` | PASS; G10 PASS | F5 medium; F1 to F4 and F6 to F10 low | 12:25:10Z | 964,751 ms | 54 | 199,257 |
| `vnext-infra` | FAIL | F1, F2 and F6 medium; F3, F4, F5, F7 and F8 low | 12:25:58Z | 1,059,144 ms | 49 | 210,521 |
| `integrity` | PASS | F1 to F9 low | 12:29:26Z | 1,263,575 ms | 100 | 252,894 |

- **When they arrived.** The notifications came in the order of the table. The last, `integrity`,
  came with the result of a command that printed `12:31:46Z`. The durations, tool uses and tokens
  are as the notifications gave them. Whether the token figures include all usage is UNKNOWN.
- **A time not supported.** The `proposals` reply ends "Finished at about 12:35Z". Its last printed
  `date -u` was 12:25:10Z. It ran 964,751 ms from a launch just before 12:10:33Z, so it ended by
  about 12:26:40Z. The "about 12:35Z" is the Reviewer's own estimate, not a printed time. The saved
  report keeps the reply as it was.
- **The `vnext-infra` reply** begins "I have what I need, at 12:26Z. Final reply below." The saved
  report keeps that line.
- **How the replies were saved.**
  - Each reply was written verbatim to `research/review/c05/<topic>/REVIEW.md`.
  - The Agent tool delivers `<`, `>` and `&` escaped as `&lt;`, `&gt;` and `&amp;`. Session 8
    restored them in 2 places in `p01`, 2 in `proposals`, 4 in `vnext-infra` and 4 in `integrity`.
  - `vnext-infra` F8 quotes a literal backslash followed by `u0301`. The Write tool would have
    turned that into the combining character itself, so the file was written with a placeholder,
    which Python then replaced with `chr(92)`.
  - A scan afterwards found no `&lt;`, `&gt;` or `&amp;` left in the four files.
- **Evidence files.** `research/experiments/C05/session08/copy_evidence.py` copied the scratch files
  each Reviewer named, byte for byte, into the topic folder, and printed each file's sha256
  (`evidence_<topic>.txt`):
  - `p01`: 26 files, including `probes/`;
  - `proposals`: 16 files;
  - `vnext-infra`: 16 files;
  - `integrity`: 30 files.

  The six mutated copies of `pool.json` from `integrity` (`mutants/*.json`, about 29 KB each) are
  generated by its `pool_mutants.py`. They were not copied; their sha256 are at the end of
  `evidence_integrity.txt`. As each Reviewer asked, nothing it marked "do not copy" was copied: its
  clones, tree copies and the two 30 MB dumps.

The outcomes and what follows from them are in `reports/INDEPENDENT_REVIEW_C05.md`, in the section
"Review phase: the cycle's own deliverables and P01".

## 6. Gates on the working tree

The gates were run after the four reports and their evidence files were saved, and before any
answer was written. The command was `python3 -B -m gates check`, run in the background. Its output
is in `gates_check.txt`, which holds the start time, the JSON, an exit marker and the end time.

- It ran from 12:35:10Z to 12:40:10Z.
- All 5 gates pass: `evaluator_integrity`, `no_secrets`, `file_size`, `unit_tests` ("Ran 1570 tests
  in 299.568s | | OK (skipped=1)") and `benchmark_non_regression` ("f1=0.9388 champion=0.9388").
- It printed `GATES_EXIT0`.

The answers below change no code and no test, and no test reads the files they change (a Grep of
`tests/` for those file names found none).

A second run on the tree with the answers in place, from 12:48:13Z to 12:53:14Z
(`gates_check_final.txt`, the same command):
- all 5 gates pass;
- "Ran 1570 tests in 299.966s | | OK (skipped=1)";
- "f1=0.9388 champion=0.9388";
- it printed `GATES_EXIT0`.

It ran while the answers check of §8 was reading. Afterwards `git status --short` listed the same 14 changed and 111 new paths as before it.

## 7. Answers to the findings, written by session 8

Each answer is a dated addendum or note, appended after the text it answers. The text above it is
unchanged: `git diff 1087174` over the eight files removes 0 lines (`answers.diff`).

| File | Answers |
|---|---|
| `research/proposals/runner_patches/P01-failed-session-title/README.md` | p01 F1 to F4 and P5e; no revised patch |
| `research/candidates/AUDIT-0002-values-0.2.md` | integrity F1 to F3 |
| `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` | field 9 (PASS); integrity F1, F4 to F9; a new row H15 |
| `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` | proposals F2 to F6 and F9, with new §12 items 21 to 26; the vnext-infra verdict against §3's read-back claim |
| `research/proposals/CONTEXT_SELECTION_VNEXT.md` | proposals F7, F8 and F10, with new §7 items 6 and 7 |
| `research/experiments/C05/session06/README.md` | proposals F1 |

**Facts session 8 checked itself** before writing them, at about 12:42Z and 12:43Z:

- **FINAL lines.** `git show dde1634:reports/FINAL_RESEARCH_REPORT.md` printed lines 243 to 247
  ("no check covers them") and 286 to 288 (2,120,969,836 tokens, "35.3% of the 6B soft ceiling").
- **The ledger audit.** `sed` printed `reports/TOKEN_LEDGER_AUDIT.md` lines 63 and 68 to 70
  (343,337 tokens; the 511,527,025 match).
- **H15's arithmetic.** `python3 -c` printed `2121313173 35.35521955`.
- **Two input hashes.** `git show ... | shasum -a 256` printed `4db6a948...6cc1fa`
  (`FINAL_RESEARCH_REPORT.md` at `dde1634`) and `c45649af...dfdc` (`TOKEN_LEDGER_AUDIT.md` at
  `13062db`).
- **The `INSTALL.md` rewordings.** `git diff -U0 dde1634 1087174 -- extension/INSTALL.md` showed
  both.
- **The bound.** `sed` printed E34:963 with "cost (needs ≤ 0.5 of arm 2) ... 0.5309: fails".
- **The design point.** `sample_size.out` lines 74 to 76 show H2's power at SD 0.25, 0.326.
- **The approximate table.** Lines 314 to 319 of the preregistration hold its cells 51 and 198.
- **The taskbook.** Lines 740 and 762 read as quoted.
- **Session 6's record.** Its lines 13 and 33 hold "40 tasks", "19 decisions for the founder" and
  "takes 0.20 as its design point".
- **The numbering.** The proposal's §7 has 5 items, and the preregistration's §12 has 20.

**Not answered here.** The infrastructure's code findings, `vnext-infra` F1 to F8, change code and
tests and need their own check. They are left to the next session. F2's format choice and F7's
choice are the founder's, as is a revised P01.

## 8. A development check of the answers

- **The check.** One more fresh context (general-purpose, the session's model) was started at about
  12:45:50Z (`date -u` printed 12:45:53Z right after), with a deadline of 13:12Z. It checks the six
  answer files and session 8's two summaries: the new section of `reports/INDEPENDENT_REVIEW_C05.md`
  and session 8's entry in `reports/CYCLE_05_STABILIZATION.md`.
- **Its brief.** `research/review/c05/session08-answers-check/BRIEF.md`. The brief, the diff
  (`answers.diff`, 561 lines, 0 removed) and the eight files were hashed at 12:45:40Z (appended to
  `brief_hashes.txt`).
- **The rule while it ran.** Session 8 did not edit those eight files.

## 9. The check's findings, and the corrections

- **The reply.** It is saved verbatim as `research/review/c05/session08-answers-check/FINDINGS.md`,
  with `&lt;` and `&gt;` restored in 2 places.
  - It ran from 12:45:54Z to 12:56:02Z, by its own `date -u`.
  - The Agent tool reported 667,016 ms, 22 tool uses and 169,679 tokens.
  - It confirmed both input hashes and A3 (append-only: 0 removed lines).
- **What it found.** 17 problems:
  - **K1 (high).** F6 was listed among the C/D identity failures. The review names only F1 and F2.
  - **K4 (high).** The summary said "within 0.004 of every figure quoted". Two quoted powers are
    below the exact values by 0.0041 and 0.0055. The one-sided claim of preregistration §5.2 holds.
  - **K13 (medium).** The preregistration addendum left §3's task-id claim unqualified, though
    vnext-infra F3 contradicts it.
  - **14 low:** K2, K3, K5 to K12 and K14 to K17.
- **The corrections.**
  - All 17 were applied to session 8's own uncommitted text by
    `orchestrator/state/c05/s08/apply_fixes.py` (git-ignored scratch). It made 24 exact
    replacements, each matching exactly once, in the eight files.
  - For K12, session 8 checked P5f itself. `orchestrator/state/c05/handoff_final.md`, the source
    of session 1's handoff (git-ignored, sha256 `1b8b955b...85533`), says at line 88 that
    `da8aa56` and `bf3ad7f` were committed under the default title "verified progress".
  - For K10, session 6's note stays at the end of its file, and now says why: line numbers that
    other records cite stay valid.
  - The check's line numbers refer to the text it checked: `answers.diff`, sha256 `5520b928...`.
- **What is not checked.** The corrections have had no check of their own.

## 10. The end of the session

- **Planted files**, again, at about 13:02Z (`pyc_and_shadow_check_final.txt`): no root-level name
  that shadows a standard-library module; 318 `.pyc` files checked, 3 of them stale; 0 that Python
  would load with code differing from the source. These are the same counts as at 12:12:59Z.
- **Both handoff forms** were rebuilt after the corrections. `python3 -B -m research.experiments.handoff_fresh`
  printed `handoff.json: ok (fresh)` and `handoff.md: ok (fresh)`, and
  `python3 -B -m tbs verify orchestrator/state/handoff.json` printed `ok ... status=ready` (13:01:40Z).
- **The next session** gets the TBS packet (`handoff.json`), since the runner alternates and
  session 8 got the prose form. Its first item: session 8's corrections (K1 to K17) need a check of
  their own, and the infrastructure's findings need fixing.
- **Not done here.**
  - No change to product, harness, gate or test code. The only new scripts are session 8's
    read-only checks in this folder, and the Reviewers' evidence scripts, copied into their
    folders.
  - No fix of `vnext-infra` F1 to F8.
  - No revised P01 patch.
  - No check of the corrections. No benchmark model call, no benchmark data read, no run.

## Note, 2026-11-06 (added by runner session 9; the text above is unchanged)

An independent review of this record and session 8's other records
(`research/review/c05/records-s08/REVIEW.md`, topic `records-s08`, of commit `ec49e32`) found that
the answers table above leaves out P5f in its P01 row (its F6, low). The P01 README's addendum
answers P5f too (its lines 104 to 113), as `reports/INDEPENDENT_REVIEW_C05.md` line 611 says. The
row should read "p01 F1 to F4, P5e and P5f; no revised patch". The same review found one false
statement in AUDIT-0002's addendum (its F1, high), corrected by a dated correction at the end of
`research/candidates/AUDIT-0002-values-0.2.md`, and the other points that session 9's section of
`reports/INDEPENDENT_REVIEW_C05.md` answers.
