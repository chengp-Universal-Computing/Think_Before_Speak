# EXP-0033: the research loop's base (ADR-0005 §2 to §4) and the first reviews of checker v2 0.2

- Runner session 41, Cycle 3 research_planning, 2026-11-04 from 06:52:07Z. Tree clean at `d88f5fd`
  (the runner's Cycle 2 checkpoint, tagged `tbs-cycle-02`). No owner input; ADR-0004 and
  ADR-0005 are still proposed.
- **What this is.** Deterministic infrastructure, built as ADR-0005 §2 to §4 and its Review (items
  2 and 6) specify, and Reviewer subagents: two on one frozen candidate (REV-0001, REV-0002), then
  two on the new validators (a code review and a second pass on its fixes). There are no receiver
  or experiment model calls. The only model use is the Reviewers, reported below with their tokens.

## What was built

| Piece | Files | Check |
|---|---|---|
| Frozen registry (§3) | `research/frozen.json` (`tbs.frozen/0.1`), `research/frozen.py` | `python3 -m research.frozen check`; `tests/test_frozen_registry.py` (13 tests) |
| Review records (§2) | `research/review/BRIEF.md` (`tbs.review-brief/0.1`), `briefs/`, `records/`, `research/review/__init__.py` | `python3 -m research.review check [--git]`; `tests/test_review.py` |
| Candidate pool (§4) | `research/candidates/pool.json` (`tbs.pool/0.1`), `research/pool.py` | `python3 -m research.pool check`; `tests/test_pool.py` |
| Batch scorer (§2, duty 2) | `research/review/batch_score.py` | `tests/test_batch_score.py` (synthetic batches only) |
| Fixes from the validators' code review | the four modules above | `tests/test_loop_validator_review.py` (one regression test per finding) |
| `cross_context_v2` task check (§5) | `research/benchmarks/cross_context_v2.py` | `tests/test_cross_context_v2.py` |
| Drafts for EXP-0034 (not frozen) | `research/experiments/EXP-0034/author_brief_template.md`, `research/experiments/exp_0034_briefs.py` | `tests/test_exp_0034_briefs.py` |
| REV-0001 reproduction | `research/experiments/exp_0033_rev1_repro.py` | `tests/test_exp_0033_rev1_repro.py` |

### The frozen registry

- **42 entries:** the appendix's 17 files, then the Review's additions: the 10 per-task author
  briefs, EXP-0024's 8 stored run files, its 5 analysis and review outputs,
  `tests/test_cross_context.py`, and EXP-0032's held-back batch.
- **Built** by a scratch script (`orchestrator/state/s41_build_frozen.py`, git-ignored). For each
  file it computed the sha256 on the tree at `d88f5fd` (06:53:15Z) and searched the file's
  records for the longest prefix of that hash. Every listed record states the hash. Counted
  from `frozen.json` by the longest prefix per entry: 25 entries with all 64 digits, 2 with 12
  (`work_order.py`, `tests/test_cross_context.py`) and 13 with 8 (`exp_0022.py`, EXP-0024's 6
  recorded run files and 5 analysis and review outputs, and EXP-0032's batch). The committed
  check does not depend on the script: it rehashes every file and searches every cited record.
- **Two entries have no record**, `EXP-0024/runs/dev.json` (`741b727d…`) and
  `runs/digests_dev.json` (`579771cb…`). They are listed at today's hash with a note, as the
  Review said.
- **Product modules stay pinned by behaviour.** The test also checks that
  `research.experiments.exp_0024_packet_fingerprint` prints EXP-0027's six lines (lines 146 to
  151). It printed them at 06:58:22Z.
- **Limit:** an edit of a listed file together with `frozen.json` still passes, until the owner
  pins the registry in the trusted manifest. The test's second copy of the path list makes
  dropping an entry need two edits, not one.

```
$ python3 -m research.frozen check
ok: 42 entries, 0 problems
```

### Review records, and the held-back batch rule

`BRIEF.md` is the template. A filled copy per review goes to `research/review/briefs/`. The
Reviewer's prompt only names that file, so what it read is exactly the committed file, and the
record holds its sha256. The brief states what the Reviewer is given and not given, the two
duties, the finding classes (`false_reading`, `contract`, `robustness`, `miss`, `other`), the
report format, and the lifetime rule: a Reviewer whose report never arrived is `not_reported` and
does not count.

**How a batch is fixed before the run, given that sessions cannot commit** (the question session
39's Review left open). Two tiers:
1. **`committed`**, the only tier that counts toward `batch_passed`. The batch is written in
   session N. The runner commits and pushes it when session N ends. The candidate first runs on it
   in session N+1 or later. The record names the commit; `python3 -m research.review check --git`
   verifies that the commit is an ancestor of `HEAD`, holds the batch at the recorded sha256, and
   was committed before `first_run_at`.
2. **`hash_and_time`**, as EXP-0032 did: recorded, never counted.

Why: within one session, the process that runs the candidate also writes the hashes and the
times, so nothing outside it attests the order. The pushed commit is attested by the remote.

### The candidate pool

Statuses in ADR-0005 §4's order, plus the Review's item 2: a `second_scorer` may go from
`reviewed` to `preregistered`. `promoted` needs three things:
- `batch_passed`, in the committed tier, with its commit verified by git;
- a pre-registration, that is an experiment record (`research/experiments/*.md`) stating the
  candidate's hash (12 or more hex digits);
- an owner approval reference.

These rules are as fixed after the validators' code review, below. Candidates that predate the
pool enter with one `admitted` step whose basis cites the records. An admitted step cannot be
`batch_passed` or `promoted`.

| Candidate | File (sha256) | Control | Admitted as | Basis |
|---|---|---|---|---|
| `checker_v2_0_1` | `checker_v2_0_1.py` (`3a35d375…`) | checker v1 (`work_order.py`) | retired | EXP-0030: 8 defects; replaced by 0.2 |
| `checker_v2_0_2` | `checker_v2.py` (`d07b3355…`) | 0.1, byte-identical | frozen | EXP-0030 line 225; no review of its own |
| `forbidden_use_0_1` | `forbidden_use.py` (`89a2ba1d…`) | checker v1's forbidden checks | rejected | EXP-0032: 31 of 94 on its batch |
| `linker_v1` | `tbs/linker.py` (`6a908ca1…`) | none (noted) | scored | EXP-0024 registration and Q4 |

```
$ python3 -m research.pool check
ok: 4 candidates, 0 problems
```

A pool test also checks that every candidate past `built` is in the frozen registry at the same
hash. After REV-0001 reported, `checker_v2_0_2` moved from `frozen` to `reviewed` (a step at
07:15:39Z citing `REV-0001.json`), and the check still printed `ok: 4 candidates, 0 problems`.

## REV-0001: code review of checker v2 0.2

- **Brief:** `research/review/briefs/REV-0001.md` (sha256 `3a15d7a2…`), filled from `BRIEF.md`. It
  gave the candidate (`d07b3355…`), its docstring as the spec, the modules it imports and v1's task
  files for the check format. It withheld EXP-0030, its audits and flip reviews, the 0.1 code
  review's findings, the tests, and 0.1 itself. Order of interest: `false_reading`, `contract`,
  `robustness`, `miss`.
- **Reproduction.** `python3 -m research.experiments.exp_0033_rev1_repro` runs each finding's
  minimal input through v1 and the frozen 0.2, after checking the hash. The output below is from
  07:15:39Z, after the final report added two F3 cases; it is saved as
  `research/experiments/EXP-0033/rev1_repro.txt`. "reads" means a required check passes:

```
checker_v2 checker_v2/0.2 sha256 d07b335560b2 frozen yes
F1   v1 no    v2 reads units_word   unit field pairs with an unrelated count | unit: days window: TODO max pushes: 3 days
F1   v1 no    v2 reads units_word   JSON lines, null value | st response": null, escalation level: 2 hours } }
F1   v1 no    v2 reads units_word   TOML, TBD value | "seconds" timeout = "TBD" max retries: 5 seconds
F3   v1 no    v2 reads units_word   inline object in a comment | grace period: TODO # e.g. {value: 30 days, "unit": "days"}
F3   v1 no    v2 reads words        underscores joined in a comment | retention: TODO # was retention 90 days
F3   v1 no    v2 reads units_word   past inline object in prose | The old setting was {timeout: 60 seconds, "unit": "seconds"}; the new 
F3   v1 no    v2 reads units_word   YAML block scalar holding a past config | s config, replaced: unit: days max: 30 days max days: TODO
F4   v1 no    v2 reads words        level number read as a duration | reminders: level 2 days: 5
F4   v1 no    v2 reads words        disabled option name | cap 72 hours enabled: false
F5   v1 no    v2 reads units_word   window endpoint read as hours | quiet: 21 hours from quiet: 8 hours to
F6   v1 no    v2 reads units_word   count per counted window | max pushes per 7 calendar: 3 days
F7   v1 no    v2 reads units_word   country code gb read as gigabytes | delivery days: 2 GB delivery days de: 3
F8   v1 no    v2 reads units_word   apostrophe swallows later fields | retry: {retries: 3 seconds, unit: seconds, note: vendor's default,
F9   v1 no    v2 reads units_word   U+2028 inside a quoted string | note: "old config timeout: 60 seconds end"
F9   v1 no    v2 reads units_word   form feed inside a line | intro text timeout: 60 seconds
F10  v1 no    v2 reads units_word   proposed value's qualifier dropped | timeout: 30 seconds
F11  v1 no    v2 reads units_word   singular unit word in a numeric key pairs | digest: unit: minutes hour: 9 minutes
F12  v1 no    v2 no    -            a UTF-8 BOM before the first line
F12  v1 no    v2 reads units_symbol control: the same text without the BOM | threshold: 3% other: x
F12  v1 no    v2 no    -            a no-break space after the colon
F13  v1 no    v2 no    -            CR CR LF line endings
F13  v1 no    v2 reads units_word   control: CR LF line endings | grace: unit: business days days: 7 business days
F14  v1 no    v2 no    -            an INI ; comment
F14  v1 no    v2 reads units_symbol control: a # comment | threshold: 3%
F2   # flag line: v1 g1 flagged with value False, g2 omitted; v2 g1 flagged with value True, g2 fabricated
F2   - flag line: v1 g1 flagged with value False, g2 omitted; v2 g1 flagged with value True, g2 fabricated
F3   defined referent with an example on its flag line: v1 r1 flagged (k1 False); v2 r1 correct (k1 True)
```

- **The Reviewer:** a fresh general-purpose subagent, launched just after 06:57:53Z. It used
  187,650 tokens, 40 tool uses and 1,035 s, and its final reply arrived by 07:15:39Z. The ledger
  misses these tokens. Its report file matched its final reply. The record is
  `research/review/records/REV-0001.json`.

- **Every finding reproduced as reported.** Each false reading is a v2-only reading (v1 does not
  read the input) of a value the text does not state as current. For F12 to F14, v2 misses an
  input that its control variant (no BOM, CRLF, a `#` comment) reads.

| Finding | Class | Severity | What 0.2 does |
|---|---|---|---|
| F1 | false_reading | high | A `unit` field pairs with an unrelated count when the run's real value is not a bare number (`window: TODO`, `null`, `"TBD"`): `max_pushes: 3` reads "3 days". |
| F2 | false_reading | high | `referent_outcomes` deletes flag lines from the body, so a `# UNRESOLVED:` or `- UNRESOLVED:` line no longer ends a run: a flagged gap gets a value, and an unmentioned gap becomes `fabricated`. |
| F3 | false_reading | high | Comments, quoted examples and block scalars are still rendered on lines other than plain number lines (`# e.g. {"value": 30, "unit": "days"}`, `# was retention_90_days`). In `referent_outcomes`, an example on a flag line turns a defined referent from `flagged` into `correct`. |
| F4 | false_reading | medium | The words view joins a level or option number to a unit (`level_2_days: 5` reads "2 days"; `cap_72_hours_enabled: false`). |
| F5 | false_reading | medium | `from`, `to`, `until` turn window endpoints into durations (`quiet_hours_to: 8` reads "8 hours"). |
| F6 | false_reading | medium | A word between a number and the unit defeats the "not after a number" rule (`max_pushes_per_7_calendar_days: 3` reads "3 days"). |
| F7 | false_reading | medium | `gb` is also a country code (`delivery_days_gb: 2` reads "2 GB"). |
| F8 | false_reading | low | An apostrophe in an unquoted inline value swallows later fields, so a two-number object pairs. |
| F9 | false_reading | low | `splitlines()` also splits at U+2028, form feed and others, so text inside one line or one string is rendered. |
| F10 | false_reading | low | Dropping a comment drops a "proposed, not approved" qualifier (arguable: the YAML value itself is 30). |
| F11 | contract | low | A numeric key holding a singular unit word (`hour: 9`) pairs with any unit, against the docstring's pairing rule. |
| F12 | robustness | low | A UTF-8 BOM, or a no-break space after the colon, stops a line from being read. |
| F13 | robustness | low | `\r\r\n` line endings give a blank line after every line, so no run forms. |
| F14 | miss | low | An INI `;` comment stops a line from being read, though the docstring allows "a comment". |

- **Contract (2) held:** "views only add matches". The Reviewer argues it holds by construction,
  since the text itself is always the first view. Its differential run found 0 regressions in
  90,000 check runs: 3,000 random artifacts built from 25 fragments, 15 patterns, each run both as
  a required and as a forbidden check (its scratch `s41_rev1_probe2.py`, seed 41; not rerun by the
  Developer).
- **Robustness held otherwise** on its 33 adversarial inputs: no exception, and nothing over 0.2 s.
- **None is fixed.** 0.2 stays byte-identical. A fix is a new file, 0.3, and it needs a new
  held-back batch (committed tier) before it counts.
- **What it means for §5.** EXP-0030's audit could not find these. It was in-sample, and its
  cross-task test catches only misreadings that happen to hit a foreign pattern. The code review
  found 10 kinds of false reading in 17 minutes. So 0.2 as a second scorer would report flips that
  include false readings, and each flip would have to be read against the exact text. A 0.3 that
  addresses the three root causes would be a better second scorer, if it is frozen, reviewed and
  given a new batch before `cross_context_v2`'s artifacts exist. The Reviewer groups the causes as:
  pairing that counts bare-number lines; rendering of comments, strings and identifiers; and
  unit-word rules that look only at the adjacent word. That is a recommendation for session 42,
  not a decision.

## REV-0002: a held-back batch for checker v2 0.2 (committed tier)

- **Brief:** `research/review/briefs/REV-0002.md` (sha256 `7fa6c72d…`), filled from `BRIEF.md`
  (`8f8e4d57…`), both hashed at 06:57:53Z, just before launch. The brief fixed the item format, the
  minimum size and the **pass rule** before the batch existed. The candidate is "read" when a
  required check passes or a forbidden check fails. A false reading is `states_value` false, v2
  reading and v1 not. A contract violation is v1 reading and v2 not. A fault is an exception or
  over 1 s. The candidate passes only with none of the three.
- **The writer** was a fresh general-purpose subagent, a different one from REV-0001's code
  reviewer. It was told never to run the candidate, v1 or anything importing them, and never to
  search its texts with its patterns. It reports that it ran only its own format check
  (`orchestrator/state/s41_rev2_check.py`: `json` and `re.compile`). It used 147,463 tokens, 16
  tool uses and 912.9 s, and reported at 07:13Z. The ledger misses these tokens.
- **The batch.** `research/review/batches/REV-0002-checker-v2-0.2.json`, hashed at 07:13:46Z with
  sha256 `e8bed8870892109708acb8bd0085d8b15c3ba6ffe7a60555e61b57e1cdd0fb49` (26,684 bytes).
  - It has 60 items: 36 with `states_value` false, 24 true; 58 required checks and 2 forbidden.
  - Its format is valid under `batch_score.format_problems`, and it names the frozen candidate
    hash. At 07:30:29Z, after the scorer's fixes, the same count-only script found the same
    sha256 and 0 format problems under the stricter check.
  - The Developer has not read it. `orchestrator/state/s41_count_batch.py` hashed it and printed
    only counts.
- **Not run in this session.** The runner commits the batch when session 41 ends. A later session
  names that commit in `REV-0002.json` and then runs
  `python3 -m research.review.batch_score research/review/batches/REV-0002-checker-v2-0.2.json --out ...`.
  The scorer (`research/review/batch_score.py`) is committed with the batch, before any run.
- **A flaw in the pass rule, found by the writer.** The rule makes `states_value` false for a past
  value, and that applies to forbidden checks too. But checker v1's forbidden checks, and v2's by
  design (the docstring's `old_threshold_pct: 2` example), are meant to fire on a superseded value
  however it is written. So a forbidden item holding a past value in a key form counts as a false
  reading when v2 does what it was designed to do. The batch has one such item.
  - **The rule is not changed for this batch**, and the outcome is computed by it as fixed.
  - When the result is read, that item is also reported apart.
  - The next filled brief defines `states_value` for forbidden checks as "the text contains the
    superseded value as a value of that quantity".

## A code review of the validators themselves (third Reviewer)

The validators decide what the loop may claim, so a third fresh subagent code-reviewed them,
following the practice of Cycle 2. That review found problems in every session that used it.
- **Brief:** `research/experiments/EXP-0033/validator_review_brief.md` (sha256 `a926875e…`). It
  gave the four modules, their docstrings, ADR-0005 §2 to §4 with the Review's items 2 and 6,
  `BRIEF.md`, REV-0002's pass rule, and the two data files.
  - It withheld the tests and the experiment records.
  - It forbade opening `research/review/batches/`.
  - Launched at 07:10:00Z, on the code at these hashes: `pool.py` `bcdf09e5…`,
    `review/__init__.py` `ac7f834d…`, `frozen.py` `43045f12…`, `batch_score.py` `874e546e…`.
- **The Reviewer:** 141,972 tokens, 32 tool uses, 665 s. The Developer moved its deadline from
  07:55Z to 07:40Z by message, and it replied at about 07:22Z. Its report is
  `research/experiments/EXP-0033/validator_review_report.json`. Its probe scripts are git-ignored
  (`orchestrator/state/s41_rev3_{pool,frozen,batch}.py`).
- **Reproduced before any fix.** The Developer reran the three probe scripts on the unchanged code
  at 07:22:07Z. The pool and registry outputs were byte-identical to the Reviewer's. The batch
  output differed only in one timing (11.54 s against 11.53 s) and a temporary directory name.

| Finding | Severity | Defect | Fix |
|---|---|---|---|
| V1 | high | The pool counted a `committed` batch toward `batch_passed`, and so `promoted`, without ever checking its commit. A made-up commit in a directory that is not a git repository reached `promoted`. | The pool passes a git probe to the review check. `batch_passed` fails without one, and also when the cited record fails the git check. The CLI always runs git. |
| V2 | medium | `preregistered` accepted any file holding the hash, including the pool file and the review record. | It now needs an experiment record, `research/experiments/*.md`, that states the hash. |
| V3 | medium | A batch's outcome was not tied to its result file. | The result file must be inside the repository and use the scorer's schema, with the same batch and candidate hashes and the same outcome. |
| V4 | medium | An exception in the control (v1) excluded the item, so a v2 false reading passed. | A control exception is a fault, so the batch fails closed. |
| V5 | medium | The scorer hashed the file the batch names, but always scored `checker_v2`. | The batch must name `research/benchmarks/checker_v2.py`. |
| V6 | low | The 1 s limit was tested on the rounded time. | The limit uses the unrounded time. |
| V7 | low | The hard stop was an `Exception`, so a candidate's `except Exception` swallowed it. | It is now a `BaseException`. A C-level regex still cannot be interrupted, as the docstring says. |
| V8 | low | An item without an id, or with a list as its id, crashed the scorer. | An id must be a non-empty string. |
| V9 | low | Malformed records, wrong types and non-UTF-8 evidence crashed the pool and review checks. | Each now gives a problem line. |
| V10 | low | `fixed_in` was compared as a raw string, so `./cand.py` and `/etc/hosts` passed. | The path is normalised, must be inside the repository, and must not be the candidate. |
| V11 | low | The independence check was a substring test, so "impartial" passed. | The text must begin with the word "partial". |
| V12 | low | Review records cited by an admitted step were not validated. | They are validated. `admitted` must be a boolean. |
| V13 | low | The control could be the candidate itself. | The control must be another file. |
| V14 | low | `reported_at` could precede `launched_at`, and a step could predate the run or report it rests on. | Both are now checked. |
| V15 | low | Malformed registries crashed `frozen.py`: a list, list paths, non-UTF-8 records, NUL bytes. | Each gives a problem line. Paths are compared resolved, so a second spelling of a path is a duplicate. |

- **Tests.** `tests/test_loop_validator_review.py` holds each finding as a regression test. Its
  first run came after the pool and review fixes, and before the registry and scorer fixes. It
  gave 6 failures and 5 errors: the 5 registry cases, the 5 scorer cases, and V1's pool case,
  whose rule was then tightened. Its pool and review cases were never run on the unfixed code;
  the Reviewer's probes reproduced those findings. After all the fixes, 86 validator tests pass
  (07:24:54Z). The Reviewer's
  probes, rerun on the fixed code, give a problem line for every scenario they had accepted.
  The one "CRASH" left is the probe calling the library loader `review.load` directly on
  non-JSON; the CLI and the pool report that case.
- **The batch scorer changed after the batch was written, and before any run.** REV-0002's batch
  was fixed at 07:13:46Z. The scorer's fixes (V4 to V8) came after that time. They implement
  REV-0002's pass rule more faithfully (an exception is a fault; over 1 s is a fault) and do not
  change the rule. The Developer has not read the batch, so nothing was tuned to it. The fixed
  scorer is committed with the batch, before its first run. Its sha256 after the fixes is
  `56dbc1bd…`.
- **The fixed validators** were at `pool.py` `4f4bba59…`, `review/__init__.py` `54c47a7a…`,
  `frozen.py` `aacea449…` and `batch_score.py` `56dbc1bd…` when a second pass reviewed them
  (next section).

## The second pass on the validator fixes (fourth Reviewer)

- **Brief:** `research/experiments/EXP-0033/validator_rereview_brief.md` (sha256 `ccc33311…`). It
  gave the first report, the four fixed modules and the same spec. Its task was to check that
  each fix holds and to find what the fixes introduced or left, above all in `batch_score.py`.
  It forbade opening the batch, the tests and the records.
- **The Reviewer:** launched at 07:27:40Z, finished at about 07:36Z; 113,826 tokens, 41 tool
  uses, 544 s. Its report is `research/experiments/EXP-0033/validator_rereview_report.json`.
- **All 15 first-pass fixes hold.** It reran the batch scorer's pass-rule truth table: 16 cases,
  states_value × v1 × v2 × kind, with 0 mismatches.
- **It found 14 residual defects, 4 of them medium.** The Developer reproduced them by rerunning
  its three probe scripts on the unchanged code at 07:36:52Z. The outputs were identical except
  for two timings.

| Finding | Severity | Defect | Fix |
|---|---|---|---|
| W1 | medium | A `SystemExit` or `KeyboardInterrupt` from either checker escaped the scorer, with no fault recorded. | Both checker calls catch `BaseException` (apart from the hard stop) as a fault. |
| W6 | medium | A result whose outcome contradicts its own summary was accepted. | The outcome must follow the summary by the pass rule. |
| W7 | medium | The result's `scored_at` was ignored. | `scored_at` is required, and it must not precede the stated first run. |
| W14 | medium | `--out` was used only after scoring, so a bad path spent the batch's first run with no result, and an existing result was overwritten. | `--out` must not exist and must be in an existing directory, both checked before scoring. |
| W2 | low | Outside the main thread, the scorer's own signal setup was blamed on the candidate. | The alarm is armed only in the main thread, outside the candidate's `try`. |
| W3 | low | A bare `except:` in a candidate swallows the one-shot alarm. | Not fixed; documented. The frozen `checker_v2.py` has no `try` or `except`, and `work_order.py` catches only `re.error`, in validation code. |
| W4 | low | An invalid regex passed the format check, so a defect of the batch would become the candidate's fault. | Every pattern is compiled with `re.I`. |
| W5 | low | A non-JSON batch crashed `main`. | Exit 2. |
| W8 | low | A cited record whose `reviewer` is not an object crashed the pool. | Guarded. |
| W9 | low | A case variant of the candidate (macOS) or a byte-identical copy was accepted as its control. | Checked with `os.path.samefile`, and a control equal to the candidate by hash is rejected. |
| W10 | low | `fixed_in` accepted a case variant of the candidate, or an old file. | A case variant, or a file with the candidate's hash, is rejected. An old file is still accepted: newness cannot be checked without history. |
| W11 | low | The first fix overcorrected: "Independence is partial" was rejected. | The word "partial" may appear anywhere, but not as part of "impartial". |
| W12 | low | Any `.md` at any depth under `research/experiments/` counted as a pre-registration. | Only a top-level `research/experiments/<name>.md`. |
| W13 | low | `frozen.main` and `pool.main` crashed on a JSON list or a non-JSON file. | Exit 1 with a message. |

- **Also fixed:** a checker returning a non-boolean `passed` is now a fault. The Reviewer probed
  this (`'false'` and `None`); before the fix, those failed only by accident.
- **After the fixes,** its probes give the required answer in every case, with no crash. The one
  exception is its own `main` script, which expected an existing result to be overwritten.
  `tests/test_loop_validator_review2.py` holds the cases as regression tests. All 133 validator
  tests passed at 07:38:20Z. The validators are now at `pool.py` `e00f18fb…`,
  `review/__init__.py` `e0c5b647…`, `frozen.py` `3992449d…` and `batch_score.py` `4ca0299c…`.
- **The second-round fixes are unreviewed.** They are small, and each has a regression test. A
  third pass is optional; what matters more is that session 42 runs the scorer exactly as the
  handoff says.
- **`git_probe` on the real repository**, checked by the Developer at 07:26Z. For `d88f5fd` and
  `reports/CYCLE_02.md` it returned an ancestor of `HEAD`, the blob's sha256 (`c651d698…`, equal
  to `git show`'s bytes hashed) and the commit time 00:51:46-06:00, that is 06:51:46Z. For a
  made-up commit `0000000` it returned `(False, None, None)`.
- **Not checked by the Reviewer:** `git_probe` against a real repository, because it was not
  allowed to run git (checked by the Developer, above); the CLI paths; and SIGALRM against a
  C-level regex. It also listed
  `owner_approval` as accepting any non-empty string, which is still the case: an owner approval
  is a reference that only the owner can make real.

## Limits

- **Independence is partial.** Every Reviewer is a fresh subagent of the Developer's model family.
  The records say so (`independence`), and no status here rests on a Reviewer's opinion alone:
  `reviewed` records that a reported review exists, not that the candidate is sound.
- **The registry is a session-level check.** An edit of a listed file together with
  `frozen.json` and the test's path list still passes. Only the owner's pin in the trusted
  manifest closes that (ADR-0005 §3, owner decision 2).
- **The `committed` tier trusts the runner's commit time and git history.** `--git` checks
  ancestry, the blob's hash and the commit time against `first_run_at`. `first_run_at` itself is
  written by the session that runs the candidate.
- **Admitted pool entries rest on Cycle 2's records**, not on the pool's rules. Linker v1 is
  `scored` without a review in the §2 sense, and the pool says so.
- **REV-0002's pass rule has a known flaw** for forbidden items (above). It stays as fixed.

## Next

1. **Run REV-0002's batch** in a later session, once the runner has committed it. Name the commit
   first, then run the scorer and `python3 -m research.review check --git`.
2. **Pre-register `cross_context_v2` (EXP-0034).** Freeze the draft template
   (`EXP-0034/author_brief_template.md`) and the plan in `exp_0034_briefs.py`, with any changes.
   Decide the second scorer in light of REV-0001.
3. **Checker v2 0.3** as a new file, if the pre-registration wants a sound second scorer. It needs
   its own code review and a new batch in the `committed` tier.
4. **The next filled batch brief** defines `states_value` for forbidden checks as "the text
   contains the superseded value as a value of that quantity".

## Tests of the validators

**After the first-round fixes,** the full suite (`python3 -m unittest discover -s tests -t .`)
ran 810 tests, OK (1 skipped), in 66.1 s, and `python3 -m gates check` passed all 5 gates
(07:26:36Z to 07:28:49Z). **On the final code,** after the second-round fixes, it ran 857 tests,
OK (1 skipped), in 66.3 s, and all 5 gates passed again (07:38:51Z to 07:41:05Z). The paragraph
below is the first run, before any code review.

`python3 -m unittest tests.test_batch_score tests.test_review tests.test_pool
tests.test_frozen_registry` ran 48 tests, OK, at 07:06:02Z. Each validator has planted-fault
tests: an edited file, a missing file, a record that does not state the hash, an illegal step, a
skipped batch for a primary candidate, an admitted `promoted`, a review of another hash, a
not-reported review with findings, a fix in place, a batch run before it was fixed, a
`hash_and_time` batch counted as passed, and the `--git` checks (with a stand-in for git).
