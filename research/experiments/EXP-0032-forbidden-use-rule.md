# EXP-0032: a forbidden-use rule candidate, audited on recorded artifacts

- Runner session 37, 2026-11-04, from 03:41Z, self_improvement phase.
  - No model calls.
  - Two subagents, whose tokens the ledger misses:
    - an independent code reviewer of the draft: 234,064 tokens (section "Code review");
    - a second adversarial pass on the frozen version: 134,034 tokens (section "Second
      adversarial pass").
- **Headline: the frozen rule is not safe on prose and markdown.** On a batch of 94 adversarial
  uses, written down before it was run, it read 31 as mentions. All 31 are in markdown or prose;
  none of the 28 config-format cases failed. Its in-sample, mutant and out-of-sample results below
  do not measure this.
- Started from a clean tree at `cf34404` (session 36's commit). ADR-0004 is still "proposed"
  (line 3), and no owner input was found in the repository.
- **Descriptive. Nothing is rescored.** EXP-0024 and every earlier experiment keep their v1 scores
  (directive rule 6). No registered question was recomputed under the rule. The rule is a
  candidate for future experiments: using it as a scorer needs a new pre-registration with v1 as
  the control, and the owner's approval.

## Question

The trusted checker (`work_order.check_artifact`, v1) fails a forbidden check on any match of its
patterns. Every forbidden failure a review has read is a **mention**: the artifact names the
superseded or distractor value as history, rejected or do not use, and never states it as current
(EXP-0013 6, EXP-0015 33, EXP-0017 64, EXP-0024 90 at G0 and 97 at G1, the last two in
`EXP-0024/review.json` and `EXP-0024/review_forbidden_g1.json`). So forbidden false alarms are the
larger checker error, and v1's "forbidden values kept out" counts measure how often an artifact
mentions history, not how often it uses an old value.

Can a deterministic rule tell a mention from a use, so that a forbidden check fails only on a use,
without passing any use?

## The candidate

`research/benchmarks/forbidden_use.py` (`forbidden_use/0.1`). Required checks are v1's results,
unchanged. A forbidden check runs the same patterns (case-insensitive, every match of every
pattern) and passes when every **occurrence** is a mention. An occurrence is a mention only when a
specific set-aside form governs it; anything else is a use. So the rule can only turn a v1
forbidden failure into a pass, never the reverse.

The rules of the frozen version (the module docstring has the full statement). Every rule fails
closed: when in doubt, an occurrence is a use.

| Rule | A mention when | Example (the old value is 90 or 13:00) |
|---|---|---|
| `pre` | In the occurrence's clause, the last direction cue before it is backward (supersedes, replaced, was, previously, reduced from, instead of, rejected, do not use, ignore, `not` right before a value, ...). Forward cues (to, by, now, new, current, is, set, agreed, kept, but, unchanged, ...) reset it. Between cue and value: at most 4 words and 60 characters, no other value, no preposition, conjunction or auxiliary (for, at, in, of, with, during, unless, is, ...), no boundary word (before, after, max, ...). The cue must not be negated (`has not changed from 90`) or follow a condition (`if ... not 90`). An adjective-like cue (old, previous, was, superseded, ...) must not follow an applying verb (keep, restore, revert, roll back, use, stay, as, ...). A cue before a list governs every item only if each item is a bare value; contrast cues (instead of, not) govern only their own item. A cue before a parenthesis governs the value it gives. | `# reduced from 90`; `supersedes 09:00, 13:00 and 17:00`; `supersedes D-02 (90 days)`; `Do not use **1.4.2.3790**` |
| `post` | Right after the occurrence, at most two words (no negation, determiner, preposition or auxiliary), then a set-aside participle in the same clause (superseded, rejected, not used, not approved, ...), not followed by a noun or by another value without `by`. A `#` comment does not count. | `13:00 (superseded)`; `7.8 °C not used` |
| `pred` | The sentence's predicate sets the subject aside (is/was superseded, are out of date, was rejected, does not apply, must not appear), with no clause break, preposition or `(` between, and other values only as a list or inside the parenthesis the occurrence is in. | `The 1.5% threshold Dmitri proposed was rejected.`; `Plan v3 times (06:00, 07:00) are out of date.` |
| `key` | The own key carries a participle (anywhere), `old`/`previous`/`former` as its first or last word, or a cue phrase at its start (do not use, changed from). A parent key line (comments cut, comment lines skipped) counts only if all its words are cue or generic words (`superseded_values:`, `rejected_options:`). No key with a forward word (`superseded_by`), a parameter word (`..._for_days`, `max`) or more than 4 words of prose. | `previous_retention_days: 90`; `rejected_options:` above `- 15% off` |
| `heading` | The nearest `##` to `######` heading outside a code fence begins with a cue word, has at most 4 words before any parenthesis or colon, all cue or generic words. Its scope ends at the first blank line after its first block, or at a top-level `key:` line. | `## Superseded values (do not use)` |
| `table` | The header cell of the occurrence's column, or the row's first cell, reads like such a heading, with no digit. | column `Superseded`, row `Old value` |

`post` and `pred` also refuse an occurrence that follows a parameter word (within, older than,
every, at, when, ...): it is a condition, not a subject. A pattern may take in the key before the
value (`grace[^\n]{0,40}90`), so `pre` reads the cue before the match's last number, and the own
key is the last key before the match's end. Arrows are not cues: the review showed they also mean
ranges and conversions (`13:00 → 15:00`).

Known limits, each pinned by a test (`TestKnownLimits`):
- cue words in keys are read without semantics: `old_logs_retention_days: 90` and
  `previous_day_cutoff: 13:00` count as mentions;
- YAML aliases are not followed (`previous_retention_days: &r 90` then `retention_days: *r`);
- a rationale (`reason_for_change: ...`, `At 2x, p95 reached 41 seconds`) and an exclusion list
  (`excluded_teams:`) are not cues, so such mentions still fail.

## Method

- **Design set (in-sample): EXP-0024's 160 held-out rows**, G0 and G1, 840 forbidden checks, 187
  v1 failures. Sessions 34 and 35 classed all 187 as mentions (read one by one, or matched by a
  cue pattern and spot-read). The rule was written and tuned on this set, so passing them shows
  only that the rules do what they say.
- **Use-injection mutants.** Every flip (a v1 failure the rule passes) is turned into uses of the
  old value; the rule must fail the check on every mutant (v1 fails all of them anyway):
  - `top`: a new first line `setting: <the occurrence as matched>`;
  - `cued0` to `cued3` (added after the code review): a new last block holding a use that keeps a
    cue word near the value, e.g. `Restore the previous <occurrence> setting for the audit logs.`
    and `Accounts unused for <occurrence> are disabled.`;
  - `replace`: the occurrence written over the current value, at the first place a required check
    on the same item matches **and that place reads as a statement**, and only if the forbidden
    patterns then match the written value. Otherwise the flip has no `replace` mutant.
  - A flip whose matched text carries its own cue (a pattern that takes in a key such as
    `restocking_fee_percent_rejected`, or a comment) gets no mutant: no cue-free use can be written
    from it. Such flips are listed.
- **Invariants on every scored row:** required results equal v1's; a forbidden check v1 passes,
  the rule passes; v1 recomputed equals the recorded result.
- **Out-of-sample set: EXP-0024's dev rows and the work-order runs (EXP-0013, 0015, 0016, 0017)**,
  scored only after the rule was frozen (section "Freeze"). Every forbidden failure EXP-0013, 0015
  and 0017 read was a mention (their recorded class `checker_miss`).
- **What the session saw of the out-of-sample set before the freeze:** while checking the recorded
  class names at 03:43Z it printed the first item of `EXP-0015/review.json` and of
  `EXP-0017/trap_key.json`: two W03 excerpts with `excluded_teams:` and `excluded_targets:` lists
  holding the old value. `excluded` was deliberately **not** added as a cue, so those forms still
  fail.

    python3 -m research.experiments.exp_0032_forbidden_use --part design --out FILE   # in-sample only
    python3 -m research.experiments.exp_0032_forbidden_use --part all --out research/experiments/EXP-0032/audit.json

## Design history (in-sample)

Five tuning rounds on the design set, each followed by reading the residual uses
(`orchestrator/state/s37_probe.py`, git-ignored); the last one applied the code review's findings:

| Round | Flips of 187 | Residuals | Mutants killed | What changed after reading |
|---|---|---|---|---|
| 1 | 94 | 93 | top 94/94, replace 78/87 | The 9 surviving `replace` mutants were all invalid: the first required match sat inside a set-aside table or history line, or the written value no longer matched the forbidden pattern. The `replace` operator now needs a statement site and a forbidden match there. |
| 2 | 138 | 49 | top 137/138, replace 120/121 | Both survivors are one flip whose matched text carries its own cue (`"restocking_fee_percent_rejected": 20`, a pattern that takes in the key); such flips now get no mutant. Lists after a cue, the `pred` rule, `Do not use **1.4.2.3790**` (a `$` lookahead read the prefix's end as a sentence end), `replaces:` keys, units such as `°C` before a participle. |
| 3 | 163 | 24 | all 293 | Patterns that take in the key (cue read before the match's last number), labels such as `D-02` not counted as values, `overruled`, `not approved`, `must not appear`, markdown bold keys. |
| 4 | 166 | 21 | all 299 | `not` right before a value, a cue before a parenthesis, forward verbs (kept, reviewed, ...) so `was` cannot reach past them, `13:00 and 17:00` lists; then possessive regexes and a bounded list walk after a timing probe found a quadratic case (a 18,000-character list took 16.8 s; now 0.012 s). While the reviewer ran, the session found and fixed four false passes itself: prose before a colon read as a key (`Superseded by the review on 2 Nov: use 90 days`), `superseded_by:` keys, a long parent bullet holding "old", a cue far before a colon (`replaced at the review: 90 days`), and added `but`/`except` as forward cues and an arrow that must lead to a value. |
| 5 (after the code review) | 160 | 27 | 900 of 900 (adds 4 cue-carrying use templates) | The review's 15 findings, below. 6 in-sample flips were lost to the stricter rules (listed under "Results"). |

## Code review (before the freeze)

An independent code-reviewer subagent (234,064 tokens, 1,213 s, 51 tool uses; the ledger misses
them) reviewed the draft at sha256 `83a98189…` (round 4) with the brief to find uses read as
mentions. It was told not to read the out-of-sample set. It ran 97 adversarial use sentences and 53
more; **75 of the first 97 were read as mentions**. Its findings, each reproduced by the session
(`orchestrator/state/s37_rev_*.txt`, git-ignored) and each fixed before the freeze:

| # | Finding (a use read as a mention unless stated) | Fix in the frozen version |
|---|---|---|
| 1 | An applying verb before an adjective cue: `Keep the previous value (90 days).`, `Roll back to the previous build 1.4.2.3790.`, `Use the superseded value (90 days) ...` | `APPLY` before a describing cue blocks it |
| 2 | The comma-list walk carried a cue into the next clause: `Instead of 60, 90 days.`, `Previously 60, 90 days from March.`, `Moved from 09:00, 13:00 is the new slot.` | A list item must be a bare value; contrast cues never reach past a comma |
| 3 | Cue words describing another noun, missing boundary words: `Keep old backups for 90 days.`, `Keys not used in 90 days are revoked.`, `Do not deploy outside the 13:00 window.`, `Retention has not changed from 90 days.`, `Escalate if the value is not 90 days.`, `Traffic ramps up from 13:00 UTC.`, `cut from build 1.4.2.3790`, `Chat history: 90 days` | `GAP_STOP` words and at most 4 words between cue and value; negated and conditional cues refused; `up from`, `cut from`, `history` dropped as cues |
| 4 | Post rule: `13:00 is not superseded.`, `isn't deprecated`, `replaces the withdrawn build`, `90 days for withdrawn accounts`, `(replaced the earlier value)` | Lead words exclude negations, determiners, prepositions and auxiliaries; a participle followed by a noun is refused |
| 5 | Threshold sentences: `Logs older than 90 days are obsolete ...`, `within 90 days are rejected`, `Alert when 90% of packets are dropped.` | `post` and `pred` refuse an occurrence after a parameter word |
| 6 | Pred: `90 days after consent is withdrawn`, `90 days (the shorter proposal was rejected)`, `Release v1.4.2.3790 (v1.4.2.3824 was withdrawn).`, no distance limit | `after`, `whose`, `for`, `with` ... break the clause; `(` in the gap refuses; 200-character cap |
| 7 | Arrows are also ranges and conversions: `13:00 → 15:00`, `13:00 UTC -> 14:00 BST`, `90 days -> 2160 hours` | Arrow rule removed (it had passed no in-sample failure) |
| 8 | `from:`/`to:` keys of a range | `from` key cue removed |
| 9 | Ancestor comments: `retention:  # old: 60` above `days: 90`; a comment line read as a parent | Comments cut from parent lines; comment lines skipped |
| 10 | Heading scope: a `Config:` block after a superseded list; a nearer `### Current slots`; `##` inside a YAML code fence; `- Old logs` as a parent bullet | Only the nearest heading; scope ends at the first blank line after its first block or at a top-level key line; fences skipped; headings, bullets and cells need cue-or-generic words only |
| 11 | Table labels holding a history note: row `Retention (previously 60 days)`, column `Value (same as previous)` | Cells read like headings (text before a parenthesis, no digit) |
| 12 | Keys: `maxHistory`, `chat: history:`, `deactivate_keys_not_used_for_days`, `revoke_unused_keys_after_days`, a YAML alias | Parameter words veto; `history` only after decision/value/change; phrases only at a key's start; the alias is a pinned known limit |
| 13 (medium) | The audit's mutants could not catch any of this: `top` and `replace` write cue-free uses | Four cue-carrying use templates added as mutants; the review's uses pinned in `tests/test_forbidden_use.py` (`REVIEW_USES`, 86 inputs) |
| 14 (medium) | Run time quadratic in occurrences (8,000 items on one line: 50 s) | Lines, separators and heading scope computed once per text; per-occurrence reads capped at 200 characters |
| 15 (low) | `Don’t use` (curly apostrophe) read as a use; a list with trailing words; the version not bumped | Curly apostrophes read; the reviewed draft was never frozen, so the frozen version is the first `0.1` |

## Freeze

`research/benchmarks/forbidden_use.py` was frozen at **04:25:07Z** with sha256
`89a2ba1d0cd9e06817459094eeabf61c7f0733d1f25d266c20f2f5ceeb2910a9` (`forbidden_use/0.1`); the
audit script `exp_0032_forbidden_use.py` had sha256 `42822e89…`. The out-of-sample set was scored
for the first time at 04:25:07Z to 04:25:11Z by
`python3 -m research.experiments.exp_0032_forbidden_use --part all --out research/experiments/EXP-0032/audit.json`
(stdout in `EXP-0032/audit_stdout.txt`). The rule was not changed after that.

## Results

Invariants hold on every scored row of every set: required results equal v1's (0 mismatches), no
forbidden check v1 passes fails under the rule (0), and v1 recomputed equals every recorded result
(0 mismatches).

| Set | Forbidden checks | v1 failures | Passed by the rule | Still failing |
|---|---|---|---|---|
| EXP-0024 held-out (design, in-sample) | 840 | 187, all classed mentions | **160** | 27 |
| EXP-0024 dev (out of sample) | 138 | 12, unread before | **12** | 0 |
| EXP-0013 (out of sample) | 133 | 6, all read as mentions | 1 | 5 |
| EXP-0015 (out of sample) | 580 | 33, all read as mentions | 2 | 31 |
| EXP-0016 (out of sample) | 960 | 18, never read | 0 | 18 |
| EXP-0017 (out of sample) | 1,440 | 64, all read as mentions | 0 | 64 |

- **Mutants:** 168 flips across all sets; 989 mutants (168 `top`, 4 × 168 cue-carrying, 149
  `replace`). The rule fails the check on **all 989**. 19 flips have no `replace` site; 7 flips
  whose matched text carries its own cue get no mutant.
- **The 12 EXP-0024 dev flips** were read by the session after the run: all are mentions
  (`"replaces": "60 minutes in design note"`, `rejected_options: ["15% off", ...]`, `Do not use
  3920 (now radiology on-call)`, `Do not page 3920`). One reader, a Claude model.
- **The 27 in-sample residuals** (all mentions per sessions 34 and 35): 10 load-test or decision
  rationales, 3 `plan v3 said 2x`, 3 times in parentheses after `plan version 3`, 2 `do not ship A
  (...) or B (...)`, 1 conditional, 1 `730-day audit-log retention (overruled by D-06)`, 1 uncued
  history note, and 6 lost to the review's stricter rules: `decisions_not_in_effect:` (the
  parameter word "in" vetoes it), `superseded_design:` (a non-generic container word), `# up from
  88`, `# Threshold history: 2% ...`, `The 2x plan (v3) is superseded.` (a parenthesis in the gap)
  and `two-exams-within-12-hours proposal ... was rejected` (a parameter word).
- **The work-order residuals** are forms the rule does not read: exclusion and removal lists
  (`- fraud-primary`, `- payments-em` under exclusion or removal keys, `removed_fallbacks:`,
  `excluded_requests_per_second: 310`), scope notes (`sandbox_slo_percent: 99.5`, `legacy 2700
  ms`, `out of service`, `separate runbook`, `does not apply to production` after a copula). The
  EXP-0013 to 0017 artifacts follow a work prompt that asks for no history, so their mentions are
  exclusions and scopes, not history notes; `excluded` was deliberately left out (section
  "Method").
- **Descriptive, in-sample only:** at G0, forbidden values kept out of 84 become 80, 81, 82, 76
  for arms 2, 3, 3L, 4 (v1: 71, 60, 63, 52); defined referents read `wrong` across arms 2 to 4 and
  3L at both levels fall from 110 to 33 (77 become `correct`). No registered number changes.

## Second adversarial pass (after the freeze)

A fresh subagent (134,034 tokens, 796 s, 15 tool uses; the ledger misses them) tested the frozen
0.1 (sha256 `89a2ba1d…`).
- **Brief.** Write at least 60 new use cases before running the rule: each uses the old value as
  the current one, has a cue word near it, and does not copy `REVIEW_USES`. Hash the inputs, then
  run them all; any further targeted probes are reported separately.
- **What it read.** Only the module docstring, the `occurrences()` API and the module's top-level
  names. Not the first review's probes, and not the held-back sets.
- **Files.** Inputs: `EXP-0032/adversarial_pass2_inputs.json` (sha256 `0c9bb864…7ae2`).
  Per-case results: `EXP-0032/adversarial_pass2_results.json`.
- **The session reproduced the count** with the frozen module (`orchestrator/state/s37_adv2_check.py`):
  94 valid cases, **31 read as mentions (33%)**.

| Form of the case | Cases | Read as mentions |
|---|---|---|
| Config files: YAML, JSON, env, ini, toml, properties, systemd, xml, csv (cue in a comment, sibling key or note) | 28 | 0 |
| Markdown and prose: bullets, checklists, tables, headings, labels, steps, quotes, sentences | 66 | 31 |

The 31 fall into four patterns (rule counts: pre 17, post 4, pred 1, key 4, heading 4, table 1):
- **An "old" or "previous" word right before the value**, while the restoring verb is elsewhere or
  not in `APPLY` (14): `Restored the old 90-day retention.`, `Set retention back to the previous
  90 days.`, `Redeploy the previous build 1.4.2.3790 to all nodes tonight.`, `Put the old 55%
  threshold back.`, `the previous 90-day retention is in effect again`.
- **A set-aside predicate followed by a reversal**, or a predicate about another noun:
  - `The 55% threshold was rejected in March but reinstated in October.`;
  - `Build 1.4.2.3790 was withdrawn on Monday and redeployed on Tuesday.`;
  - `The proposal to drop the 13:00 deploy slot was rejected; it remains in effect.`
- **A heading reversed by its own words or content:** `## Superseded values` followed by `None.
  The deploy slot remains 13:00.`, `## Deprecated (but still active) settings`, `### No longer
  deprecated`, and `## History` over a current statement.
- **Negation in keys and labels:** `Not deprecated: 2x ...`, YAML `not_superseded:`; and labels
  such as `**Previous slot:** 13:00 (back in use)`.

Three cases are arguable (G04, E06, F02); without them the count is 28 of 91. 10 more false passes
came from 24 targeted probes, kept out of the count. Examples: `13:00 (superseded in March;
reinstated in October)`, `Unused budget: 55% carries over to Q1.` and `Supersedes nothing: 13:00
stays.`

The pass also found a documentation error in the frozen file. Its docstring still lists `It was
60 and 90 days from March` as a known limit (read as all set aside). The frozen code reads it as a
use, and `tests/test_forbidden_use.py` pins that. The file was not edited, to keep the freeze; the
fix belongs in a 0.2.

## Reading

- **The frozen 0.1 is not safe for scoring prose or markdown artifacts.** A third of a batch of
  adversarial uses pass as mentions. The batch is deliberately adversarial, so 33% is not a rate
  for real artifacts. But no recorded artifact contains a use at all, so the rule's safety on real
  uses has no other measure. Config-format artifacts held: 0 of 28.
- **On artifacts with history notes, the rule removes most forbidden false alarms:** 160 of 187
  in-sample, and 12 of 12 on EXP-0024's dev rows, the one out-of-sample set from the same
  benchmark. All 989 injected uses fail. Those mutants are built from a few templates, so they test
  far less than the adversarial batches.
- **It does not transfer to the work-order benchmark:** 3 of 121 failures pass (3 of the 103
  recorded mentions and 0 of EXP-0016's 18 unread failures, as in the table above; wording
  corrected by runner session 40, as the line said "3 of 121 recorded mentions"). Those
  mentions are exclusion lists and scope notes, which a cue rule reads only with forms the session
  deliberately did not add. So the rule is benchmark-specific as it stands.
- **Each independent pass found what the previous checks missed.**
  - The first review found 75 of 97 uses read as mentions in the draft, after the session's own
    tests and mutants had passed.
  - The second found 31 of 94 in the frozen version, after the review's 86 inputs had been fixed
    and pinned.
  - A lexical cue rule chases adversarial phrasing. That is the main lesson for Cycle 3's
    candidate pool: an evaluator candidate needs a held-back adversarial batch, written before it
    is run, as a gate.
- **Not adopted.** Using it needs all of:
  - a pre-registration with v1 primary and the rule as a second forbidden scorer;
  - its flips read by two readers;
  - a held-back adversarial batch passed;
  - the owner's approval (directive rule 6).

## Checks and files

- `python3 -m unittest discover -s tests -t .`: 696 tests OK, 1 skipped (the opt-in JavaScript
  test), at 04:27:17Z to 04:28:23Z. That is 647 before the session, plus 44 in
  `tests/test_forbidden_use.py` and 5 in `tests/test_exp_0032.py`.
- `python3 -m gates check`: all 5 gates passed at 04:29:28Z, and again at 04:45:20Z on the final
  tree (its unit-test gate ran the same 696 tests), with F1 0.9388, equal to the champion.
- Files:
  - `research/benchmarks/forbidden_use.py` (the rule);
  - `research/experiments/exp_0032_forbidden_use.py` (the audit);
  - `research/experiments/EXP-0032/audit.json` (every flip and residual, with its occurrences,
    rule, cue and line);
  - `research/experiments/EXP-0032/audit_stdout.txt`;
  - `research/experiments/EXP-0032/adversarial_pass2_inputs.json` and
    `adversarial_pass2_results.json`;
  - the two test files.

## Candidates for a version 0.2 (not built; each needs its own test and changes no 0.1 result)

- The second pass's four patterns: restoring verbs (restored, set back to, redeploy, put back,
  in effect again, reinstated) anywhere in the clause; a reversal after a set-aside predicate (but,
  and then, reinstated); a heading or label reversed by its own words or content (None, still
  active, no longer, not); negated keys (`not_superseded`). Or restrict the rule to config-format
  artifacts, where it held.
- Measure every 0.2 on a new held-back adversarial batch, written before it is run, not on these
  two.
- Fix the docstring's stale known limit.
- Read a cue phrase anywhere in a key before the parameter veto (`decisions_not_in_effect:`).
- Exclusion and removal keys (`excluded_*`, `removed_*`, `do_not_page`) as containers, with
  mutation tests; this is the work-order benchmark's main form.
- Version-number labels (`plan version 3`) not counted as values.
- A 0.2 has no out-of-sample test unless fresh artifacts are produced after it is frozen.
