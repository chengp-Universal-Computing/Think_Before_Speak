## 1. Verdict

**UNKNOWN.** The F1 fix holds under attack, F3, F4, F6 and F8 are fixed as the review proposed without breaking legal input, and the session's mutation claim reproduces (31 caught, 0 survivors). The verdict is UNKNOWN for two reasons:
- `parse_markdown`, and through it `identity`, is not total as two docstrings claim. A Clarify label of more than 4300 digits raises `ValueError` (FX1, Medium).
- The new tests miss six non-equivalent mutants of the new checks (FX2, Low).

No finding is High. No mandatory requirement fails: the C/D identity property held in every attack, and the totality defect fails closed (it raises an exception, never a wrong PASS).

## 2. Provenance

- **Start.** `date -u` printed Fri Nov 6 13:28:02 UTC 2026.
- **Hashes.** `shasum -a 256` matched all three:
  - topic brief: `3e81b5f5…bbac`
  - `fixes.diff`: `2127989b…f6a4`
  - common brief: `b8b31209…1c57`
- **Commit.** `git rev-parse HEAD` and `git rev-parse ec49e32c0d` both printed `ec49e32c0ddff04ab76c3dfb76de094213372d4c`.
- **Tree check.**
  - I ran `git archive ec49e32… | tar -x -C scratch/ref` and `git apply --check` (ok), then `git apply fixes.diff` in `scratch/ref` (exit 0). That copy is not a repository, so this wrote to no repository.
  - `diff -r scratch/ref tree` exited 0 with empty output (`tree_vs_ref.diff`, 0 bytes). I repeated it at the end: exit 0.
  - I also kept an unpatched archive, `scratch/base`, for the comparisons.
- **What the patch touches.** Five files: `selected_fact_set.py`, `vnext_harness.py`, the two test modules, and the new `research/experiments/C05/session09/mutate_check.py`. It adds no root-level `.py` file. `find` counted 0 `__pycache__`/`.pyc` in the tree at the start and at the end; every run used `-B`.
- **Reading rule.** I did not read `research/review/c05/session0*` or `orchestrator/state/handoff*`. I read `research/review/c05/vnext-infra/REVIEW.md` and `attack_identity.py`, which the brief allows.
- **Python.** 3.14.10, unicodedata 16.0.0.
- **Mutants.** All mutants were applied to `scratch/mutcopy`, a copy of the tree, and restored after each. `diff -r -q tree mutcopy` exited 0 at the end.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| X1 | Tests | `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness`; `tests.test_packet02` (the only `test_packet02*.py`) | "Ran 129 tests in 1.099s", OK, exit 0. Base ec49e32: "Ran 116 tests", OK. `-v`: 129 "ok" lines, every new test present. packet02: "Ran 50 tests in 2.720s", OK | PASS |
| X2a | The review's V2 faults rerun | `scripts/x2_attack.py` §A, the same five fake `render_markdown` faults as `attack_identity.py` V2 | Each gave "identity FAIL; assemble raised HarnessDefect", with "arm D markdown:" problems: 9, 1, 9, 2, 1 | PASS |
| X2b | Try to break `parse_markdown` | x2_attack §A (more faults) and §B (fuzz); `selected_fact_set.py:643-721` | (1) Further faults all gave identity FAIL and HarnessDefect: CRLF, U+2028 plus a forged sentence, role/status swapped, status changed, blocks swapped and renumbered, certainty moved, upper-case hash, NBSP in a prefix, trailing space on a heading, ZWSP, question moved to f6, a space on a separator line, an HTML comment. (2) Fuzz: "89856 non-canonical texts tried; accepted 0; exceptions 0". (3) By reading, every character of every line is either an exactly-checked literal or a field compared with `rendered_facts`, and the status line is tied to the Clarify section. So a clean read-back with the packet's hash means the canonical text. A delivered text that is not canonical also fails the byte check (`:752-753`) | PASS |
| X2c | Is the parser total? | x2_attack §C; one-liner (FX1) | "20000 texts, exceptions 0". But a Clarify label of 4301 or 5000 digits raises `ValueError: Exceeds the limit (4300 digits)…` in `parse_markdown` **and** `identity` | **FAIL** (FX1) |
| X3 | F2 left undecided? | prereg `:757-759`; `selected_fact_set.py:38-40, 639-640`; `tests/test_selected_fact_set.py:895`; `scripts/x4_legal_diff.py` | Item 18 is "Refuse them, or accept them as part of the format". The code still accepts such statements, as at ec49e32. 3000 random legal sets, including markdown-shaped statements, gave "PASS 3000; FAIL 0" in base and tree with identical output (diff exit 0). The docstrings defer the receiver question to item 18. The test pins PASS and says "not decided here". Arm D is still delivered as markdown (item 19 untouched). Nothing refuses or re-renders such statements | PASS |
| X4a | F3 | `vnext_harness.py:189-190`; test | A task id that is not a slug raises `HarnessDefect` before any other check. Side effect: an SFS that is not an object, with a bad task id, is now a HarnessDefect (the intended "first") | PASS |
| X4b | F4 | `scripts/x4_cli.sh` → `x4_cli.out`, base against tree | (1) `--expect` without `--verify`: base exit 0, silent; tree exit 2, "--expect needs --verify". (2) Symlink: base traceback; tree JSON FAIL, exit 1. (3) Mode-000 file: base `PermissionError` traceback; tree JSON FAIL, exit 1. (4) Beyond F4: `--verify ''` changed (FX3) | PASS (FX3) |
| X4c | F6 | `vnext_harness.py:97-100, 105-120, 194-196`; x4_legal_diff; x4_cli | Forged ids raise HarnessDefect (test). Legal ids (`sub/a b.md`, `日本語.md`, `x[1].md`, NFD `café.md`) assemble in both trees ("documents 6"). The CLI `arms` reports a bad id as `input_error` (FX4). Arm A's text is unchanged (X4e) | PASS (FX4) |
| X4d | F8, and its scope | Python loop over every code point → `x4_f8_scope.out` | `isalnum` and L/M/N differ on 2501 code points, all marks (Mn 2020, Mc 468, Me 13). No other code point changes | PASS |
| X4e | Pinned values, arms byte for byte | `scripts/x4_pinned.py`, `scripts/x4_many.py`, base and tree | Both trees print the same: (1) digest `sha256:0b62a46d…c2c0`; (2) assignment `sha256:d1546a9d…b91d`, first row t06 `['C','D','A','B']`; (3) arm hashes A `4efba6b0…` (259 chars), C `3ef4a0c0…` (610), D `12579407…` (954); (4) packet JSON `304528e6…`; (5) full record `5813c270…`. Sets with (plain, missing) facts (8,2), (9,3), (0,12), (20,5), (98,3): PASS in both | PASS |
| X5 | Mutants | `python3 -B …/session09/mutate_check.py`; `scripts/own_mutants.py`; `scripts/survivor_probe.py` | Session: "baseline: ran 129, failing []", "survivors: 0 of 31: []", "restored: ran 129, failing []", exit 0, 57.216 s. Its snippets are aimed where its names say; none is equivalent (all caught). Mine: "survivors: 11 of 15" (FX2) | PASS (gaps in FX2) |
| X6 | Gate safety | patch greps; `find`; FIFO timing on the copy | Added lines have no network, git, credential or subprocess code (the only grep hit is the comment "# F8: whole tokens"). Every write is in a `TemporaryDirectory`. FIFO test: real code "Ran 1 test in 0.004s"; under M18, "FAILED (failures=2)" in 20.022 s with `'accepted' != 'not a regular file: tasks/pipe'`, so the guard releases the reader and nothing hangs. `mutate_check.py` lives outside `tests/` and only reads the sources | PASS |
| X7 | Claims | the changed docstrings and comments | Mostly exact. Not exact: "total" (FX1); `input_error` against a refused id (FX4); "made first", and HarnessDefect's list (FX5) | **FAIL** (FX1, FX4, FX5) |

## 4. Findings

### FX1 (Medium): `parse_markdown`, and so `identity`, is not total

**What.**
- `selected_fact_set.py:620` accepts a label `f[1-9][0-9]*` of any length.
- `:713` converts it with `int(label[1:])`. Python refuses to convert strings of more than `sys.get_int_max_str_digits()` digits; that limit printed 4300 here.
- Two docstrings claim totality: `:33-35` ("a strict, total parser (``parse_markdown``…") and `:629` ("Strict and total, like ``parse_prose``").

**Reproduction.**
```
cd TREE && python3 -B -c "import sys; sys.path.insert(0,'.')
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, arms
p,j,md = arms(example()); S.identity(example(), p, j, md.replace('- [f7] ', '- [f1'+'0'*4300+'] '))"
```
This printed `ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 4301 digits…`, exit 1. In `x2_attack.out`, 4300 digits return with a problem; 4301 and 5000 raise.

**Impact.** It fails closed: an exception, never a PASS. `assemble` reads back only its own rendering, so the defect cannot be reached there. It does break the stated contract for any caller that passes a delivered text.

**Fix.** Compare labels without `int`:
```
order = [(len(l), l) for l, _q in questions]
if order != sorted(set(order)): ...
```
This works because the labels have no leading zeros. Alternatively, bound the regex to `f[1-9][0-9]{0,5}`. Add a test with a 5000-digit label.

### FX2 (Low): the new tests miss six non-equivalent mutants of the new checks

**What.** 11 of my 15 mutants survive. Six of them are shown non-equivalent: under each mutant, `survivor_probe.py` printed "accepted True" for a crafted input, and the real code printed False.
- **O1:** line 2 (the blank after the title) is not checked. A free sentence there is accepted.
- **O2:** an empty Clarify section is accepted. For a ready set, `needs_clarification` plus an empty Clarify section is accepted.
- **O3:** any name starting with `fact ` is read as no key. `### fact 99 \`f3\`` is accepted.
- **O9:** the status line's prefix is not checked. `- STATUS: Current` is accepted.
- **O10:** the role line's prefix is not checked. `- ROLE: essential` is accepted.
- **O13:** only Mn marks count as word characters. `occurs('क', 'कि x')` becomes True (U+093F is Mc). The tests use only U+0301 (Mn).

Also:
- **O6 is not equivalent.** Make mode catching only `ValueError` would print a traceback for an unreadable file, which is the review's own F4 example (the base output in `x4_cli.out` shows that traceback). No test makes an unreadable file.
- **The rest:**
  - O5 is in the older value-side logic of `occurs`.
  - O7 (the task-id check moved after the intent and context) changes only which HarnessDefect message comes first.
  - O8 (reading back the canonical markdown instead of the delivered one) has the same outcome, because of the byte check.
  - O15 differs only for `--expect ""`.

**Reproduction.** `scripts/own_mutants.py` → `x5_own_mutants.out`; `scripts/survivor_probe.py`. The driver of the probe was inline; its output is quoted above.

**Fix.** Add these cases to `test_markdown_that_is_not_in_the_layout_is_refused`:
- a free line in place of line 2;
- a ready set with `needs_clarification` and an empty Clarify section (words "lists no question");
- `### fact 99 \`f3\``;
- `- STATUS: Current` and `- ROLE: essential`.

Also add `occurs` cases with an Mc mark and an Me mark, and a CLI case with a mode-000 file (skipped when run as root).

### FX3 (Low): behaviour changed beyond F4 for `--verify ''`

**What.** `if args.verify:` became `if args.verify is not None:` (`vnext_harness.py:517`).

**Reproduction (`x4_cli.out`).** `manifest DIR --verify ''`:
- base: made a manifest, exit 0;
- tree: printed `"cannot be read: : Is a directory"`, exit 1.

The new behaviour is defensible, but it is neither documented nor tested.

**Fix.** Record it with F4 and add a test, or restore the old behaviour.

### FX4 (Low): one fault, two classifications

**What.**
- `assemble` raises `HarnessDefect` for a document id outside the domain (`:194-196`; the HarnessDefect docstring at `:148`).
- The CLI `arms` goes through `load_context`, which raises a plain `ValueError` (`:100`). The CLI therefore reports `"kind": "input_error"` (`:480-481`).
- The module docstring defines `input_error` as "a file that cannot be read" (`:31-32`), but this file can be read; its id is refused.

**Reproduction.** In `x4_cli.out`, `arms … --context badctx` (a file named `' lead.md'`) gives `"kind": "input_error"`. Both kinds stop a run.

**Fix.** Raise `HarnessDefect` from `load_context` for a refused id, or document `input_error` as "cannot be read or is refused".

### FX5 (Low): wording

**What.**
- `assemble`'s docstring says both session-9 checks are "made first" (`:187-188`). The context check comes after the frozen-intent check (`:191-196`).
- `HarnessDefect`'s docstring (`:148-149`) names "a document id … outside the text domain" but not the other two refusals of `context_problem`: a context that is not a mapping, and a document that is not text.

**Fix.** Write "made before the SFS checks", and list the three context refusals.

## 5. Commands run (exit codes)

1. `date -u; shasum -a 256` of the 3 files: 0.
2. `git rev-parse HEAD`, `git rev-parse ec49e32c0d`, `git log --oneline -3`, `mkdir` of the scratch directory: 0.
3. `git archive … | tar -x -C scratch/ref`, `git apply --check`, `git apply`, `diff -r ref tree`: all 0.
4. Grep of the patch's file headers; `find` for pycache: 0. The zsh glob `*.py` printed "no matches found", so there is no root-level `.py` file.
5. Reads of the briefs, the patch, REVIEW.md, attack_identity.py, the changed code, `packet02.py:142-211, 355-374, 640-794`, and prereg `:755-760`.
6. Module tests in the tree, the `-v` run, and `tests.test_packet02`: 0, 0, 0. `git archive` to `scratch/base` and its module tests: 0.
7. `show_arms.py`: 0. `x4_pinned.py` and `x4_many.py`, each in base and tree: 0.
8. `mutate_check.py` (background): 0. `x2_attack.py`: 0. `own_mutants.py`: 0 (each mutant's run exited 0 or 1, as listed). The category loop: 0.
9. First CLI attempt in zsh: **nothing ran**, because zsh did not word-split `$H`. Every command gave exit 127, and the hash extraction raised `JSONDecodeError`. Then `bash scripts/x4_cli.sh`: 0.
10. FIFO timing on the copy (inline): 0. `x4_legal_diff.py` in base and tree: 0; diff of the two outputs: 0.
11. X6 greps, final `find`, `diff -r -q ref tree`, `shasum` of the patch (unchanged): 0.
12. FX1 one-liner: 1 (the expected `ValueError`). Survivor probe driver: 0. Line-number grep: 0.

**Scratch files to copy** (`/tmp/claude-501/s09rev-fixes/scratch/`):
- `tree_vs_ref.diff`
- `x1_modules.txt`, `x1_modules_verbose.txt`, `x1_packet02.txt`
- `x2_attack.out`, `x4_pinned.out`, `x4_many.out`, `x4_f8_scope.out`, `x4_cli.out`
- `legal_base.out`, `legal_tree.out`, `legal_diff.txt`
- `x5_session_mutants.out`, `x5_own_mutants.out`
- `scripts/` (`show_arms.py`, `x2_attack.py`, `x4_pinned.py`, `x4_many.py`, `x4_cli.sh`, `x4_legal_diff.py`, `own_mutants.py`, `survivor_probe.py`)

**Do not copy** `base/`, `ref/`, `mutcopy/` (whole trees) or `cli/` (CLI fixtures).

## 6. Finished

The last `date -u` read was Fri Nov 6 13:44:54 UTC 2026. I wrote this reply right after it, before the 14:08Z deadline.
