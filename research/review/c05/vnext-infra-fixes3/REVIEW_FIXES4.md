# REVIEW_FIXES4: narrow check of `fixes4.diff` (answers to `vnext-infra-fixes3` F1 to F4)

## 1. Verdict

**UNKNOWN.** F1, F2 and F3 are answered correctly, and the tests and both mutation checks reproduce. But the reworded `parse_packet` docstring (F4) still claims more than the code checks (FZ1, Low). No finding is High and no mandatory requirement fails, so the verdict is UNKNOWN rather than FAIL.

## 2. Provenance

- **Hashes.** `date -u` printed 14:46:46Z first. All three sha256 values matched the message: common brief `b8b31209…1c57`, `BRIEF_FIXES4.md` `c3787be1…02a0`, `fixes4.diff` `e3237e0a…dd23e8`.
- **Commit.** `git rev-parse ba8c39c HEAD` gave `ba8c39c60256d14316cce17b75717a7a9c62b83b` for both.
- **Scope of the tree.**
  - `selected_fact_set.py` against `git show ba8c39c:…`: 2 lines removed (the old source condition and the old docstring line); everything else is additions (`z5_scope_sfs.diff`).
  - `tests/test_selected_fact_set.py`: additions only (`z5_scope_test.diff`).
  - The tree's two patched files and `session10/mutate_check.py` are byte-identical to the real working tree (`cmp` exit 0 for all three).
- **Where Python ran.** Only in copies of the tree: `scratch/copy` for probes, `scratch/c5` for Z5, `scratch/mutX1` for the on-disk mutant. Afterwards `diff -rq` of the tree against `copy` and against `c5` both exited 0, and the tree has no `__pycache__` (count 0).
- **Reading rule.** I did not read `research/review/c05/session0*` or `orchestrator/state/handoff*`.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| Z1 | F1: are `parse_packet` and `identity` total through the packet JSON? Is anything sound now refused? | `z1_probe.py`: every concept field of concepts 0, 1 and 6 (the last), attribute values, an extra concept key, every top-level field, every closure field and appended concepts, each set to 21 values (including 50- and 900-deep lists and inf), digests recomputed. `z1_cases.py`: the review's exact cases. | **Probe:** `summary: {'load_refused': 1028, 'problem': 613, 'EXCEPTION': 0, 'PASS_LEAK': 0}`.<br>**Review's cases:** attributes `[]`, `'x'`, `1`, `None` give "concept 'f1': attributes must be an object with text keys"; definition `1`, `[]`, `None` give "concept 'f1': definition must be text". `identity` FAILs for each.<br>**Sound input:** the canonical packet gives `identity` PASS with problems `[]`, and all 136 tests pass. Nothing sound is refused. | PASS |
| Z2 | F2: does the deep-attribute test catch X1? | On-disk X1 in `scratch/mutX1` (`except ValueError` only), then running `test_a_deeply_nested_attribute_fails_without_raising` | **Mutant:** "RecursionError: maximum recursion depth exceeded", "FAILED (errors=1)" (`z2_mutX1.out`).<br>**Unmutated copy:** "OK".<br>**`mutate_check.py`:** its in-memory X1 is also killed by this test. | PASS |
| Z3 | F3: are non-text keys and non-text arm texts problems everywhere the review named? | `z1_probe.out`, lines starting "F3" | **Keys:** `problems` gives "SFS field names must be text" for an int top-level key, "fact 'release-now': field names must be text" for a `None` key in a fact, and "source 0 must be {document, span}" for a tuple key in a source. `identity` FAILs for each.<br>**Arm texts:** `parse_packet(None, md)`, `(pj, None)` and `(bytes, md)` each give "the packet JSON and its markdown must be text".<br>**Outside the review's list:** see FZ2. | PASS |
| Z4 | F4: is the reworded docstring right? | `selected_fact_set.py:580-585`; `z1_probe.out` "NO problem" lines | **Right:** "confidence, source and version are not compared"; the claim that it is total (as Z1 found).<br>**Wrong:** "each concept must have the field types … render_packet writes". `relations`, `constraints`, `examples` or `counterexamples` set to `""` or `{}` pass `load` and give no `parse_packet` problem (24 cases). | **FAIL** (FZ1, Low) |
| Z5 | Tests and mutants; anything beyond F1 to F4? | `z5_run.sh` in `scratch/c5`; the scope diffs from §2 | **Tests:** "Ran 136 tests in 1.337s", "OK" (131 before, plus 5 new).<br>**Session 10 check:** "survivors: 0 of 11: []".<br>**Session 9 check:** baseline "ran 136, failing []", "survivors: 0 of 46: []".<br>**Scope:** the old `parse_packet` body is unchanged as `_read_packet`. The other additions are only the imports `mock` and `concept_digest` and the test helper `repacked`. Nothing beyond F1 to F4 changed. | PASS |

**Not a finding:** the last guard (`selected_fact_set.py:597`) does not catch `IndexError`, although `load`'s own guard does (`packet02.py:401`). I found no input that reaches one.

## 4. Findings

**FZ1 (Low): the reworded docstring still overclaims a little.**
- **What is wrong.** `selected_fact_set.py:582-584` says each concept must have "the field types … render_packet writes", and names only `confidence`, `source` and `version` as not compared. But `_read_packet` (`:647-648`) checks `relations`, `constraints`, `examples` and `counterexamples` only for being empty, not for their type.
- **Reproduction.** In `z1_cases.out`: `relations={}` gives "load accepts; parse_packet []; identity FAIL", and `examples=''` gives the same. In `z1_probe.out` there are 6 "NO problem" lines for each of the four fields.
- **Impact.** None on outcomes: `identity`'s byte check fails every such packet.
- **Fix.** Either name these fields in the docstring ("checked only to be empty"), or have `_concept_type_problems` require lists for `scope`, `aliases`, `relations`, `constraints`, `examples` and `counterexamples`, with a mutant for that check.

**FZ2 (Low, older than this patch and outside the places F3 named): `parse_prose` is not total on non-text input.**
- **What is wrong.** Its docstring (`:485`) says it is "strict and total", but `parse_prose(None)` raises "AttributeError: 'NoneType' object has no attribute 'endswith'" (`z1_probe.out`).
- **Impact.** `identity` is not affected, because it guards its three texts at `:789`.
- **Fix.** Give it the same `isinstance(text, str)` guard as `parse_markdown` (`:687`), plus a test.

## 5. Commands run (exit codes)

1. `date -u`, `shasum -a 256` of the 3 files, `ls`: 0.
2. `mkdir` and `cp -R` (to `copy`, `c5`, `mutX1`): 0.
3. `z5_run.sh`: 0. Inside it:
   - unittest: 0 (1 s)
   - session 10 mutation check: 0 (17 s)
   - session 9 mutation check: 0 (82 s)
   - `diff -rq`: 0
4. `grep` and `sed` reads of the code: 0. One `grep --include=*.py` failed in zsh ("no matches found") and was not needed.
5. `z1_probe.py`, first run: it crashed in my own probe (RecursionError in its `copy.deepcopy` of a 900-deep list); exit code not captured. I fixed the probe and reran it: it printed "Z1_DONE"; exit code not captured separately.
6. `mutX1` unittest: "FAILED (errors=1)"; unmutated copy: "OK". Exit codes not captured separately.
7. `git rev-parse`, `git show` ×2: 0. `diff` ×2: 1 (differences expected). `cmp` ×3: 0.
8. `z1_cases.py`: all 12 lines printed. `diff -rq` tree against `copy`: 0. `find __pycache__`: 0. `shasum`: 0.

Supporting files in `/tmp/claude-501/s10rev-fx4/scratch/` (sha256 prefixes):
- **Z1, Z3, Z4, FZ1, FZ2:** `z1_probe.py` `026f50e4`, `z1_probe.out` `c2fb3251`, `z1_cases.py` `71f5a6c1`, `z1_cases.out` `bb955672`.
- **Z2:** `z2_mutX1.out` `3277c1e0`.
- **Z5:** `z5_unittest.out` `29d78a67`, `z5_mut10.out` `9eac7756`, `z5_mut09.out` `0de5b85c`, `z5_scope_sfs.diff` `1ea999db`, `z5_scope_test.diff` `331784fd`, plus `z5_times.out`, `z5_diff.out`, `z5_run.sh`.

Nothing in the tree or the real repository was written.

## 6. Finished

`date -u` printed Fri Nov 6 14:50:55 UTC 2026.
