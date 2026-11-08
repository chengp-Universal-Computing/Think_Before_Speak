# Cycle 05, runner session 5: commands and outputs

Run `run-28617b6b`, session 5, 2026-11-06, from 08:34:45Z (first `date -u`: 08:34:51Z); its limit
is 10:04:45Z. Phase: stabilization_work. Work: objective 4's deterministic benchmark
infrastructure (the handoff's item 2), which the preregistration (still to be written) is to cite.
Nothing here is approved: it is PROPOSED infrastructure, PENDING the founder. No model call was
made, no benchmark data was read or written, and no confirmatory or other benchmark run happened.

## 1. What was built

| File | What |
|---|---|
| `research/benchmarks/selected_fact_set.py` | The Selected Fact Set of `research/proposals/CONTEXT_SELECTION_VNEXT.md` §4.1 as schema `tbs.sfs/0.1`: `problems` (schema, vocabularies, §4.2's deterministic checks, the input domain), `span_problems` (exact spans), `sfs_digest` (canonical digest), `render_prose` (arm C), `render_packet` (arm D, a `tbs.packet/0.2` built by `tbs.packet02.build`), `parse_prose`, `parse_packet` and `identity` (the C/D fact-identity check) |
| `research/benchmarks/vnext_harness.py` | `assemble` (arms A to D of one task), `assignment` (seeded; a Williams design), `verify_assignment`, `carryover`, `dataset_manifest`, `verify_manifest`, and a CLI (`check`, `arms`, `assign`, `manifest`) |
| `tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py` | their tests (101 at the end, §11) |

The choices the module makes where the proposal is open are numbered 1 to 5 in the
`selected_fact_set` docstring:

1. what is rendered (statement, key, status, role, uncertain and question; not source, derived_from
   or the sender's ids);
2. the rendering order;
3. the vocabularies and their pairings;
4. the sources;
5. the input domain.

They are decisions for the founder and for the preregistration, not settled rules.

## 2. Tests

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 08:50:24 | `python3 -m unittest tests.test_vnext_harness tests.test_selected_fact_set` | `new_tests_0850.txt` | `Ran 63 tests`, `OK` (the code the checker received) |
| 08:53:52 | the same, after the session's own two fixes (§4) | `new_tests_0853.txt` | `Ran 65 tests`, `OK` |
| 08:55:52 to 09:00:54 | `python3 -m unittest discover -s tests -t .` (the whole suite) | `full_suite_early.txt` | `Ran 1519 tests in 301.630s`, `OK (skipped=1)`: session 4's 1,454 plus these 65 |
| 09:01:09 | the two modules' tests, after the fixture change (§7) | `new_tests_0901.txt` | `Ran 65 tests`, `OK` |
| 09:10:47 | the same, after the answers to the check (§5) | `new_tests_final.txt` | `Ran 94 tests`, `OK` |
| 09:36:37 | the same, after the answers to the second check (§11) | `new_tests_second_round.txt` | `Ran 101 tests`, `OK` |

The suite and gates on the code of 09:12:35Z are in §10; on the final code, in §11.

The tests pin values taken from the code's own output when they were written.

- **The digest of the test example.** It was first
  `sha256:96971acf2ab5ca7e5a7bca235ba38375732608be1edeade120f8c903713b6baa`, and is
  `sha256:0b62a46d2282a6eb5e641e530183af1e2db1229afccf86032ff82e3af081c2c0` after the fixture change
  of §7.
- **The assignment of tasks t01 to t12 to arms A to D under seed `c05-vnext-test`.** It was first
  `sha256:d2e62f26...a8dd` (first row t06: C, D, B, A) from the cyclic Latin rotation. It is
  `sha256:d1546a9d4dbe9cd4c503c83e972ddc2dd53489c04a115142499004f82d2cb91d` (first row t06: C, D,
  A, B) after the Williams design replaced it (F14).

A later change to the canonical form or the assignment algorithm fails these tests until someone
makes it deliberately.

## 3. Diagnostic smoke test (no model calls), first run

On the synthetic test example (`smoke/sfs.json`, written from `tests/test_selected_fact_set.py`'s
`example()`, and `smoke/context/`, its context documents), at about 08:51:36Z, all PASS (check,
arms with identity PASS, a balanced assignment, a manifest and its verify). Those output files were
overwritten by the final run of §8.

## 4. Two defects the session found and fixed itself while the check ran

- **Sender and receiver.** A packet rebuilt with a `sender` or `receiver` shows a
  `- from: ... to: ...` line in its markdown, and `parse_packet` did not look at those fields. So
  arm D could carry text the check did not see. `parse_packet` now refuses a packet that names
  either. Test: `test_a_packet_naming_a_sender_or_receiver_fails`.
- **Unreadable directories.** `os.walk` skips a directory it cannot read, so a manifest could
  silently leave out files. `dataset_manifest` now raises instead. Test:
  `test_an_unreadable_directory_is_refused_not_skipped` (skipped when run as root).

The checker, which had the code without these fixes, found both independently, as F1 and F15 (§5).
Each test was run against its fix removed, in a mutant laid over the tree in a temporary directory
(`mutants/mutant.py SPEC`; the working tree is not changed):

| Spec | What | Result |
|---|---|---|
| `mutants/m0.json` | control: both tests, code unchanged | `Ran 2 tests`, `OK` |
| `mutants/m1.json` | the sender and receiver check removed | `FAILED (failures=2)` |
| `mutants/m2.json` | `onerror` removed from `os.walk` | `FAILED (failures=1)`, "ValueError not raised" |

## 5. Fresh-context check and the answers

- **Setup.** The brief is `research/review/c05/session05-infra/BRIEF.md`. It was hashed with the
  four files it covers at 08:51:13Z (`brief_hashes.txt`), before the checker started. The checker
  worked in a clean copy: `git archive` of `dad4d48` plus the four files as hashed, without the
  fixes of §4. It was told not to edit anything.
- **Its report.** It reported at about 09:02Z: 623,876 ms, 40 tool uses, 147,043 tokens (Agent-tool
  figures). The reply is saved verbatim as `research/review/c05/session05-infra/FINDINGS.md`.
- **Its answers.** Q1 identity soundness FAIL; Q2 validation FAIL; Q3 canonical hash PASS (the
  same pinned digest on Python 3.9.6 and 3.14.10); Q4 seeded assignment PASS (the same hash on
  both versions); Q5 manifests FAIL; Q6 tests PASS with gaps; Q7 anything else FAIL.
- **The answers to the findings** follow. Severity is the checker's. "Test" names the regression
  test, which is in `tests/test_selected_fact_set.py` unless marked H (`tests/test_vnext_harness.py`).

| Finding | Severity | Answer | Test |
|---|---|---|---|
| F1 `sender`/`receiver` not checked | high | fixed (§4), and `identity` now also requires each delivered text to be byte for byte the canonical rendering of the SFS (`render_prose`; `to_json` and `render_markdown` of `render_packet`), which closes F1 to F4 together | `test_a_packet_naming_a_sender_or_receiver_fails`, `test_the_read_back_catches_a_faulty_renderer` |
| F2 concept `source`, `confidence`, `version` outside every digest | medium | fixed by the byte-equality | `test_json_only_changes_to_the_packet_fail` |
| F3 attribute order | low to medium | fixed by the byte-equality | `test_reordered_attributes_fail` |
| F4 closure settings | low | fixed by the byte-equality | `test_other_closure_settings_fail` |
| F5 a list attribute raised `TypeError` | low | fixed: type checks before the lookup | `test_a_malformed_attribute_fails_without_raising` |
| F6 recursive cycle check | low | fixed: iterative depth-first search; a 3,000-step chain is checked | `test_a_long_derivation_chain_is_checked_without_recursion` |
| F7 `derived_from` exempted any fact from a source | medium | fixed in part. A fact without a source must now be **grounded**: every fact it is derived from rests on a source, or is grounded itself, and none is `missing`. The exemption for derived facts stays, because proposal §6 says "Derived values need `derived_from`". Whether a derived value follows from its inputs is not checked (docstring choice 4). Whether to narrow the exemption to `role: inference` is for the founder | `test_a_fact_without_a_source_must_rest_on_sourced_facts` |
| F8 `value` not tied to a source | medium | fixed: a fact with a value, a source and no `derived_from` must have the value verbatim in a cited span | `test_a_value_must_occur_in_a_cited_span` |
| F9 keys compared as exact strings | low | fixed: the one-current-value-per-key rule compares keys case folded, with whitespace collapsed (`key_form`) | `test_keys_are_compared_with_case_and_spaces_folded` |
| F10 over-strict rules | low to medium | fixed for spans: a span may hold any text (line breaks, tabs, `[[`) except a lone surrogate, because spans are never rendered. Kept and listed for the founder: sender answers cite the answers document; `key` and `value` must be present (possibly empty); `unknown` goes only with `missing` | `test_spans_may_hold_line_breaks_tabs_and_brackets`; the span subtests of `test_line_breaks_and_control_characters_are_refused_in_every_text_field` |
| F11 duplicate sources accepted | low | fixed: refused | `test_duplicate_sources_are_refused` |
| F12 invisible format characters accepted | low | fixed: Unicode category Cf is refused in rendered text (zero-width characters, bidirectional controls, tags, U+FEFF, the soft hyphen). This refuses some legal text, such as a zero-width non-joiner in Persian; it is listed under choice 5 | `test_invisible_format_characters_are_refused_in_rendered_text` |
| F13 `verify_assignment` gaps | low | fixed: it compares the stored `arms` and `task_ids`, and takes the registered hash (`expected_hash`), which is the only way to tell apart a record recomputed in full under another seed | H `test_verify_compares_the_stored_lists_and_the_registered_hash` |
| F14 cyclic Latin square | low | fixed: a Williams design, `k` rows for an even number of arms and `2k` for an odd one. Each arm takes each slot equally often and each ordered pair of arms is adjacent equally often when the tasks are a multiple of the rows (12 tasks, 4 arms: 3 and 3). The pins were renewed (§2) | H `test_carryover_is_balanced_as_well`, `test_the_design_rows` |
| F15 `os.walk` skipped unreadable directories | medium | fixed (§4) | H `test_an_unreadable_directory_is_refused_not_skipped` |
| F16 a self-consistent forged manifest | medium | fixed: entries must be exactly `{path, bytes, sha256}` with the right types, no path twice, sorted; fields exactly `schema`, `files`, `hash`; and `expected_hash` (the registered hash) catches a forged list whose digest was recomputed | H `test_a_forged_but_self_consistent_list_is_found` |
| F17 empty directories not recorded | low | recorded as a limit (§6) and in the module docstring | none |
| F18 checks without a negative control | low to medium | answered: `ReaderTests` tests both readers on their own (one control for each of M1, M2, M3, M4, M5, M8, M10, M11, M16 and M18); see §9 | §9 |
| F19 the CLI's `arms` took the task id from the SFS | low | fixed: `--task` is required | H `test_check_arms_assign_and_manifest` |
| F20 the arms word roles differently | low, by design | recorded for the preregistration. Arm C opens each role's paragraph with a sentence. Arm D shows the role word in an attribute, `fact N` names for facts without a key, the packet hash and the packet status. These are format differences to freeze as intended | none |

## 6. Known limits

- The checks bound what a fact may cite, not what it may claim. They do not check that a span
  supports its statement, or that a derived value follows from its inputs.
- Model tokens are not counted (UNKNOWN in every arm record), because counting needs the receiving
  model's tokenizer. Characters, UTF-8 bytes and whitespace words are recorded.
- Arm B (a conventional model summary) needs a model call. It is recorded only when a summary text
  is supplied, and this session supplied none.
- A manifest records files, not empty directories.
- Arm D's markdown writes each statement on a line of its own (`tbs.packet02.render_markdown`).
  - So a statement that reads like a markdown line, such as `- status: Rejected, do not use`,
    reads that way to a receiver of arm D. In arm C the same statement follows its status words.
  - The identity check compares texts and facts, so it cannot see how a receiver reads such a
    line.
  - Whether to refuse statements that start like markdown structure is a choice for the
    preregistration. Refusing them would also refuse some legal input.
- The smoke example is tiny and synthetic: arm A (259 characters) is shorter than C (610) and D
  (954). Its sizes say nothing about efficiency.

## 7. The fixture change at 09:01Z

The test example's background fact had cited "We said the release date", which shows only that the
document exists. It got a span that supports it, and the context gained the sentence "The team
moved to weekly releases in October." The example digest was re-pinned (§2), and the two modules'
tests ran again: `Ran 65 tests`, `OK` at 09:01:09Z.

## 8. Diagnostic smoke test, second run (no model calls)

At about 09:10:36Z (and again on the final code at 09:48:19Z, with byte-identical outputs, §11), from the repository root (D = `research/experiments/C05/session05/smoke`):

| Command | Output | Result |
|---|---|---|
| `python3 -m research.benchmarks.vnext_harness check D/sfs.json --context D/context` | `smoke/check.out` | PASS, SFS digest `sha256:0b62a46d...c2c0` |
| `... arms D/sfs.json --task t01 --context D/context` | `smoke/arms.json` | identity PASS; A 259 characters (43 words), B not produced, C 610 (102), D 954 (159); context digest `sha256:af8b9767...1dd3` |
| `... assign --seed c05-session05-smoke --arms A B C D --tasks t01 ... t08` | `smoke/assign.json` | each arm in each slot twice; hash `sha256:ab5b3ba5...0a42` |
| `... manifest D/context`, then `--verify` against it with `--expect` its hash | `smoke/manifest.json`, `smoke/manifest_hash.txt`, `smoke/manifest_verify.out` | 2 files, hash `sha256:f6c66c25...cbac`; verify PASS |

## 9. Mutation run after the first check's answers

The checker's mutation script (its 18 mutants M1 to M18), with 11 more added for the fixes (M19 to
M29), was run against the final tree as `mutants/mutate_check.py`. The script mutates the module in
memory only and never writes it. Output: `mutants/mutate_check.txt`.

- Baseline: 94 tests, none failing. Afterwards it was restored with 94 tests, none failing.
- **26 of 29 mutants are killed.** These include all seven that the first tests let survive
  (M2, M3, M5, M8, M10, M11, M16).
- **Three survive, and all three are redundant guards:**
  - **M20** (arm C's byte-equality off). The strict prose parser alone already refuses every
    non-canonical text tried, and the checker's fuzz found no wrong pass in 3,998 cross-set pairs.
  - **M22** (arm D's markdown byte-equality off). The JSON byte-equality plus `parse_packet`'s
    check that the markdown is the verified packet's rendering cover it.
  - **M29** (`parse_packet`'s type guard off). The membership tests after it already refuse a
    value that is not a string, without raising.
- So no test can tell these three mutants from the original. They are defence in depth, and none
  is the only guard of any property tested here.

## 10. Checks on the code after the first check's answers

The code was hashed at 09:12:35Z (`final_hashes_0912.txt`), and one background chain then ran from
09:12:49Z (`final_chain.txt`, with times and exit markers). No tracked or unignored file was edited
while it ran.

| Step | Output file | Result |
|---|---|---|
| `python3 -m unittest discover -s tests -t .` | `full_suite.txt` | `Ran 1548 tests in 301.142s`, `OK (skipped=1)`; `SUITE_EXIT0` at 09:17:50Z. That is session 4's 1,454 plus the 94 new tests |
| `python3 -m gates check` (the working tree) | `gates_check.txt` | all 5 gates pass: `evaluator_integrity`, `no_secrets`, `file_size`, `unit_tests` (`Ran 1548 tests in 301.683s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` at 09:22:53Z |
| `python3 research/experiments/C05/session03/pyc_and_shadow_check.py` | `pyc_and_shadow_check.out` | no shadowing name at the root; 318 `.pyc` files checked, 0 that Python would load with code that differs from the source |

The planted-file check also lists 3 stale caches, which Python recompiles rather than loads. They
are the same 3 files as in session 4's output.

The handoff files were rewritten at 09:23:31Z, and again after the second check (§11). `python3 -m research.experiments.handoff_fresh` printed "previous session: 67" and
"ok (fresh)" for both forms. It reads runner v1's state, so it compares against the 48-hour run's
last session, not this run's session 4, and is no evidence here.

## 11. Second fresh-context check (the fixes) and its answers

- **Setup.** A second fresh context checked the changes made in answer to the first check, on a
  new clean copy: `git archive` of `dad4d48` plus the four files as hashed at 09:12:35Z, with
  the first check's report and the diff from the checked version (`research/review/c05/session05-fixcheck/fixes.diff`).
  Brief: `research/review/c05/session05-fixcheck/BRIEF.md`, hashed with the diff and the four files
  at 09:24:19Z (`fixcheck_brief_hashes.txt`) before it started.
- **Its report.** It reported at about 09:31Z: 395,435 ms, 23 tool uses, 106,264 tokens. The reply
  is saved verbatim as `research/review/c05/session05-fixcheck/FINDINGS.md`.
- **Its answers.** Q1 FAIL (F7 not really fixed; F8's rule can be bypassed); Q2 FAIL on wording,
  PASS on the core (no valid set failed, no differing arms passed, in a fuzz of 3,000 sets); Q3
  PASS with gaps. It ran the first checker's F1 to F10 attacks again and found F1 to F4 closed.

| Finding | Severity | Answer | Test |
|---|---|---|---|
| G1 F7 not fixed: a derived fact of any role could go without a source | medium | fixed as F7 proposed: a source may be empty only for a `missing` fact or a derived **inference** (`role: inference` with `derived_from`), which must be grounded. A fact that no source states is always labelled as the sender's inference. This supersedes §5's "fixed in part" for F7 | `test_only_an_inference_may_go_without_a_source`, `test_a_fact_without_a_source_must_rest_on_sourced_facts` |
| G2 the value rule skipped by any `derived_from`; substring matching | medium | fixed: the value rule applies to every fact with a source unless it is an inference; and a value occurs only as a whole token (`occurs`: the value `2` does not occur in `2026`), in its statement as in a span | `test_a_derived_from_does_not_excuse_a_value_its_spans_lack`, `test_a_value_occurs_only_as_a_whole_token` |
| G3 keys not Unicode-normalised | low | fixed: `key_form` applies NFKC before case folding | `test_keys_are_compared_after_unicode_normalisation` |
| G4 the Cf rule refuses some legal text (ZWNJ, ZWJ, the soft hyphen) and misses other invisible characters (variation selectors, U+034F, Hangul fillers, U+2800, private use) | low | **not changed; recorded for the founder** under choice 5. Options: refuse Unicode default-ignorable code points plus private use, or allow ZWNJ and ZWJ between letters. Category Cf also depends on the Python version's Unicode tables for newly assigned characters | none |
| G5 `identity` raised on an arm that is not text | low | fixed: FAIL unless all three arm texts are strings | `test_an_arm_that_is_not_text_fails_without_raising` |
| G6 a boolean byte count was accepted; a list manifest raised | low | fixed: `type(bytes) is int` and `>= 0`; a manifest that is not an object is refused | H `test_wrongly_typed_manifests_are_refused_without_raising` |
| G7 grounding took quadratic time; `ids.count` quadratic | low | fixed: grounding is one iterative depth-first pass, and duplicate ids are counted with `Counter`. Measured on this machine (`grounding_times.txt`): a chain of 4,000 facts took 0.035 s in forward and in reversed order (the checker measured 3.58 s reversed before), 8,000 took 0.071 s. The pass also ends on a cyclic graph, which `problems` refuses before it runs | `test_grounding_is_linear_in_reversed_order` (a 60 s bound against a blow-up only, so that a slow machine cannot fail it) |
| Q3 gaps | low | `test_the_design_rows` now checks slot and carryover balance of every design from 1 to 9 arms; the unreadable-directory test skips itself where mode bits are not enforced. `scope` (part of M2) is caught by the primary-ids check, so it is covered; `imports` (part of M3) has no control, since a packet with imports needs a package | `test_the_design_rows`, H `test_an_unreadable_directory_is_refused_not_skipped` |

The tests after these changes: `python3 -m unittest tests.test_vnext_harness tests.test_selected_fact_set`,
`Ran 101 tests`, `OK` at 09:36:37Z (`new_tests_second_round.txt`).

A first run of the extended mutation check hung, because mutant M13 (the cycle check off) let the
new linear grounding pass loop on a cyclic graph. The run was stopped with TaskStop, and the pass
was made safe on any graph (above) before the run that is reported here.

The extended mutation check on the final code (`mutants/mutate_check.py`, now 33 mutants: the
checker's M1 to M18, M19 to M29 from §9, and M30 to M33 for G1, G2, G3 and G5; output
`mutants/mutate_check.txt`): baseline 101 tests, none failing; **30 of 33 killed**; the same three
redundant guards survive (M20, M22, M29; see §9); restored 101 tests, none failing.

**Final checks on the final code.** The four files were hashed at 09:36:48Z (`final_hashes.txt`; the
hashes of 09:12:35Z are kept as `final_hashes_0912.txt`), and one background chain then ran from
09:36:52Z (`final_chain2.txt`). No tracked or unignored file was edited while it ran.

| Step | Output file | Result |
|---|---|---|
| `python3 -m unittest discover -s tests -t .` | `full_suite2.txt` | `Ran 1555 tests in 299.202s`, `OK (skipped=1)`; `SUITE_EXIT0` at 09:41:52Z. That is session 4's 1,454 plus the 101 new tests |
| `python3 -m gates check` (the working tree) | `gates_check2.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1555 tests in 296.834s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` at 09:46:49Z |
| `python3 research/experiments/C05/session03/pyc_and_shadow_check.py` | `pyc_and_shadow_check2.txt` | no shadowing name at the root; 318 `.pyc` files checked, 0 that Python would load with code that differs from the source |

The handoff files were last rewritten at 09:48:57Z (`handoff.md`) and 09:48:57Z (`handoff.json`), after the session's start at
08:34:45Z. The packet verifies (`python3 -m tbs verify`: `ok sha256:23fba0c8b7e47eef status=ready`).

The smoke test of §8 was run again on the final code at 09:48:19Z: every one of its five output
files (`check.out`, `arms.json`, `assign.json`, `manifest.json`, `manifest_verify.out`) was
byte-identical to the run of 09:10:36Z.
