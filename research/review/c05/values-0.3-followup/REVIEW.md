# Review: values 0.3 follow-up (topic `values-0.3-followup`): candidate a6f6d64, report at bf3ad7f

**Verdict: UNKNOWN.** Provenance, the promotion proposal and the tests check out (V1, V4 and V5 PASS), and every
number I recomputed matches. But the report gives no disposition for the pre-launch findings F3 to F5 (V2 FAIL). It also cites the protocol for an
input domain the protocol does not state (V3 UNKNOWN), and some claims could not be reproduced offline (V6
UNKNOWN). No finding is high. The V2 criterion comes from the topic brief, not the taskbook, so I do not count it
as a mandatory requirement. If the caller does count it as one, the verdict is FAIL.

Reviewer: an Agent-tool context that did not write the candidate or the report. Started 2026-11-06T06:59:54Z
(`date -u`). Python 3.14.10, Unicode database 16.0.0.

## Provenance

- Archive: `cd /Users/user/Think_Before_Speak && git archive a6f6d64 | tar -x -C "$TMPDIR/c05rev-values-0.3-followup/tree"`
  (exit 0). A second archive, `tree_full`, was used for the full suite and `gates check`, and the mutants were
  built in `mut_*` copies. All of these are under `$TMPDIR/c05rev-values-0.3-followup/` (`$TMPDIR` = `/tmp/claude-501`).
- Clone: `git clone -q /Users/user/Think_Before_Speak "$TMPDIR/c05rev-values-0.3-followup/clone"` (exit 0). There,
  `git log -1 --format='%H %s' a6f6d64` printed `a6f6d64260ada91a28e9579acdf0ea01d82cff23 EXP-0049: values 0.3, REV-0006 F1
  fixed in isolation (built and frozen, not promoted)`, with parent `85dbf86178a8015739b4e848077566822002009d`. The diff
  from the parent is 15 files, +2937/-2.
- **Blocked action:** the permission system refused `git checkout -q a6f6d64` inside my own clone. I did not
  retry it or route around it. So no git-backed check ran on a checked-out a6f6d64 tree: the full suite ran in
  the archive, and the git-ancestry checks (`pool check`, `review check --git`) could not be reproduced.
- The report under review is `git show bf3ad7f:reports/VALUES_02_SECURITY_REVIEW.md`, saved to
  `$TMPDIR/.../VALUES_02_SECURITY_REVIEW.bf3ad7f.md`. Its sha256 is `2eec899a...3fa3c`, the same as the working-tree file.
  Line numbers below refer to it.
- Input read: `research/review/c05/values-0.3/REVIEW.md`, the pre-launch review. I read no other reviewer folder,
  none of that review's scripts, and not `reports/INDEPENDENT_REVIEW_C05.md`.

## Checks

| id | what | command or file | observed | outcome |
|---|---|---|---|---|
| V1 | candidate refs, not merged, 0.2 unchanged | real repo, read-only: `git for-each-ref`, `git rev-parse`, `git merge-base --is-ancestor`; clone: `git branch -a --contains a6f6d64` | `refs/heads/candidate/values-0.3-f1 a6f6d64` and `refs/remotes/origin/candidate/values-0.3-f1 a6f6d64` (both rev-parse to `a6f6d642...cff23`). is-ancestor of `dev/tbs-stabilization-cycle-05` (bf3ad7f): exit 1; of `origin/dev/...`: exit 1; of `origin/main` (c0982ec): exit 1. There is no local `main` (`fatal: Not a valid object name main`, exit 128). In the clone, only `remotes/origin/candidate/values-0.3-f1` contains a6f6d64. The 0.2 blob is `8c3751ffc4b7de42ddc91311147b25accf524164` at 85dbf86, a6f6d64 and bf3ad7f, and `git diff --stat 85dbf86 a6f6d64 -- tbs/candidates/render02_values_0_2.py` is empty. sha256 in the archive: `03492bb4...71a6`, as recorded. | **PASS** (GitHub's own state was not checked: no network) |
| V2 | F1 to F5 carried over: substance, severity, disposition | `report_text_checks.py` → `report_text_checks.out` (part A); report lines 93-131; pre-launch REVIEW.md lines 20-28 | Severities match (medium, medium, low, low, low at report lines 95-99, against review lines 20, 22, 24, 26 and 28), and none is softened. The substance is the same, with two small differences: the F1 row narrows the finding to clarified questions, dropping "Raw string values and definitions do the same" (§3 and §7 do cover the raw-text limit), and the F2 row turns a scoped search into an absolute statement (F4 below). Dispositions: F1 goes to the founder in §9 item 2 (lines 123-124) and F2 in §9 item 1 (lines 120-122). **F3, F4 and F5 have none.** They appear only in their table rows (lines 97, 98 and 99). F4's overclaim is still in the frozen file (`render02_values_0_3.py:44-46`), and the report does not say so. | **FAIL** (finding F1) |
| V3a | original failing input preserved | `shasum -a 256`; `v6_numbers.out:35`; test at `tests/test_render02_values_0_3.py:136` | `f1_inputs.json` sha256 `5681e70f...408b`, as recorded. It is frozen in `research/frozen.json` and checked by `test_fixture_holds_the_original_inputs_and_0_2_output` (passes). | PASS |
| V3b | pre-fix reproduction exists | `EXP-0049/prefix_repro.txt`; `v6_numbers.py` reruns `exp_0040_rev_repro` on the unchanged 0.2 | The file states the whole output's sha256 as `c67b06347c18fac6...b695`. My rerun's output has the same hash prefix (`c67b06347c18fac6`), and its 4 F1 lines are verbatim in the file (`v6_numbers.out:28-31`). `test_0_2_still_forges_on_the_same_inputs` (`:172`) also passes. The time "before any fix" (04:53:54Z) is self-reported, and the reproduction and the fix are in the same commit, so git cannot show the order. | PASS (output); ordering UNKNOWN |
| V3c | each §5 input class tested | `tests/test_render02_values_0_3.py` (lines cited) | **Newline, CR, CRLF:** `BOUNDARIES` (`:33`), used by `test_every_boundary_inside_a_key` (`:181`), `test_every_boundary_inside_nested_values` (`:191`) and `test_attributes_that_are_not_an_object` (`:208`). **Embedded and repeated separators:** the keys at `:183-184`. **Unusual Unicode line separators** (U+0085, U+2028, U+2029): `BOUNDARIES`, `test_the_three_keys_give_one_marked_line_each` (`:149`) and `test_the_answers_case_gives_one_clarified_line` (`:163`). **Escaped JSON strings:** `test_text_that_already_looks_escaped_round_trips` (`:339`). **Malicious property names:** `test_names_that_mimic_reserved_lines` (`:304`). **Nested structures:** `:191`. **Empty values:** `test_empty_key_and_empty_values` (`:320`). **Long values:** `test_long_values_stay_on_one_line` (`:329`, 100,000 characters). **Round trips:** `assert_lines_decode` (`:85-121`, used by most tests), `test_json_token_escapes_exactly_those_categories` (`:262`) and `test_each_lone_surrogate_round_trips` (`:281`). The round trip is per JSON token, since the values text has no decoder. Raw-text fields are tested only to show they keep 0.2's handling (`:217`). | PASS |
| V3d | valid input domain defined | `render02_values_0_3.py:53-56`; EXP-0049 record `:77-82`; `report_text_checks.out` part C | The domain is stated by the candidate: every string is legal, and `build`/`load` refuse NaN, infinities and lone surrogates. The protocol states no domain for attribute keys or values. §2 (lines 148-158) covers ids, scope paths and versions and never mentions attributes. §9's field table has no `attributes` row. §7.2 (`:685-686`) *rejects* NaN, infinities and lone surrogates. So the report's "the protocol allows every string in keys and values (§2 and §7.2)" (lines 52-53) is not what those sections say. Taskbook §5 asks for the domain to be "defined by the protocol". | **UNKNOWN** (finding F2) |
| V3e | compression remeasured; 22% left unaltered | driver `--check`; `v6_numbers.out:14-21`; EXP-0042 record lines 242-245; `git diff --stat 85dbf86 bf3ad7f -- reports/FINAL_RESEARCH_REPORT.md reports/CYCLE_03.md research/experiments/EXP-0042-values-receivers-preregistration.md` (empty, exit 0); `v3_escape_cost.out` | The character measure was remeasured and reproduces: x0.6844, 185,606 of 271,215 (exact 0.68435). EXP-0040's stored sizes are equal. Token compression was **not** remeasured, and the report says so (lines 77-80). The 22% records (FINAL_RESEARCH_REPORT.md:130, the EXP-0042 table) are unchanged. The remeasured set contains no packet where 0.3 differs from 0.2, so it cannot show what the escapes cost (finding F3). | PASS (characters); tokens not remeasured (stated) |
| V4 | promotion proposal | report lines 115-131; pool entry (archive); `governance/FOUNDER_DECISIONS_C05.md:48-49, :60` at bf3ad7f | The §9 heading says "PENDING the founder; this is not a promotion". It contains "Values 0.2 stays **NOT APPROVED FOR PROMOTION** (D-02)", four decision items, and a blank "Founder decision: ___ Date: ___". The pool status of `render02_values_0_3` is `frozen`, and its `next` says "promotion is a human decision ... never this pool's step". 0.2's pool status is `scored`. The founder file keeps "the promotion of any candidate ... including values 0.2 and any values 0.3" with the human, under "Decisions recorded after this file was written: (none yet)". The candidate is not merged (V1). Separately, the registry does not record D-02 in 0.2's own entry (finding F5). That does not change what the report's proposal says. | **PASS** |
| V5 | new test modules and my own negative control | archive: `python3 -m unittest tests.test_render02_values_0_3 tests.test_exp_0049_values03`; `v5_mutants.py` → `v5_mutants.out` | `Ran 31 tests in 8.237s`, `OK`, exit 0. Three mutants, each in a fresh copy (`mut_*`), all caught by `tests.test_render02_values_0_3`: `drop_Cc` (U+0085 left raw) gives exit 1 with `FAILED (failures=139)`; `low_surrogate_3fe` (wrong low surrogate) gives exit 1 with `failures=67`; `skip_ascii_controls` (U+007F left raw) gives exit 1 with `failures=56`. The pristine file is unchanged (`True`). | **PASS** |
| V6 | each numeric claim of the report | see the claims table below | None found wrong. Most reproduced; 6 not reproduced, or only in part (GitHub state, skipped=1, the 04:53:54Z order, pool and review checks, the Reviewer's time window, 1,486 packets and 8 mutants). | **UNKNOWN** |

### V6: the report's numeric claims

| report line | claim | outcome | evidence |
|---|---|---|---|
| 5, 112 | commit a6f6d642...cff23, "pushed and verified on origin" | commit and local tracking ref reproduced; GitHub not reproduced (no network) | V1 |
| 12 | 0.3 sha256 `c6adec6f...dafed6b` | reproduced | `shasum -a 256` in the archive |
| 13 | 31 new tests | reproduced | `Ran 31 tests`, OK |
| 13, 70 | 1,416 tests OK (skipped=1) | 1,416 OK reproduced; skipped=1 not reproduced | archive (no `.git`): `Ran 1416 tests in 245.222s`, `OK (skipped=3)`, exit 0, 07:02:06Z to 07:06:13Z |
| 26 | reproduced before any fix at 04:53:54Z | output reproduced byte for byte (sha256 prefix); time and order not reproduced | V3b |
| 30-31 | the two quoted `REV-0006/F1` lines | reproduced | `v6_numbers.out:29-30` |
| 42 | the 0.2 defect's source: session 47, 2026-11-04 | reproduced | 0.2's only commit is `442e3d0`, 2026-11-04T06:57:51-06:00, with body "TBS runner: cycle 3, session 47" |
| 41 | `json.dumps(ensure_ascii=False)` escapes C0, not U+0085, U+2028, U+2029 | reproduced | `v6_numbers.out:26` |
| 60-61 | every `str.splitlines` boundary, 10 characters plus CRLF | reproduced | `v6_numbers.out:25` (10 characters); test `:33` |
| 62-63 | Cf characters U+200B, U+FEFF, U+202E, U+2066, U+E0001 | reproduced | `FORMAT_CHARS`, test `:35` (also U+00AD) |
| 63 | 100,000-character values | reproduced | test `:332` |
| 64 | seeded property test over 400 sets | reproduced | all 400 seeds build (`v6_numbers.out:27`) |
| 65-67 | byte identity: 62/62, 24/24, 810 → 750 same and 60 differ, exactly 30 `separator_key` + 30 `separator_json` | reproduced | `v6_numbers.out:2-4`; driver `--check`: `results match`, exit 0 |
| 68-69 | P2: those ingredients fail on 30/30 with 0.2 and 0/30 with 0.3; overall 479/810 and 539/810 | reproduced | `v6_numbers.out:6-11` |
| 70 | `gates check` all 5 pass | reproduced, with a weaker file scope | archive copy, 07:07:05Z to 07:11:03Z: `"passed": true`, all 5 gates passed, exit 0 (`suite_and_gates_summary.out`); see the gates note |
| 71 | `pool check` and `review check --git` clean | not reproduced | archive: `FAIL: 9 candidates, 17 problems`, exit 1 (git-ancestry checks, no `.git`); the checkout that would allow them was refused |
| 71 | `frozen check` (242 entries) | reproduced | `ok: 242 entries, 0 problems`, exit 0 |
| 75-76 | x0.6844, 185,606 of 271,215 | reproduced | `v6_numbers.out:16-21` |
| 77-78 | EXP-0042: x0.7773, x0.7756, x0.8374 / x0.8360 | reproduced as citations (equal to EXP-0042's table, lines 242-245); the measurement was not rerun, as stated | `sed -n '236,250p'` of the EXP-0042 record |
| 79 | byte-identical on all 24 of EXP-0042's packets | reproduced | `v6_numbers.out:3` |
| 85 | Reviewer worked 05:29Z to 05:46Z | not reproduced | the review folder's commit `a302fe6` (2026-11-05T23:51:45-06:00, that is 05:51:45Z) is consistent with it |
| 88 | 1,486 packets; 8 mutants | quoted correctly (pre-launch REVIEW.md lines 5, 16); not reproduced (that review's scripts are outside my brief) | |
| 88 | 237 Cc, Cf, Zl and Zp characters | reproduced | 237, of which 127 are above U+FFFF (`v6_numbers.out:23`) |
| 96 | P1 fails on 60 of 810 (0.2: 0) | reproduced | `v6_numbers.out:6, 9, 13` |
| 99 | 39 code points differ between 3.2.0 and 16.0.0; all 10 boundaries escaped under both | reproduced | `v6_numbers.out:24-25` |
| 8 | "one decision is the founder's (§9)" | wording | §9 lists four items (finding F4) |

Gates note: `python3 -m gates check` ran in the a6f6d64 archive copy `tree_full` and exited 0 with
`"passed": true`. The gates: `evaluator_integrity` "protected files match pin", `no_secrets` "clean", `file_size`
"ok", `unit_tests` "Ran 1416 tests in 238.172s | OK (skipped=3)", and `benchmark_non_regression`
"f1=0.9388 champion=0.9388". The archive has no `.git`, so the `git status` that `gates/__main__.py:26` uses
returned no files. `no_secrets` and `file_size` therefore scanned nothing, which is weaker than the developer's
run on the branch's changed files. The other three gates do not depend on that list.

## Findings

**F1 (low): the report gives no disposition for the pre-launch findings F3, F4 and F5.** The brief (V2) asks
that each finding carry one: fixed, open, or a founder decision. F1 and F2 have one (§9 items 2 and 1). F3, F4
and F5 appear only as table rows (report lines 97, 98 and 99), with nothing saying whether they stay open, are
accepted, or go to the founder. F4's overclaim ("so none can reorder or hide part of a key or value written as
JSON") is still in the frozen candidate (`tbs/candidates/render02_values_0_3.py:44-46`), and the report does not
say so. A smaller point: the F1 row narrows the pre-launch F1 to clarified questions and drops "Raw string values
and definitions do the same". The report's §3 and §7 do carry the raw-text limit. Reproduction:
`report_text_checks.py` (parts A and B) → `report_text_checks.out`. Proposed fix: add a disposition column to
the §6 table, for example "open, documented limit, no code change (candidate frozen)" for F3 and F5, and "open:
docstring overclaims in the frozen file; corrected only in a later version" for F4. Or move them into §9 for the
founder. Add a dated note rather than rewriting history.

**F2 (medium): the report cites the protocol for an input domain it does not define.** Report lines 52-53 say:
"the protocol allows every string in keys and values (`docs/protocol/tbs-0.2.md` §2 and §7.2; `tbs/canonical.py`)".
But §2 (lines 148-158) defines only ids, scope paths and package versions, and does not mention attributes.
§9's field table has no `attributes` row. And §7.2 (lines 685-686) rejects lone surrogates, NaN and infinities,
so not every string is allowed. The candidate's own docstring and EXP-0049 state the domain more carefully: the
protocol "sets no limit", and `build`/`load` refuse those values. But the domain is defined only there, by
inference from the protocol's silence. Taskbook §5 says: "The precise valid input domain must be defined by the
protocol". The report does not flag this gap. Reproduction: `report_text_checks.py` (part C). Proposed fix:
correct the report's sentence (the protocol sets no character limit on attribute keys or values, and §7.2 rejects
NaN, infinities and lone surrogates). Then add a draft protocol paragraph defining the domain, marked PENDING
the owner, since protocol defaults are human decisions (D-06). Attribute keys would be any string without lone
surrogates. Values would be any JSON value without NaN, infinities or lone surrogates. A rendering would have to
keep every character.

**F3 (low): the compression remeasurement cannot show the escape cost.** On EXP-0039's 62 packets (and
EXP-0042's 24), 0.3 is byte-identical to 0.2, so x0.6844 is the same by construction. The record says so (EXP-0049
§5: "no measured packet holds such a character"). The cost where escapes occur is given only per character (6 or
12 characters), never measured. My measurement on EXP-0046's 810 seeded packets: overall 359,000 → 359,300
characters (x1.0008). On the 60 that differ: 25,913 → 26,213 (+300, x1.0116). Reproduction: `v3_escape_cost.py`
→ `v3_escape_cost.out`. Proposed fix: report the character cost on the affected packets next to x0.6844, and keep
saying that tokens were not remeasured.

**F4 (low): wording.** (a) Line 8 says "one decision is the founder's (§9)", but §9 asks the founder four
questions. (b) The F2 row (line 96) says "no registered threshold on P1 exists", but the pre-launch review only
says "I found no registered threshold on P1 (searched `governance/`, `research/hypotheses`, `research/decisions`,
`docs/`)". The report turns a scoped search into an absolute claim. Reproduction: `report_text_checks.py` (part
D). Proposed fix: "the founder decides the four questions in §9" and "the Reviewer found no registered threshold
on P1 (searched ...)".

**F5 (low): the candidate registry does not record D-02 for values 0.2.** On dev (bf3ad7f), values 0.2's entry in
`research/candidates/pool.json` has status `scored` and still holds the Cycle 4 next step "PROPOSED FOR PROMOTION
(owner approval needed; ...)" (bf3ad7f `pool.json:278`). The file contains no "D-02" at all. On a6f6d64, D-02
appears only in 0.3's entry (its `control.note`: "0.2 is not approved for promotion (Cycle 05 taskbook, D-02)"),
not in 0.2's own entry. The report's statement that 0.2 stays not approved is true by
`governance/FOUNDER_DECISIONS_C05.md`. But a reader of the registry on dev sees an open promotion proposal for
0.2 and no record that the founder declined it. Reproduction: `f5_pool_d02.py` → `f5_pool_d02.out` (both
commits). Proposed fix: append, without rewriting the Cycle 4 text (history is immutable), a dated note to 0.2's
entry on dev. It would say the 2026-11-06 founder decision D-02 (`governance/FOUNDER_DECISIONS_C05.md`) means 0.2
is not approved for promotion and the Cycle 4 proposal is superseded, and it would link the original step.

## Commands run (exit codes)

- `date -u` at 06:59:54Z, then at intervals.
- `git archive a6f6d64 | tar -x -C .../tree`: 0. `git clone -q ...`: 0. The same archive into `tree_full`: 0.
- Real repo, read-only: `git for-each-ref`, `git rev-parse`: 0. `git merge-base --is-ancestor a6f6d64 X`: 1 for
  dev, origin/dev and origin/main, 128 for `main` (no such ref). `git rev-parse <c>:tbs/candidates/render02_values_0_2.py`
  for 85dbf86, a6f6d64 and bf3ad7f: 0. `git diff --stat` (0.2 file; EXP-0041, EXP-0042, EXP-0046, REV-0006, gates,
  benchmark data from 85dbf86 to a6f6d64 and from a6f6d64 to bf3ad7f; the 22% reports from 85dbf86 to bf3ad7f):
  all empty, 0. `git log` for the 0.2 file and the review folder: 0. `git show bf3ad7f:...`: 0. `git grep ... bf3ad7f -- governance`: 0.
- Clone: `git checkout -q a6f6d64` was **refused by the permission system** (not run). `git rev-parse`, `git
  merge-base --is-ancestor` (1), `git branch -a --contains a6f6d64`: run.
- Archive: `python3 -m unittest tests.test_render02_values_0_3 tests.test_exp_0049_values03`: 0 (31 OK).
  `python3 -m research.experiments.exp_0049_values03 --check research/experiments/EXP-0049/results.json`:
  `results match`, 0. `python3 -m research.frozen check`: 0. `python3 -m research.pool check`: 1 (17 problems, git
  ancestry). `shasum -a 256` of the 0.2 and 0.3 files, `f1_inputs.json` and `results.json`: all as recorded.
- `tree_full`: `python3 -m unittest discover -s tests -t .`: 0 (`Ran 1416`, `OK (skipped=3)`). `python3 -m gates
  check`: 0 (`"passed": true`, 5 of 5; see the gates note). Summaries: `suite_and_gates_summary.out`.
- My scripts, all exit 0: `v6_numbers.py`, `v5_mutants.py`, `v3_escape_cost.py`, `report_text_checks.py`,
  `f5_pool_d02.py`. Their outputs are the `.out` files in this folder.
- Also, read-only in the real repo: `git cat-file -e bf3ad7f:tbs/candidates/render02_values_0_3.py`: 128 (the
  file is absent on dev). `git grep -c 'D-02' bf3ad7f -- research/candidates/pool.json`: 1 (no match). `git show
  bf3ad7f:research/candidates/pool.json > $TMPDIR/...`: 0.
- The background jobs stayed inside `$TMPDIR/c05rev-values-0.3-followup/`. Nothing was written outside this folder
  and `$TMPDIR`. The runner and `orchestrator/state/` were not touched.
