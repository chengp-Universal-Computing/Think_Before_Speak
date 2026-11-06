# Findings of the second fresh-context check (the fixes), Cycle 05 session 5, saved verbatim

The checker's final reply, saved by the session. Brief: `BRIEF.md` in this folder, hashed with the
four files and `fixes.diff` at 09:24:19Z (`research/experiments/C05/session05/fixcheck_brief_hashes.txt`).
Agent-tool figures: 395,435 ms, 23 tool uses, 106,264 tokens. Its scratch scripts stayed in its
temporary copy and are not committed. The answers are in `research/experiments/C05/session05/README.md` §11.

---

I found 7 problems (G1 to G7), none high severity. The answers are Q1 **FAIL** (F7, plus F8 can be bypassed), Q2 **FAIL** on the brief's wording but PASS on its core questions, and Q3 **PASS**, with whether the F18 mutants are now killed left UNKNOWN. I worked only in `/tmp/claude-501/c05s05-fixcheck`, made no edits under `/Users/user/Think_Before_Speak`, and used no network, git, models or subagents. The last `date -u` I read was 09:29:49Z, before the 09:40Z deadline.

## Commands run (from the copy's root)
- `python3 -m unittest tests.test_selected_fact_set tests.test_vnext_harness > scratch/tests.txt 2>&1` gave **`Ran 94 tests in 0.982s` / `OK`**, exit 0.
- Four probe scripts, each run as `python3 scratch/NAME.py > scratch/NAME.txt 2>&1`:
  - `g.py`: attacks on the new rules, identity, Unicode handling and the Williams design.
  - `g2.py`: a fuzz, the CLI `--task` and the manifests.
  - `g3.py`: the first checker's F1 to F10 attacks re-run.
  - `g4.py`: timing of the grounding check.
- Greps of the diff and the tests.

## Answers

| # | Question | Answer |
|---|---|---|
| 1 | Does each change answer its finding? | **FAIL**: F7 is not fixed (G1), and the F8 rule can be bypassed (G2). The rest PASS, F9 and F12 with low notes (G3, G4). |
| 2 | New holes | **FAIL** on the brief's wording: two functions crash on wrongly typed input (G5, G6) and the new value rule can be escaped (G2). **PASS** on the core: no valid set failed to render or failed its own identity check, and no pair of differing arms passed. |
| 3 | Tests | **PASS** with gaps (see Q3). Whether F18's surviving mutants are now killed is **UNKNOWN**: I did not re-run the mutation analysis. |

**Q1 evidence, per finding:**
- **F1 to F4:** `g3.txt` shows the sender/receiver, JSON-only fields, attribute order and closure attacks each now FAIL, while the canonical arms still PASS. Byte-for-byte `identity` works.
- **F5:** covered by `test_a_malformed_attribute_fails_without_raising`.
- **F6:** a 20,000-step chain returns `[]`, with no `RecursionError` (but see G7).
- **F10:** a span holding LF, TAB and `[[x]]` is accepted. The other parts of F10 were left as founder choices: `key` and `value` are still required fields, and `unknown` still goes only with `missing`.
- **F11:** duplicate sources are refused, by test.
- **F12:** Cf characters are refused (see G4).
- **F13:** reordered `arms` are detected, and a wrong registered hash is reported.
- **F14:** for k = 1 to 9 arms, with tasks a multiple of the design's rows, every row is a permutation and both slot balance and carryover balance hold. With 7 tasks and 4 arms the imbalance is shown, as the docstring says.
- **F15 and F16:** pass by test.
- **F19:** `--task t01` exits 0; `--task t99` exits 1 with `"the SFS is for task 't01', not 't99'"`.

**Q2 evidence:**
- A fuzz of 3,000 random sets built from adversarial pieces gave 440 valid sets, all PASS, with no crash.
- These also PASS: 1,000 facts; a 200,000-character statement; one key used for both a current and a historical fact (duplicate concept names in arm D); keys `f1`, `f2`, `#`, `` `x` ``, `|`, `<b>`, `Fact 1`; intents equal to a role sentence, `Ask: y` or `- from: a to: b`.
- I found no new rule that contradicts the module docstring.

## Findings

**G1 (medium). F7 is not fixed: its reproduction still passes.** `selected_fact_set.py:268-269` and `:290-295`, with `_grounded` at `:306-319`.
- Reproduction (`g.py`): an essential, current fact "The release date is 2026-12-01." with `source: []` and `derived_from: ["api"]`, where `api` has a source.
- Output: `F7 repro problems: []`, with the context given.
- Why: before the fix, every non-missing fact already needed a source or a `derived_from`, and cycles were refused. So any derivation chain already ended at a sourced fact or a missing one. The new grounding rule only adds a refusal of derivation from missing facts.
- The docstring now says derived values are not checked, so this is a documented choice, not a fix.
- Fix: allow an empty source only for `role: inference`, as F7 proposed. Otherwise, put the reproduction in the founder's approval package as an explicit open choice.

**G2 (medium). The new value-in-a-cited-span rule (the F8 fix) is skipped by adding any `derived_from`.** `selected_fact_set.py:270-273`.
- Reproduction: statement "Kim reviews the fix.", value `Kim`, span "Dana reviews the fix.", `derived_from: ["api"]`.
- Output: `[]`. The same fact without `derived_from` is refused: `value must occur verbatim in at least one cited span`.
- This matches the docstring's wording ("and no derived_from"), but it means a sender can escape the rule at will.
- The match is also a plain substring test: value `2` is accepted against the span "The release date is 2026-11-10." (output `[]`).
- Fix: apply the rule to every fact that has a source unless its role is `inference`. Consider matching at word boundaries for short values.

**G3 (low). The F9 fix is partial: keys are not Unicode-normalised.** `key_form`, `:163-165`.
- Reproduction: `café owner` written precomposed (NFC) and decomposed (NFD), both current.
- Output: `NFC/NFD current dupes: []`. A key written with a no-break space (U+00A0) is correctly folded.
- Fix: `" ".join(unicodedata.normalize("NFKC", key).casefold().split())`, or refuse non-NFC text in the domain.

**G4 (low). The Cf rule both refuses legitimate text and misses other invisible characters.** `:143-144`. It is consistent with the docstring, which names category Cf.
- Refused, though legitimate: Persian text with a zero-width non-joiner (U+200C), emoji sequences with a zero-width joiner (U+200D), and the soft hyphen (U+00AD).
- Accepted, though invisible: variation selectors U+FE0F and U+E0100 (Mn), the combining grapheme joiner U+034F (Mn), the Hangul fillers U+3164 and U+115F (Lo), the braille blank U+2800 (So) and private-use U+E000 (Co). Each gives `problems: []` inside a key.
- So F12's concern (text hidden from human reviewers) remains for these.
- Fix: a founder choice. Either refuse Unicode default-ignorable code points plus Co and Cn, or allow ZWNJ and ZWJ between letters.

**G5 (low). `identity` crashes instead of returning FAIL when an arm text is not a string.** `parse_prose`, `:439`.
- Output: `identity prose None CRASH AttributeError 'NoneType' object has no attribute 'endswith'`.
- Non-JSON and wrongly shaped packet JSON (`not json`, `[]`, `{}`, `null`, `7`, 100,000-deep nesting) all FAIL cleanly.
- Fix: return FAIL in `identity` unless all three arm texts are `str`.

**G6 (low). `verify_manifest` has two type holes.** `vnext_harness.py:262-263` and `:255-257`.
- `bytes: true` is accepted because `bool` is an `int` and `True == 1`. For a 1-byte file with the hash recomputed: `bytes true ... no expected: []`. With the registered hash it is caught: `["the manifest's hash is not the registered one"]`.
- A manifest that is a JSON list crashes: `CRASH AttributeError 'list' object has no attribute 'get'`. The CLI's `--verify` can load such a file.
- Fix: `type(f["bytes"]) is int and f["bytes"] >= 0`, and return a problem when `manifest` is not a Mapping.

**G7 (low). The fix adds quadratic time.** `_grounded`, `:309-318`.
- The fixpoint loop needs one pass per chain step when facts are listed against derivation order. `g4.txt`:

| Facts in chain | Forward order | Reversed order |
|---|---|---|
| 1,000 | 0.02 s | 0.23 s |
| 2,000 | 0.07 s | 0.90 s |
| 4,000 | 0.27 s | 3.58 s |

- The forward times also grow faster than linear. `ids.count` at `:197` is quadratic, but it predates the fixes.
- The results are correct; only the time grows. F6's long chains now cost time instead of hitting the recursion limit.
- Fix: compute grounding in the post-order of the cycle DFS (linear), and use `collections.Counter` for duplicate ids.

## Q3: the tests
- **Names:** each new test does what its name says, from my reading of `fixes.diff` lines 533-930. The faulty-renderer test monkeypatches the module's renderers and restores them in `finally`.
- **Coverage gaps (low):**
  - `test_the_design_rows` checks only the row count and that each row is a permutation, not carryover. `test_carryover_is_balanced_as_well` covers 2, 3, 4 and 6 arms, not odd counts of 5 or more. My run covers 1 to 9.
  - The F18 controls leave out `scope` (part of M2) and `imports` (part of M3).
  - No test pins G2 or G3.
- **Hygiene:** a grep of both test files for network, git, credential, time and environment work found none. The tests write only inside `tempfile.TemporaryDirectory()` blocks.
- **Machine dependence:** `test_an_unreadable_directory_is_refused_not_skipped` needs POSIX permission bits to be enforced. It is skipped only for root, so it would fail on a filesystem that ignores mode bits.

Everything is in `/tmp/claude-501/c05s05-fixcheck/scratch/`: the probe scripts `g.py`, `g2.py`, `g3.py` and `g4.py`, their `.txt` outputs, and the unit test output in `tests.txt`.
