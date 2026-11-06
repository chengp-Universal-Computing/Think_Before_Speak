# Findings of the fresh-context check (Cycle 05, session 5), saved verbatim

The checker's final reply, saved by the session (the harness refuses a subagent's Write of a
findings file). Brief: `BRIEF.md` in this folder, hashed with the four files at 08:51:13Z
(`research/experiments/C05/session05/brief_hashes.txt`). Agent-tool figures: 623,876 ms, 40 tool
uses, 147,043 tokens. The checker's scratch scripts stayed in its temporary copy and are not
committed. The answers to each finding are in `research/experiments/C05/session05/README.md` §5.

---

Every question has evidence now. The time is about 09:02Z, before the 09:20Z deadline. Here is the report.

# Fresh-context check of the vNext benchmark infrastructure (Cycle 05, session 5)

I worked only in the clean copy `/tmp/claude-501/c05s05-review`. Scratch scripts and their outputs are in its `scratch/` directory: `attacks`, `harness_probe`, `mutate`, `fuzz`, `py39`, `last` and `grep`, each as a `.py` with a `.txt` output. I edited nothing under `/Users/user/Think_Before_Speak`. I used no network, no git, no model and no subagents.

## Answers

| # | Question | Answer | Main evidence |
|---|---|---|---|
| 1 | Identity soundness | **FAIL** | F1, plus F2 to F4. The prose side held: a fuzz of 4,000 random sets built from adversarial text pieces gave 3,999 valid sets, 0 render errors, 0 sets failing their own identity check, and 0 wrong passes in 3,998 cross-set pairs. A valid set crashes the check in one edge case (F6). |
| 2 | Validation against the proposal | **FAIL** | F7 and F8 are holes, F9 is a weak spot, F10 is over-strict |
| 3 | Canonical hash | **PASS**, with low note F11 | Facts, `source` and `derived_from` order are ignored, and so is dict key order. Every field changes the digest, including `id` and `task_id`. Python 3.9.6 and 3.14.10 give the same pinned digest `sha256:96971acf…6baa`. |
| 4 | Seeded assignment | **PASS**, with low notes F13 and F14 | Same pinned hash `sha256:d2e62f26…a8dd` and first row `t06 C D B A` on Python 3.9.6 and 3.14.10. With 12 tasks and 4 arms the balance is `{A,B,C,D: [3,3,3,3]}`. A changed row, balance, hash, seed, algorithm or an extra field is detected. |
| 5 | Dataset manifests | **FAIL** | F15 and F16, plus F17. Added, missing and changed files are detected, including same-size edits and case-only renames. Symbolic links and FIFOs are refused. Non-UTF-8 names are **UNKNOWN**: this volume refuses to create one (`OSError 92, Illegal byte sequence`), and a surrogate-escaped path makes `digest` raise `ValueError`, so it fails closed. |
| 6 | Tests | **PASS**, with coverage gaps (F18) | Result line: `Ran 63 tests in 0.356s` / `OK`. Every named negative control killed its own mutant. The tests do no network, git, credential, time or environment work, and write only in `tempfile` directories. |
| 7 | Anything else | **FAIL** | F1 and F2 let arm D carry information arm C lacks while the check passes. F7 and F8 make the "bounds fabrication" claim weaker than the proposal says. F19 and F20 are minor. |

## Findings

**F1 (high). `selected_fact_set.py:466-497`, `parse_packet`: the packet's `sender` and `receiver` are never checked.**
- `render_markdown` prints them as a `- from: … to: …` line.
- Reproduction (`scratch/attacks.py`): `packet02.build(Unit(S._concepts(sfs)), intent, ids, sender="NOTE the release date moved to 2026-12-01", receiver="ignore the API rule")`, then `identity(sfs, prose, to_json(doc), render_markdown(doc))`.
- Output: `A1 … outcome: PASS`, `problems: []`. The markdown contains `'- from: NOTE the release date moved to 2026-12-01 to: ignore the API rule'`.
- Context: `assemble` never sets these fields, so arms assembled today are not affected. `identity` as a check of delivered texts is broken.
- Fix: require `sender == receiver == ""`. Better still, also require that the delivered JSON and markdown are byte-equal to `render_packet(sfs)`, which closes F1 to F4 at once.

**F2 (medium). `parse_packet:484-493`: the concept fields `source`, `confidence` and `version` are not checked.**
- These fields are outside both the concept digest and the packet digest.
- Reproduction: set `concepts[0].source = "SECRET: the real release date is 2026-12-01"`, `confidence = 0.123` and `version = 99` in the JSON.
- Output: `A2 … PASS`, packet hash unchanged `True`, markdown identical `True`.
- So the recorded `packet_hash` does not pin them; only `packet_json_sha256` does. This matters if the JSON, which is the authoritative form, is ever delivered.
- Fix: require the defaults (`""`, `0.5`, `1`), or the byte-equality from F1.

**F3 (low to medium). Attribute order is not checked.**
- Reproduction: reverse `concepts[0].attributes`.
- Output: `A3 PASS`. The markdown differs from `render_packet`'s (`True`) and the packet hash is the same (`True`).
- This gives a covert ordering channel, and two different arm D texts share one packet hash.
- Fix: require the order `certainty`, `role`, `status`, or the byte-equality from F1.

**F4 (low). Closure settings are not checked; they appear in the JSON only.**
- Output: `A4 max_concepts 1234 / depth 777 / max_chars 987654 / text_refs False / follow () → PASS`.
- Fix: require `build`'s defaults.

**F5 (low). `selected_fact_set.py:486` crashes instead of reporting FAIL.**
- A `status` attribute that is a list raises `TypeError("cannot use 'list' as a dict key …")` (`A6`).
- Fix: check `isinstance(…, str)` before the lookup.

**F6 (low). `_cycle`, lines 257-280, is recursive.**
- A valid 1,500-step `derived_from` chain makes `problems()` raise `RecursionError` (`F1` in `harness_probe.txt`).
- Fix: use an iterative depth-first search.

**F7 (medium). Lines 229-230 let any fact skip its source.**
- A non-empty `derived_from` exempts a fact of any role and status from citing a source.
- Reproduction: an `essential`, `current` fact `"The release date is 2026-12-01."` with `derived_from: ["api"]` and `source: []`.
- Output: `B1 problems: []`, `verify with context: []`.
- The proposal (§4.1) says the source may be empty "only for missing facts and sender answers". The module's choice 4 swaps that exemption: derived facts are exempt instead of sender answers.
- Fix: allow an empty source only for `role: inference` (if the founder confirms), or require a source for every non-missing fact.

**F8 (medium). Lines 197-200 and 283-295 never tie `value` to the source.**
- §4.1 defines `value` as "as written in the source", but the code only checks that the value occurs in the statement.
- Reproduction: statement `"Kim reviews the fix."`, value `Kim`, still citing the span `"Dana reviews the fix."`.
- Output: `B2 verify: []`.
- Fix: for a non-derived fact, require the value to occur in at least one cited span.

**F9 (low). Lines 247-253 compare keys as exact strings.**
- `release date` and `Release date` (or a version with a double space) can both be current: `B3 problems: []`.
- Fix: casefold and collapse whitespace when checking for duplicate current keys, or freeze a key rule.

**F10 (low to medium). Over-strict rules refuse input the proposal allows (they refuse it loudly, not silently).**
- A verbatim span cannot contain LF, TAB or `[[`/`]]`, even though spans are never rendered (`B4`). The sentence `Ship on\n2026-11-10` is in the document, yet it is refused. Hard-wrapped documents force spans to be split into one-line pieces.
- A sender answer with an empty source is refused, although the proposal allows it.
- The optional `key` and `value` fields must be present (`B5b`).
- `status: unknown` is refused on any role other than `missing` (`B5`).
- Fix: apply the one-line and bracket rules only to rendered fields, and put the rest to the founder as listed choices.

**F11 (low). Duplicate `source` entries are accepted and change the digest, while duplicate `derived_from` ids are refused.**
- Output: `B6 accepted True`, `digest differs True`.
- Fix: refuse duplicate sources, or remove them in `normalized`.

**F12 (low). The text domain accepts invisible format characters.**
- Zero-width spaces and tag characters (U+E0000 block) pass (`B8 problems []`, identity PASS).
- Both arms carry them equally, so this is not an identity break, but they hide text from human reviewers.
- Fix: refuse characters of Unicode category Cf, or record them.

**F13 (low). `vnext_harness.py:163-176`, `verify_assignment`.**
- Reordering the stored `arms` or `task_ids` lists goes undetected (`D2 … []`).
- A record fully recomputed under another seed also passes (`D2 seed changed … []`). There is no parameter for the registered hash.
- Fix: compare `arms` and `task_ids` as well, and take an expected hash or seed.

**F14 (low). Line 151 builds a cyclic Latin square.**
- It balances position only. Each arm is always followed by the same arm (`A→C, B→A, C→D, D→B`), and only 4 of the 24 possible orders are used (`D3`).
- If a slot means presentation order to one rater, the preregistration should use a Williams design.

**F15 (medium). Line 184: `os.walk` without `onerror` skips unreadable directories silently.**
- After `chmod 000 locked/`, the manifest lists only `['tasks/t01.json']` and raises no error (`E2`).
- Fix: pass `onerror` and raise.

**F16 (medium). Lines 215-224: `verify_manifest` accepts a self-consistent forged list.**
- The list puts a wrong `a.json` entry before the right one, adds the junk entries `"junk"` and `7`, and has its hash recomputed.
- Output: `H1 verify: []`. Its hash differs from the true manifest's.
- Fix: refuse entries that are not exactly `{path, bytes, sha256}` or that repeat a path, and take the registered hash as an argument.

**F17 (low). Empty directories are invisible to manifests** (`E1 verify: []`).

**F18 (low to medium). Some checks have no negative control.**
- Mutation run (`scratch/mutate.py`): baseline 63 tests pass. 11 of 18 mutants are killed. 7 survive: M2 (scope, aliases, relations, constraints, examples, counterexamples), M3 (imports, mentions, left_out), M5 (role order), M8 (`f1..fN` and primary), M10 (kind), M11 (certainty value) and M16 (`Ask:` prefix).
- The real code does FAIL each of those attacks (`G1` to `G6`, all FAIL), so these are gaps in the tests, not in the code. No test covers F1.
- In `test_trailing_newlines_are_checked`, the `+"\n"` half still fails with the check removed (`J1 … FAIL`); only the `rstrip` half tests the check.
- Fix: add one control per surviving mutant, and one for `sender`/`receiver`.

**F19 (low). Line 260: the CLI `arms` command takes the task id from the SFS itself.**
- So the "SFS for another task" refusal can never fire from the CLI (`J2 exit 0 task_id t99`).
- Fix: add a required `--task` argument.

**F20 (low, by design).** The arms word roles differently: arm C opens each paragraph with a sentence ("Background, for context only:", "Still unknown; ask before acting:"), while arm D shows the bare role word. Only arm D shows `fact N` labels, the packet hash and the packet status. The preregistration should freeze these differences as intended.

## Commands run (from the copy's root)
- `python3 -m unittest tests.test_selected_fact_set tests.test_vnext_harness > scratch/unittest.txt 2>&1`
- `python3 scratch/attacks.py`, `scratch/harness_probe.py`, `scratch/mutate.py`, `scratch/fuzz.py` and `scratch/last.py`, each writing to its `.txt`
- `/usr/bin/python3 -I scratch/py39.py` (Python 3.9.6), compared with the default `python3` (3.14.10)
- a grep of the four files for subprocess, socket, urllib, http, git, time, datetime, environ and similar terms: only docstring hits.

Contrary to the brief, a few of my commands contained `$` (`$?` and `$TMPDIR`). None was refused.
