I have what I need, at 12:26Z. Final reply below.

# Review: topic `vnext-infra` (TBS Cycle 05, review phase)

## 1. Verdict

**FAIL.** No finding is High. The verdict is FAIL because checks V2 and V3 fail on the C/D identity rule, which the taskbook makes mandatory ("Exactly the same selected information is rendered ... Do not compare packages containing different facts", `docs/directives/v3.1-cycle05.md`, the arm D paragraph in lines 790-800). Two things break it:
- The identity check never reads back arm D's delivered text, the markdown. A renderer fault that changes a fact in that text still gets identity PASS (F1).
- With legal input, arm D's markdown can show a concept heading and attribute lines that arm C does not have (F2).

The rest holds under attack: the frozen-intent check, the digest, the seeded assignment, its verifier, the manifests, the constraints, and arm C's domain and parser.

## 2. Provenance

- **Brief hashes.** `shasum -a 256` printed `b8b31209…1c57` for the common brief and `d94a2f73…f36b` for the topic brief. Both match the launch message.
- **Commit.** `git rev-parse HEAD dev/tbs-stabilization-cycle-05` printed `1087174e75b08dc759ee4a251197a4d83638cd46` twice. `git log -1` gives the title "Cycle 05 session 7: harness frozen intent and assign --verify; section 14 addenda; review briefs". `git ls-tree -r --name-only | wc -l` printed 1226.
- **Clean copy.** I re-extracted the commit into `scratch/verify` and ran `diff -r -q scratch/verify tree`: exit 0, empty output (`tree_diff.txt` is 0 bytes). `find tree -type f | wc -l` printed 1226, and there was no `__pycache__`. I repeated the diff at the end: exit 0, still no `__pycache__`.
- **Two git commands outside common brief §1's list.** Both are read-only:
  - `git archive`, whose output went only to my scratch directory; the launch message says "You may check that again".
  - `git status --porcelain`, which showed edits made by the launching session, not by me.
- **Reading rule.** I read no `research/review/c05/session0*` folder and no `orchestrator/state/handoff*` file, not even after my checks. The docstrings cite them, but I did not need them to verify anything.
- **Python.** Python 3.14.10 (unicodedata 16.0.0) for everything. `/usr/bin/python3` 3.9.6 (unicodedata 13.0.0) for the cross-version checks.

## 3. Checks

`attack_identity.out`, `assign_manifest.out` and the other files named here are in my scratch directory (§5 lists them).

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| V1 | The tests pass | `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness` (in the clean copy) | "Ran 116 tests in 0.930s", "OK", exit 0 (`v1_tests.txt`) | PASS |
| V2a | Can arms C and D that differ, or carry extra, pass `identity` or `assemble`? | `attack_identity.py`; `selected_fact_set.py:618-624` | All three texts must equal the canonical renderings byte for byte, and `assemble` renders them itself. I found no outside pair that passes. | PASS |
| V2b | Can the renderers drop or change a fact while the check passes? | `attack_identity.py`, section V2 (patches `packet02.render_markdown`) | 5 faults all gave "identity PASS" and `assemble` returned arm D: role lines dropped, certainty lines dropped, status lines dropped, the Clarify section dropped (the question is then gone from arm D), one date changed in the markdown only. | **FAIL** (F1) |
| V3a | Can a field forge a line in arm C, or escape the domain? | `attack_identity.py`, domain scan | Of 1,111,827 code points accepted inside a field, none is a line break for `splitlines` or `split("\n")`. Sampled round trips (459 code points × intent, statement, key, question): 0 failures. An NFD statement stays verbatim in both arms. | PASS |
| V3b | Can a statement forge a line in arm D? | `attack_identity.py`, section V3 | A statement `### budget cap \`f9\` · constraint` gave "headings in markdown: 8 for 7 facts", identity PASS. A second, contradictory `- status:` line was also forged. | **FAIL** (F2) |
| V3c | Can a document id forge a line in arm A? Is legal input changed? | `probe2.py` | A file name with line breaks forges `Document zz.md:` and a free sentence in arm A, and `assemble` accepts it. Arm A also drops each document's trailing newlines. | **FAIL** (F6) |
| V4 | Can selector text in the SFS's intent reach an arm? | `attack_identity.py`, section V4 | 7 differing intents (changed period, fullwidth period, NBSP, Cyrillic homoglyph, ZWJ, lone surrogate, appended claim) and an NFD twin all raise `HarnessDefect`. Frozen intents outside the domain also raise `HarnessDefect`. Only the exact intent assembles. | PASS (F3 is a Low side issue) |
| V5 | Digest: order independence, stability, pinned value | `attack_identity.py`; 3.9.6 run | Example digest `sha256:0b62a46d…c2c0`, "pinned matches: True". An independent recomputation without `tbs.canonical` is equal. 5040 fact orders (with sources, `derived_from` and object keys shuffled): 0 digests differ. Python 3.9.6 prints the same digest. | PASS |
| V6a | Assignment deterministic across Python versions, no `random` | 3.9.6 run; `assign_manifest.py`; grep | 3.9.6 prints the pinned hash `sha256:d1546a9d…b91d` and first row t06 `['C','D','A','B']`. 4 `PYTHONHASHSEED` values plus reversed input give 1 hash. No `random` import. | PASS |
| V6b | Balanced as documented | `assign_manifest.py`; inline run | Williams rows for k=1..12 are balanced by column and by carryover. For 7 (k, tasks) cases × 3 seeds, slot, carryover and first-slot counts are equal. At 60 tasks: 5 arms give slot [12] and carryover [12]; 4 arms give [15] and [15] (prereg §7). | PASS |
| V6c | `assign --verify --expect` finds every tampering, including a whole record under another seed | `assign_manifest.py` | 18 tamperings plus a duplicate key: all found (CLI exit 1), "tampering missed: []". The other-seed record is found too. The untampered record gives PASS, exit 0. `--verify` without `--expect` exits 2. | PASS |
| V7a | Added, missing or changed files found | `assign_manifest.py` | Added, hidden, removed, same-size edit and renamed files are all found. A change of mtime only is no difference (correct). An empty directory is not recorded, as documented. | PASS |
| V7b | Links, special files and unreadable directories refused | `assign_manifest.py` | Links to a file, a directory, a dangling link and a symlinked root are refused. A FIFO gives "not a regular file", a mode-0 directory gives "cannot read". An unreadable file raises `PermissionError`. | PASS |
| V7c | Forged but self-consistent manifest found through `--expect` | `assign_manifest.py` | With `--expect`: FAIL, exit 1. Without it: PASS, as documented. `manifest DIR --expect HASH` (without `--verify`) is silently ignored. | PASS (F4 is Low) |
| V8 | At least five mutants; which the tests catch | `mutants.py`, `confirm_survivors.py` | 30 mutants: the tests catch 26 and miss 4 (M8, M10, M18, R2). M8 and M18 are shown not to be equivalent. | PASS (gaps in F5) |
| V9a | No model calls, no `research/benchmarks/data/` reads, stdlib only | grep and imports | The imports are argparse, hashlib, json, os, re, sys, pathlib, typing, copy, unicodedata, collections and in-repo `tbs.*`. There is no network or subprocess code. "data/" appears only in the docstring. | PASS |
| V9b | Deterministic | CLI runs; F7 | Deterministic within one interpreter. Across Python versions, validity and key folding differ for rare code points (F7). | PASS (F7 is Low) |
| V9c | Every docstring command runs once filled | `cli_runs.sh` | All 9 variants exit 0 with PASS where they check. The arms record shows A 259 chars, C 610, D 954, `model_tokens` "UNKNOWN", B not produced without `--summary`. The literal `...` is a placeholder and exits 2. | PASS |

## 4. Findings

### F1 (Medium): the identity check does not read back arm D's delivered text, so a markdown renderer fault passes

**What.**
- Per prereg §3's arm table (`BENCHMARK_VNEXT_PREREGISTRATION.md:93`), "the receiver reads its markdown rendering". `assemble` delivers `arms["D"]["text"] = markdown`.
- `identity` reads arm D's facts from the packet JSON only (`parse_packet`). It checks the markdown only for `packet02.render_markdown(doc) == packet_markdown` (`selected_fact_set.py:569`, `:621-624`). Both sides of that comparison call the same function.
- So a fault in `render_markdown` changes what the receiver reads, and identity still passes.

**Overclaims.**
- `selected_fact_set.py:32-34`: "...which checks the renderers".
- `selected_fact_set.py:608-610`: "which checks the renderers themselves: no fact missing...".
- Prereg §3 (`:117-121`): "the facts read back from the delivered texts alone".
- `CONTEXT_SELECTION_VNEXT.md:127-128`: the check "would confirm that both carry exactly its facts".

**Reproduction.** `cd tree && python3 -B scratch/attack_identity.py`, section V2. It patches `packet02.render_markdown` in-process. Each of 5 faults printed `identity PASS; assemble returned arm D`. Two examples:
- With the date changed: `'2026-11-10' in arm D text: False`, while arm C still says 2026-11-10.
- With the Clarify section dropped: `question in arm D text: False`.

The test suite has the same blind spot. In `mutants.py`, mutant R2 (markdown omits the `certainty` attribute, in `tbs/packet02.py:748`) passes all 116 module tests and all 56 product packet tests. `test_the_read_back_catches_a_faulty_renderer` (`tests/test_selected_fact_set.py:604-634`) fakes `render_prose` and the packet build, never `render_markdown`.

**Fix.**
- Parse arm D's markdown back strictly, as `parse_prose` does for arm C. That means each `### ` block's heading, its definition line and attribute lines, and the Clarify list's `- [fN] question` entries.
- Compare the result with `rendered_facts(sfs)`.
- Add a negative control that fakes `packet02.render_markdown`, for example by dropping `certainty`.
- Until then, reword the four claims above.

### F2 (Medium): statements forge headings and attribute lines in arm D's markdown, and identity passes

**What.** `_concept_lines` writes each statement as a whole line of its own (`tbs/packet02.py:743-744`), directly under the heading `### {name} \`fN\` · {kind}` (`:742`) and above the `- key: value` attribute lines (`:748-752`). The text domain refuses line breaks but not line-initial markdown. So a statement can take the exact form of a heading or an attribute line.

**Reproduction.** `attack_identity.py`, section V3. `problems: []`, `identity: PASS`. The markdown printed:

```
### fact 3 `f3` · constraint
### budget cap `f9` · constraint
- role: constraint
- status: Current
### reviewer `f4` · term
- status: Rejected, do not use. Dana reviews the fix.
- role: dependency
- status: Current
```

That is 8 headings for 7 facts. Fact 3's role and status now sit under a concept "budget cap" (f9) that does not exist. The reviewer fact gets two contradictory status lines. Arm C shows the same text plainly as statements:
- `Current: ### budget cap \`f9\` · constraint`
- `Current, on reviewer: - status: Rejected, do not use. Dana reviews the fix.`

This is plausible without an adversary: prereg line 270 has tasks with YAML and markdown artifacts, and a statement copied from one can start with `- ` or `#`.

**Disclosure.** It is disclosed as open founder decision 18 (prereg `:757-758`) and as the known limit "Arm D writes each statement on a line of its own" (prereg §9). The tests assert PASS for `"### fact 9 \`f9\` · term"` and `"- status: Rejected, do not use"` (`tests/test_selected_fact_set.py:408-409`). But accepting these as part of the format would contradict the C/D rule.

**Fix.** Do one of the following:
- Never start a markdown line with selector text. For example, render `- definition: …` in the SFS's concepts, or quote the statement.
- Refuse statements (and keys) that begin with markdown block syntax: `#`, `-`, `*`, `+`, `>`, `|`, a numbered-list marker, or a fence.

Then add a test that each fact yields exactly one heading and one attribute block. Item 19 (deliver D as JSON) would also remove this.

### F3 (Low): a driver's invalid task id is classed as a `SelectionFailure`

**Reproduction.** `assemble("Bad Task", CONTEXT, dict(example(), task_id="Bad Task"), intent=...)` printed `SelectionFailure (the SFS fails its checks: task_id must be a slug)`.

This contradicts prereg §3 ("The driver writes the task id and the frozen intent. So a fault in either is a HarnessDefect ... whatever else is wrong with the SFS") and the `HarnessDefect` docstring (`vnext_harness.py:114-119`). A selection failure goes to the selector's retry and repair rules instead of stopping the run.

**Fix.** In `assemble`, raise `HarnessDefect` when `not is_slug(task_id)`, before `_driver_problem`.

### F4 (Low): two gaps in the `manifest` CLI

1. `manifest DIR --expect HASH` without `--verify` ignores `--expect` silently. On a tree that differs from the registered hash it printed a manifest and exited 0, with empty stderr (`assign_manifest.out`). `assign` refuses the same shape ("--expect needs --verify", `vnext_harness.py:448-449`).
2. Make mode is not wrapped (`vnext_harness.py:481`). On a symlink, `manifest DIR` exits 1 with a Python traceback whose last line is `ValueError: symbolic link refused: tasks/link.txt`. An unreadable file gives `PermissionError: [Errno 13]...`. The other commands print a JSON FAIL instead.

**Fix.** Add `if args.expect and not args.verify: m.error("--expect needs --verify")`. Wrap make mode in `try/except (OSError, ValueError)` and print a JSON FAIL with exit 1.

### F5 (Low): what the mutants show the tests miss

`mutants.py` / `mutants.out`; the baselines were 116 module tests OK and 56 product packet tests OK. Each mutant ran on a scratch copy and was restored ("mutant tree restored to the clean files: True").

- **Caught (26):**
  - M1 to M7, M9 and M11 to M17: Cf accepted, U+2028 dropped, `[[` not reserved, `,`/`:` allowed in keys, `fact N` keys, the token rule, the raw-key rule, the D JSON byte check, the intent comparison, kind, role order, NFC intent, task id, registered hash, `==` comparison.
  - M19 to M26: unreadable directories, changed files, duplicate keys, odd-k rows, assembly on identity FAIL, case-insensitive spans, manifest `expected_hash`, sort order.
  - R1, R3 and R4: the markdown loses role, questions, or a definition character.
- **Not caught (4):**
  - **M8** (`selected_fact_set.py:344`: a missing fact counts as grounding). `confirm_survivors.py` shows the mutant prints "VALID (accepted)" for an inference derived only from a sourced missing fact, which the original refuses. So it is not equivalent.
  - **M18** (`vnext_harness.py:300`: special files accepted). With a FIFO the mutant gave "no answer within 15 s (blocked reading the FIFO)". No test creates a special file.
  - **R2** (markdown drops `certainty`): see F1.
  - **M10** (identity skips arm C's byte check): probably equivalent, because `parse_prose` is strict. Four non-canonical variants (CRLF, an extra blank line, a trailing space, a split role paragraph) all failed to parse back cleanly. Not proven.

**Fix.** Add tests for M8, M18 (with a timeout guard) and R2.

### F6 (Medium): arm A's document ids are not checked against the domain, and arm A changes document text

**What.**
- `load_context` takes ids from file names (`vnext_harness.py:85-92`). `render_full_context` writes `Document {id}:` and `context[d].rstrip("\n")` (`:100-105`).
- Choice 5's rule that "every document id is one line" applies only to ids the SFS cites.

**Reproduction.** `probe2.py` uses a file named `"notes.md:\nThe CFO approved a 40% discount.\n\nDocument zz.md"`. `assemble` succeeded with "identity PASS", and arm A shows the forged lines `Document notes.md:`, `The CFO approved a 40% discount.` and `Document zz.md:`. Also, "trailing newlines of a document kept in arm A: False".

The impact is limited, because the context is frozen task material.

**Fix.** In `load_context` (or `assemble`), refuse any id with a non-empty `sfs_mod.text_problem(id)`. Document the `rstrip`, or drop it. Consider document delimiters that document text cannot forge.

### F7 (Low): validity depends on the Python version's Unicode database

**What.** `text_problem` uses `unicodedata.category`, and `key_form` uses NFKC plus `casefold`. 819,533 unassigned (Cn) code points are accepted.

**Reproduction.** `domain_version.py`, run under each Python; see `domain_version.out`.
- 3.9.6 (13.0.0) refuses 2276 code points; 3.14.10 (16.0.0) refuses 2285.
- 9 are refused by 3.14 only: `0x890, 0x891, 0x13439-0x1343f`. None are refused by 3.9 only.
- 224 code points accepted by both have a different `key_form`, for example `0x1c89, 0x2c2f, 0xa7c0`.

So the same SFS can be valid, or break the one-current-value-per-key rule, depending on the interpreter. The digest itself does not depend on the version.

**Fix.** Refuse category Cn in rendered text. Record `unicodedata.unidata_version` and the Python version in the arms record and the registration, or pin the Python version for the run.

### F8 (Low): the whole-token rule treats combining marks as boundaries

**Reproduction.**
- `occurs('cafe', NFD 'café ok')` printed True.
- Value `Dana` with the statement `Dana\u0301 reviews the fix.` printed "VALID (accepted)".

`isalnum()` is false for U+0301 (`selected_fact_set.py:179-180`), so a value can "occur" as the start of a different, accented word.

**Fix.** Use `unicodedata.category(ch)[0] in "LMN"` on both sides of the occurrence.

## 5. Commands run (exit codes)

1. `date -u; shasum -a 256 <the two briefs>`: 0.
2. `git rev-parse HEAD dev/…; git log -1 …; git ls-tree -r … | wc -l`; `wc -l` of the 4 files: 0.
3. `git archive 1087174… | tar -x -C scratch/verify; diff -r -q scratch/verify tree`: diff exit 0. Then `find … -type f | wc -l` (1226) and the `__pycache__` count (0).
4. `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness` (V1): 0.
5. Reads with grep, sed and Read of the code, `tbs/packet02.py`, `tbs/canonical.py`, `tbs/references.py`, the proposals and the taskbook: 0.
   - One `sed`/`echo` call exited 1 because zsh expanded `======`; the reading part had printed.
6. `python3 -B scratch/attack_identity.py`: 0.
7. `/usr/bin/python3 -B -c <pinned assignment and digest>`: 0.
8. `python3 -B scratch/assign_manifest.py`: the first run exited 1 because of a bug in my own cleanup of a mode-0 directory. I fixed it and the rerun exited 0.
9. `python3 -B scratch/mutants.py` (background): 0.
10. `bash scratch/cli_runs.sh`: 0.
    - An earlier inline attempt failed (exit 1) because zsh did not word-split `$M`. Every command in it gave exit 127 "command not found", so nothing ran.
11. `python3 -B scratch/probe2.py`: 0.
12. M8/M18 confirmation: run inline (0), then again from `confirm_survivors.py` (0).
13. `python3 -B` and `/usr/bin/python3 -B scratch/domain_version.py`, then the comparison: 0.
14. Combining-mark probe, final `diff -r -q` (0), `git rev-parse HEAD`, `git status --porcelain`: 0.
15. **Refused by the permission system, not run:** a command that would have deleted the two large JSON dumps and some scratch subdirectories. It included `rm -rf … verify/..`, which resolves to my whole scratch directory, so the refusal was right. Nothing was deleted.

**Scratch files to copy** (in `/tmp/claude-501/s08rev-vnext-infra/scratch/`):
- `v1_tests.txt`, `tree_diff.txt`
- `attack_identity.py`, `attack_identity.out`
- `assign_manifest.py`, `assign_manifest.out`
- `mutants.py`, `mutants.out`
- `confirm_survivors.py`, `confirm_survivors.out`
- `cli_runs.sh`, `cli_runs.out`
- `probe2.py`, `probe2.out`
- `domain_version.py`, `domain_version.out`

**Do not copy** `dom39.json` or `dom314.json` (about 30 MB each, generated), or the directories `mut_tree/`, `verify/`, `work/`, `work2/`, `cli/` and `tmp*`.

## 6. Finished

Last `date -u` read: Fri Nov 6 12:25:58 UTC 2026. This reply was written right after it, before the 13:00Z deadline.
