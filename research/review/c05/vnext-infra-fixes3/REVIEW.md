# REVIEW: `vnext-infra-fixes3` (independent Reviewer, runner session 10's launch)

## 1. Verdict

**UNKNOWN.** `fixes3.diff` answers FY2 and FY3 correctly. The patch chain, the tests and all three mutation checks reproduce. FY1 is only partly answered: a packet JSON that `packet02.load` accepts can still make `parse_packet`, and so `identity`, raise an exception (F1, Medium). No finding is High, and totality is not a mandatory requirement, so the verdict is UNKNOWN rather than FAIL.

## 2. Provenance

- **Brief hashes.** `date -u` printed 14:24:09Z first. Both brief hashes matched: common brief `b8b31209…1c57`, topic brief `49fe6cff…04e8`.
- **Commits.** `git rev-parse` gave `ba8c39c60256d14316cce17b75717a7a9c62b83b` (HEAD) and `ec49e32c0ddff04ab76c3dfb76de094213372d4c`. `git merge-base --is-ancestor ec49e32 ba8c39c` exited 0.
- **Clean copy.** I used `/tmp/claude-501/s10rev-code/tree` as given. I ran Python only in copies of it: `scratch/work` for probes, `scratch/c5` for C5 and `scratch/mutC4` for the on-disk mutant. After the runs, `diff -rq` of the tree against `work` and against `c5` both exited 0, and the clean copy has no `__pycache__`.
- **Patch chain.** `scratch/chain` is `git archive ec49e32c0d` plus `fixes.diff` (`2127989b…`), `fixes2.diff` (`75977732…`) and `fixes3.diff` (`fa3f0396…`).
- **Reading rule.** I did not read `research/review/c05/session0*` or `orchestrator/state/handoff*`. I read `REVIEW_FIXES2.md` and `session09/README.md` §5b, which the brief allows.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| C1 | Patch chain | `git apply --check` then `git apply` ×3; `cmp`; `git diff --stat ec49e32 ba8c39c -- '*.py'` | **Patches:** all three applied cleanly (exit 0). The 5 files are SAME byte for byte: `dd1040d5…`, `c0e6236a…`, `00564a1e…`, `43110cf6…`, `429c6858…` (`c1_compare.out`).<br>**Other `.py` changes:** 16 `.py` files changed. The other 11 are Reviewer scripts in `vnext-infra-fixes/scripts/` (7) and `fixes2-check/scripts/` (4): records, not code under review.<br>**Rest of the tree:** `diff -rq chain tree` shows only records and ledgers (`c1_tree_diff.out`). | PASS |
| C2 | FY1: are `parse_packet` and `identity` total? | `c2_probe.py`, `c2_deep.py`, `f1_repro.py` | **Caught as intended** (each gives "the packet does not load: …" and `identity` FAIL):<br>• a 5001-digit integer, at top level or in an attribute;<br>• `'['*10**6` (RecursionError "Stack overflow … while decoding a JSON array");<br>• an attribute nested 3,000 to 100,000 deep (RecursionError raised inside `load` at `packet02.py:432`).<br>**Not caught:** a concept whose `attributes` is not an object or whose `definition` is not a string, with its digests recomputed. `load` accepts it, then `parse_packet` and `identity` raise AttributeError at `selected_fact_set.py:583` (F1).<br>**Outside JSON:** non-string mapping keys raise TypeError (F3).<br>**Does the wider `except` hide anything?** No. It wraps only `packet02.load`, and every path it catches adds a problem, so it can turn an exception into FAIL but never into PASS. One edge case: a caller that is already deep in the stack would see "the packet does not load: maximum recursion…" for a sound packet. That is still a FAIL, and the message names the cause. | **FAIL** (F1, F3) |
| C3 | FY2: does `input_error` match? | `c346_probe.out` §C3; `vnext_harness.py:31-34, 92-104, 329-348, 415-430, 478-486` | **Context cases:** `arms` gives `input_error` for a symlink ("symbolic link refused: l.md"), a FIFO ("not a regular file: pipe"), the id `' lead.md'`, a mode-000 file, a mode-000 subdirectory, an absent or symlinked context root, and a context file that is not UTF-8.<br>**Other files:** also `input_error` for an SFS that is not JSON, has a repeated key or is absent, and for a summary that is not UTF-8.<br>**Fit with the docstring:** each case is in the docstring's list or is "a file that cannot be read" in the strict-read sense of `_read_text` and `_read_json`. The control case exits 0 with PASS. | PASS |
| C4 | FY3: the mode-000 test | `tests/test_vnext_harness.py:792-807`; `c346_probe.out` §C4 | **Runs here:** the test passes, no skip.<br>**Skip:** with `os.access` patched to return True it is reported as skipped, with the reason "this process can read a mode-000 file (root, or mode bits not enforced)".<br>**Mutant:** on-disk mutant in `scratch/mutC4` (make mode catches `ValueError` only). The new test fails ("FAILED (errors=1)", PermissionError); the earlier test still passes.<br>**Nothing lost:** the moved block keeps all three assertions. The earlier test keeps its `--expect`, `--verify ''`, symlink and absent cases (`:765-790`). | PASS |
| C5 | Tests and mutants | the 4 commands, run in `scratch/c5` | **Tests:** "Ran 131 tests in 1.142s", OK.<br>**Session 9 check:** "survivors: 0 of 46: []"; P27 fails `test_a_packet_json_with_a_huge_integer_fails_without_raising`.<br>**Session 7 check:** "survivors: 1 of 35" (N5).<br>**Session 5 check:** "survivors: 3 of 33" (M20, M22, M29); M1 printed "SNIPPET NOT FOUND EXACTLY ONCE (2)".<br>**Runs:** every baseline and restored run printed "ran 131, failing []"; every exit code was 0.<br>**Against the record:** this matches `session09/README.md:182-185`. | PASS |
| C6 | Scope of `fixes3.diff`; is P27 fair? | read `fixes3.diff:1-103`; `c346_probe.out` §C6 | **Scope:** only FY1 (`selected_fact_set.py:580-581`, test `:915`), FY2 (`:31-34`), FY3 (the test move) and P27 changed.<br>**P27:** it is exactly the pre-fix code and fails the new test, so it is a fair control for the `ValueError` arm.<br>**`RecursionError` arm:** mutant X1 (`except ValueError`, dropping `RecursionError`) leaves all 131 tests passing. Mutant X2 (dropping `ValueError`) is caught. | scope PASS; P27 **FAIL** (F2) |

## 4. Findings

**F1 (Medium): `identity` is still not total through the packet JSON.**
- **What is wrong.**
  - `selected_fact_set.py:583` calls `packet02.render_markdown(doc)` outside the new `try` (`:578-581`).
  - `load` checks digests, but `tbs/canonical.py` `normalize_concept` does not check the types of `attributes`, `definition` or `kind`.
  - So `render_markdown` fails at `packet02.py:748` (`.items()`) or `:693` (`.strip()`).
- **Reproduction** (`f1_repro.py`, output in `f1_repro.out`):
  1. Start from `T.arms(T.example())`.
  2. Set `concepts[0]["attributes"] = []`.
  3. Recompute `concepts[0]["hash"]` with `concept_digest` and `doc["hash"]` with `packet_digest`, then write it out with `to_json`.
  4. Result: `packet02.load` accepts it, and `parse_packet` and `identity` both raise `AttributeError: 'list' object has no attribute 'items'`.
  - The same happens for attributes that are a string, an int or null, and for a definition that is an int, a list or null (`c2_probe.out` A4 to A6c).
- **Impact.** It fails closed (an exception, never a PASS). `assemble` calls `identity` only with its own rendering (`vnext_harness.py:211`), so the harness cannot reach it, as with FY1.
- **Root cause is in the product.**
  - On the same file, `python3 -m tbs verify` printed "ok sha256:6482e586…" and exited 0.
  - `python3 -m tbs render` exited 1 with this AttributeError (`tbs/cli.py:211-218`).
  - This is outside this topic; it is recorded for whoever owns `tbs/packet02.py`.
- **Fix.**
  - In `parse_packet`, check the concept field types (attributes a dict, definition and kind strings) before `render_markdown`, or put that call under the same guard.
  - Separately, have `packet02._verified` refuse such concepts.
  - Add a test and a mutant for each.

**F2 (Low): the `RecursionError` arm of the FY1 fix is untested.**
- **What is wrong.** An attribute nested 3,000 deep makes `load` raise RecursionError (`packet02.py:432`). `load`'s own `except` tuple at `:401` does not map it, so only the new clause turns it into "the packet does not load" (`c2_deep.out`). Yet mutant X1 survives with 131 tests passing (`c346_probe.out`).
- **Why P27 does not cover it.** P27 drops both arms at once, so it cannot show that this arm is guarded.
- **Fix.** Add a test with a 3,000-deep attribute (digests recomputed), and add X1 to `session09/mutate_check.py`.

**F3 (Low): `identity` and `parse_packet` raise on Python values outside JSON.**
- **Reproduction.**
  - `identity({1: "a", "schema": "tbs.sfs/0.1"}, …)` raises TypeError at `selected_fact_set.py:207` (`sorted(sfs)`).
  - A non-string key in a fact or a source raises at `:241` or `:283`.
  - `parse_packet(None, md)` raises TypeError, where `parse_markdown(None)` returns "the markdown is not text".
- **Impact.** JSON files cannot reach this, since JSON keys are strings, and the signature says `Mapping[str, Any]`. `identity` already guards its three texts at `:745`.
- **Fix.** Sort with `key=str`, or check the key types first; give `parse_packet` the same type guard as `parse_markdown`. Or state the input domain in the docstrings.

**F4 (Low, older than fixes3): `parse_packet`'s docstring overclaims.**
- **What is wrong.** The docstring (`:577`) says "each concept must have the form render_packet writes", but the code never compares `confidence`, `source` or `version`. A packet with `confidence: "high"` or `version: "one"` gets no `parse_packet` problem (`c2_probe.out` A9, A10).
- **Impact.** `identity` still fails such a packet through its byte check ("the packet JSON is not the canonical packet of the SFS"), so only the wording is wrong.
- **Fix.** Reword the docstring, or compare those three fields with what `render_packet` writes.

## 5. Commands run (exit codes)

1. `date -u` and `shasum -a 256` of the two briefs: 0.
2. `mkdir` and `ls`: 0.
3. `git rev-parse`, `git log`, `git diff --stat`, `git merge-base --is-ancestor`: 0.
4. `shasum` and `grep` of the three diffs: 0.
5. `git archive | tar`, then `git apply --check` and `git apply` ×3: 0 each.
6. `cmp` and `shasum` of the 5 files: 0.
7. `diff -rq chain tree`: 1 (records differ, as expected). `git diff --name-only`: 0.
8. `grep`, `sed` and Read of the code: 0.
9. `cp -R` to `work`, `diff -rq`, `python3 --version` (3.14.10): 0.
10. `cp -R` to `c5`, then `c5_run.sh` in the background: 0. Inside it:
    - unittest: 0
    - session 9 mutation check: 0 (74.77 s)
    - session 7 mutation check: 0 (42.40 s)
    - session 5 mutation check: 0 (42.52 s)
    - `diff -rq` afterwards: 0
11. Probe scripts:
    - `c2_probe.py`, `c2_deep.py`, `c346_probe.py`: 0
    - `f1_repro.py`: 0 (inside it, `tbs verify` exited 0 and `tbs render` exited 1)
    - `diff -rq tree work`: 0
12. `shasum` of the scratch files: 0.

All supporting files are in `/tmp/claude-501/s10rev-code/scratch/` (sha256 prefixes):
- **C1:** `c1_compare.out` `9d12ae43`, `c1_tree_diff.out` `f83dddfd`.
- **C2 / F1 / F3 / F4:** `c2_probe.py` `24889989`, `c2_probe.out` `ce4cfcf1`, `f1_repro.py` `a455beac`, `f1_repro.out` `ab5ed89b`, plus `f1_packet.json`.
- **F2:** `c2_deep.py` `7229d45c`, `c2_deep.out` `e4487105`.
- **C3, C4, C6:** `c346_probe.py` `8343439b`, `c346_probe.out` `873df084`.
- **C5:** `c5_run.sh`, `c5_times.out`, `c5_unittest.out`, `c5_mut09.out` `1352d21b`, `c5_mut07.out`, `c5_mut05.out`.

Nothing in the clean copy or the real repository was written.

## 6. Finished

`date -u` printed Fri Nov 6 14:37:10 UTC 2026.
