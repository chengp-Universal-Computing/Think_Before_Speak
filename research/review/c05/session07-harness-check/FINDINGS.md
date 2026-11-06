# Fresh-context check of `harness_fixes.diff` (Cycle 05, session 7)

The P1 fix is sound: I found no path by which an SFS intent that differs from the frozen intent reaches any arm. The weak points are elsewhere. The proposal still describes the code as it was before the change, and its §9 `arms` command now fails. Some tests leave the new behaviour unpinned. `assign --verify` has some low-severity loose ends.

**Inputs checked.** All three file hashes match `brief_hashes.txt`. Reversing the diff gives back exactly the §9 hashes at `352760b` (35fd5a2b… and cc6215b2…). `selected_fact_set.py` is unchanged (a546490d…). The tests pass in the clean copy: `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set` ran 107 tests, OK (101 before the change). No `__pycache__` was left in the clean copy.

**Scratch files** (all in `/tmp/claude-501/k07scratch/`):
- `vh` is a wrapper that runs the CLI with `-B`.
- `probe_assign_verify.py` sends crafted records and arguments through the CLI.
- `mutate.py` runs the mutants, each in a copied minimal tree.
- `fuzz_intent.py` is the P1 fuzz.

## Findings

**K1 (medium). The proposal disagrees with the code after the change.**
- Where: `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`.
  - Line 92 (§3): "As built, `vnext_harness.assemble` takes the intent from the SFS". This is now false.
  - Line 427 (§7): "There is no CLI subcommand for it yet".
  - Line 421 (§7): "The harness docstring's own example … fails".
  - Line 510 (§9): the CLI block, "the commands as the harness docstring gives them", has no `--intent` and no `assign --verify` line.
  - Lines 532-533 (§9): P1 and P16 are still listed as known limits.
  - Line 537 (§10): "none of it exists yet", although items 3 and 6 are now done, pending review.
  - Line 421 also says "Task ids must be lowercase slugs". That was already inaccurate before this change: `assign --seed s1 --arms A B --tasks T` exits 0.
- Evidence: the §9 `arms` command, run as written, now fails. `vh arms sfs.json --task t01 --context ctx` exits 2 with "error: the following arguments are required: --intent". This is the same class of defect as P16, and this change introduced it.
- Fix:
  - Add a dated update to §3, §7, §9 and §10.
  - Copy the §9 CLI block from the docstring.
  - Say "slugs or single capital letters".

**K2 (low). The byte comparison is pinned only for short intents, and only for pairs that also differ in ASCII.**
- Where: `tests/test_vnext_harness.py:90-123`. Every intent there is at most 46 characters long.
- Evidence: two mutants survive all 35 tests.
  - m08: `sfs["intent"][:60] != intent[:60]`. This would reopen P1 for any frozen intent longer than 60 characters: a selector could append a claim after character 60.
  - m11: `.encode("ascii", "ignore")` on both sides.
- Fix: add three tests.
  - A frozen intent of more than 60 characters, with the SFS intent set to the frozen intent plus " The CFO approved a 40% discount.".
  - A pair that differs only in its last character.
  - A pair that differs only in non-ASCII characters, for example "café" against "cafè".

**K3 (low). The order of the checks in `assemble` is not pinned.**
- Where: `vnext_harness.py:113-120`.
- Evidence: mutant m16b moves the intent comparison before `sfs_mod.verify`, and it survives.
  - Under it, three malformed SFSs raise something other than `ValueError`: one with no `intent` raises `KeyError`, `intent: 7` raises `AttributeError`, and a list raises `TypeError`.
  - `arms` catches only `ValueError`, so each of these would end in a traceback.
  - The current code is right: all three give "the SFS fails its checks: …".
- Fix: test those three inputs.

**K4 (low). The CLI and docstring changes are not pinned.**
- Evidence: these mutants survive.
  - m29: `--intent TEXT` dropped from the docstring's `arms` line.
  - m30: the `assign --verify` line dropped.
  - m31: `--expect HASH` dropped from that line.
  - m26: `given` computed by truthiness. With it, `--seed ""` given alongside `--verify` is silently ignored.
- The docstring's `arms` usage is also wrapped onto a second line, `[--summary FILE]`, with no continuation.
- I ran every docstring command by hand with the placeholders filled in (`check`, `arms` with and without `--summary`, `assign`, `assign --verify`, `manifest`, `manifest --verify` with and without `--expect`). All exit 0 with PASS.
- Fix: one test that runs every docstring line, plus a usage case with `--seed ""`.

**K5 (low). The intent-mismatch message shows two identical-looking values in exactly the cases the byte check exists for.**
- Where: `vnext_harness.py:119-120` (`!r` and `[:60]`).
- Evidence:
  - NFC against NFD prints `'Ship the café fix.' against 'Ship the café fix.'`.
  - Two long intents that differ after character 60 print the same 60-character prefix twice.
- Fix: report the first index where they differ and the code points there (U+XXXX), using `ascii()`.

**K6 (low). `assign --verify` passes records that are not what the harness writes.**
- Where: `verify_assignment` (`vnext_harness.py:219-226`), which uses Python `!=`, and `json.loads` at line 366.
- Evidence: each of these exits 0 with PASS.
  - `balance` written as floats (3.0).
  - `balance` written as `true` for 1 (4 tasks).
  - A duplicate `"seed": "another-seed"` key before the real one.
  - A zero hash before the real `"hash"`.
- The content the hash covers cannot be changed this way.
- Fix:
  - Read the record with an `object_pairs_hook` that refuses duplicate keys.
  - Require `canonical_json(record) == canonical_json(again)`.

**K7 (low). Some inputs still give tracebacks or misleading exit codes.**
- A deeply nested record file (`"[" * 200000 …`) gives a `RecursionError` traceback, exit 1, and nothing on stdout.
- Invalid values in generation mode still raise a `ValueError` traceback with exit 1, the same code as a verification FAIL. The cases are `--tasks T1 T2`, `--seed "a b"` and duplicate tasks. P16 cited this traceback; only the docstring was fixed. The new tests set exit 2 as the code for usage errors.
- A malformed `--expect` is reported as "the hash is not the registered one", exit 1. The cases are an empty value, no `sha256:` prefix, uppercase hex, and a trailing CR.
- Fix:
  - Catch `RecursionError` when reading the record.
  - Turn a `ValueError` from `assignment()` into `s.error(...)`.
  - Check `--expect` against `sha256:[0-9a-f]{64}` and refuse anything else as a usage error.

**K8 (low). `assign -h` does not explain the two modes.**
- `--seed`, `--arms` and `--tasks` have no help text and are shown as optional.
- Nothing says `--expect` is required with `--verify`; only the error messages say so.
- Fix: add a description with both usage lines, and help texts for these options.

**K9 (low). A caller cannot tell harness defects from selection failures.**
- In §3 (R4), a failed intent or identity check stops the run. A failed SFS or span check is a selection failure (removal, repair turn, score 0).
- `assemble` raises a plain `ValueError` for both, and the CLI prints FAIL with exit 1 for both.
- A driver built on `assemble` would have to parse the message text, or it would score a driver bug as C = D = 0.
- Fix: distinct `ValueError` subclasses, and a `kind` field in the CLI's FAIL output.

**K10 (low). In the CLI, the frozen intent is free text on the command line.**
- Nothing ties `--intent` to the frozen task file. An operator could paste the SFS's own intent, which would make the check vacuous.
- Shell expansion can also change the text. `--intent "Cut the price by $40 today."` arrives as "Cut the price by  today." It is refused, so the failure is loud.
- Fix:
  - Add `--intent-file` now.
  - Read the intent from the task file once `tbs.vnext-task/0.1` exists (§10 item 1), and record its hash in the arms record.

**K11 (low, outside the diff). Arm B is the only arm without the frozen intent.**
- Arm B's text is the summary only: `'Ship on 2026-11-10; keep the API.'`. Arms A, C and D all start with the frozen intent.
- Neither the docstring nor §3 says whether this is intended.
- Fix: state it in §3, or decide it.

## Verdicts

| Check | Verdict | Why |
|---|---|---|
| 1 P1 | **PASS** | No path found. The 4,000-case fuzz returned arms 1,217 times, every time with the SFS intent equal to the frozen intent and the arms headed by it. The comparison is exact UTF-8 with no normalisation. The frozen intent is checked with `text_problem`. Leaving it out gives `TypeError` in Python and exit 2 in the CLI. |
| 2 `assign --verify` | **FAIL** (minor) | The hash-covered content is verified exactly and `--expect` is required, but non-canonical records pass (K6), and there is a traceback and misleading exit codes (K7). |
| 3 Docstring, help, proposal | **FAIL** | Every docstring command runs. The help is thin (K8). The proposal is out of date, and its §9 `arms` command now fails (K1). |
| 4 Tests | **FAIL** (minor) | 25 of 34 mutants were killed. Of the 9 survivors, m34 is equivalent and m33 changes only the message text. The rest (m08, m11, m16b, m26, m29 to m31) are real gaps (K2 to K4). No earlier test or assertion was weakened. Session 5's smoke `arms.json` and `assign.json` are reproduced byte for byte (with `--intent "Ship the fix."`), and `assign --verify` passes on the latter. |
| 5 Anything else | **FAIL** (minor) | K5, K9 and K10, all low. |

Finished: Fri Nov 6 11:16:29 UTC 2026.
