# REVIEW_FIXES2: narrow fresh check of `fixes2.diff` (FX1 to FX5), topic `vnext-infra-fixes`

## 1. Verdict

**UNKNOWN.** `fixes2.diff` answers FX1 to FX5 correctly. Every named mutant now fails a test and the docstrings and comment match the code. But the brief's question "and so `identity`" is not PASS: a packet JSON holding a 5001-digit integer still makes `identity` raise `ValueError`. That path existed before this diff and is outside FX1 (FY1, Low). If Y1 is read as covering `parse_markdown` only, every check is PASS.

## 2. Provenance

- `date -u` at the start printed 14:00:46Z. All four sha256 values matched the message: BRIEF_FIXES2 `30b7092d…`, fixes.diff `2127989b…`, fixes2.diff `75977732…`, common brief `b8b31209…`.
- `git rev-parse ec49e32c0d` printed `ec49e32c0ddff04ab76c3dfb76de094213372d4c`.
- I archived that commit into `scratch/ref`, ran `git apply --check` and then `git apply` for fixes.diff and then fixes2.diff, and ran `diff -r scratch/ref` against the given tree: exit 0, identical.
- I did not read `research/review/c05/session0*` or `orchestrator/state/handoff*`. I read the fix check `REVIEW.md` for FX1 to FX5, which the brief allows, and ran a copy of its `scripts/own_mutants.py` (same sha256 prefix `afb72c66b18c7c7a12f0`).

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| Y1a | `parse_markdown` total (FX1) | `scripts/y1_attack.py` → `y1_attack.out` | Clarify labels of 4302, 5001 and 100002 characters return the problem "names f111…, which is not a concept read here", and `identity` gives FAIL. `f0`, `f01`, an Arabic-Indic digit, `F7`, `f-1` and `f7 ` each return problems. "fuzz texts 20000, exceptions 0". `grep "int("` on the module finds only the comment at `:713` | PASS |
| Y1b | Clarify order and repeat check | same script; `y1_identity.out` | "clarify sequences 84, order-flag mismatches 0" against a repeats-over-all-labels / order-over-known-labels oracle. "non-canonical texts read without a layout problem 495; of them identity PASS 0". Both Clarify swaps the parser accepts give `identity` FAIL | PASS |
| Y1c | `identity` total | `y1_attack.out` §D; traceback one-liner | A 5001-digit integer in the packet JSON raises `ValueError: Exceeds the limit (4300 digits)…` via `selected_fact_set.py:579` → `tbs/packet02.py:392` | **FAIL** (FY1) |
| Y2 | O1, O2, O3, O6, O9, O10, O13 now caught | review's `own_mutants.py` on copy `scratch/mut` → `y2_own_mutants.out` | Each named mutant fails a test; O5, O7 and O15 are caught too. "survivors: 1 of 15", the survivor being O8, which the review showed equivalent. Baseline and restored both `(0, '129', [])`; `diff -r -q tree mut` exit 0 | PASS |
| Y3a | FX3 test and comment (`vnext_harness.py:521`) | `scripts/y3_cli.py` → `y3_cli.out` | `manifest DIR --verify ''` gives exit 1 with "cannot be read: : Is a directory"; make mode on the same directory gives exit 0. The test's premise holds and mutant F5 is caught | PASS |
| Y3b | FX4 docstring (`:31-35`) | `y3_cli.out`; `:92-104`, `:482-486` | A refused id `' lead.md'` gives `"kind": "input_error"`, as now documented. A symlink also gives `input_error` ("symbolic link refused: l.md"), which the definition does not name | PASS (FY2) |
| Y3c | FX5 docstrings | `vnext_harness.py:150-153`, `:190-200`, `:107-121` | The code order is slug (:193), intent (:195), context (:198), driver fields (:201), SFS checks (:205), as the docstring says. `context_problem` has exactly the three refusals now listed | PASS |
| Y3d | New test comments | `tests/test_selected_fact_set.py:785-792, 891-904`; unicodedata | U+0903, U+0488 and U+0301 printed `['Mc', 'Me', 'Mn']`. The `""` words case is meaningful: the helper requires a problem or a facts/intent difference, plus `identity` FAIL | PASS (FY3) |
| Y4a | Named test modules | `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness` | "Ran 129 tests in 1.136s", OK, exit 0 | PASS |
| Y4b | Mutation check | `python3 -B research/experiments/C05/session09/mutate_check.py` → `y4_mutate.out` | "baseline: ran 129, failing []", "survivors: 0 of 45: []", "restored: ran 129, failing []", `_concept_lines restored: True`; exit 0, 1:13.12 wall. It mutates in memory only | PASS |
| Y4c | Nothing beyond FX1 to FX5 | read `fixes2.diff:1-225` | The only code change is `selected_fact_set.py:713-716` (FX1). The rest is docstrings and a comment (FX3 to FX5), test cases inside existing methods (count unchanged at 129) and `mutate_check.py` entries | PASS |

## 4. Findings

**FY1 (Low): `identity` is still not total, through the packet JSON argument.** This existed before the diff and is not in fixes2.diff's scope.
- `packet02.load` catches only `json.JSONDecodeError` (`tbs/packet02.py:392-394`), yet its docstring says it raises `PacketError`.
- `json.loads` raises a plain `ValueError` for an integer of more than 4300 digits, and `parse_packet` catches only `PacketError` (`selected_fact_set.py:578-581`).
- It fails closed. `assemble` calls `identity` only with its own rendering (`vnext_harness.py:211`), so the harness cannot reach it.
- Reproduction (in the tree): `p,j,md = arms(example())`, then `S.identity(example(), p, j.replace('"schema"', '"x": 1'+'0'*5000+', "schema"', 1), md)` gives `ValueError`.
- Fix: in `parse_packet`, catch `(packet02.PacketError, ValueError, RecursionError)`, or have `packet02.load` map any `ValueError` from `json.loads` to `PacketError`. Add a test.

**FY2 (Low): the `input_error` wording is still incomplete.** `load_context` also refuses symbolic links ("symbolic link refused: l.md", reported as `input_error`). The module docstring (`:31-35`) names only unreadable files and refused file names.
- Fix: write "a file that cannot be read or that `load_context` refuses (a symbolic link, or a document id outside the text domain)".

**FY3 (Low): the mode-000 case is silently skipped.** In `test_vnext_harness.py`, the O6 case sits under `if not os.access(...)`. A run where the file stays readable, such as one as root, reports OK without running it, and nothing is reported as skipped. The fix check asked for an explicit skip.
- Fix: move the case into its own test with `self.skipTest(...)` in the else branch.

## 5. Commands run (exit codes)

1. `date -u` and `shasum -a 256` of the 4 files: 0.
2. `mkdir` of scratch, `ls`, `wc`: 1. `wc` refused the `scripts/` directory, so the grep in the same chain did not run; no effect.
3. grep and read of `REVIEW.md`: 0.
4. The two named test modules: 0.
5. `mutate_check.py`, run in the background: 0.
6. `git rev-parse`, `git archive | tar`, `git apply --check` and `git apply` ×2, `diff -r`: 0.
7. `y1_attack.py`: 0.
8. `cp` of the script and the tree, `own_mutants.py` on the copy, `diff -r -q`: 0.
9. `y1_identity.py`: 0.
10. `y3_cli.py`: 0.
11. greps and `sed` reads: 0, except one `sed` "unterminated regular expression", which I replaced with a Read.
12. Traceback and unicodedata one-liner: 0.

Supporting files are in `/tmp/claude-501/s09rev-fx2/scratch/`:
- outputs: `y1_attack.out`, `y1_identity.out`, `y2_own_mutants.out`, `y3_cli.out`, `y4_mutate.out`, `y4_unittest.out`
- scripts: `scripts/y1_attack.py`, `scripts/y1_identity.py`, `scripts/y3_cli.py`, `scripts/own_mutants.py`

Nothing in the tree or the real repository was written.

## 6. Finished

`date -u` printed Fri Nov 6 14:05:58 UTC 2026.
