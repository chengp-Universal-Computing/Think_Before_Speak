# EXP-0026: det_v2p, a portable port of det_v2 for the extension's offline checker

- Session: runner session 29, Cycle 2, implementation phase (2026-11-03, from 21:45Z).
- Model calls: none. Subagents: one read-only code reviewer (157,414 tokens; see "Review").
- Status: **the Python port equals its control on every text checked; the JavaScript is unrun.**

## Question

ADR-0004 section 4 wants the extension's offline checker to use det_v2's rules, exported from
Python as data and interpreted in JavaScript. det_v2 (`tbs/candidates/elicitation_det_v2.py`) is
written as Python regexes. Session 28 counted 7 of its 8 module-level regexes outside the portable
subset (`tbs/portable_regex.py`): 15 `\b`, 8 `\w`, 7 `\s`, 3 lookbehinds, 3 negative lookaheads and
3 uses of `re.I`. Their meaning differs in JavaScript on non-ASCII text. Can det_v2 be rewritten so
that the same steps run in both languages, with exactly det_v2's output?

## What was built

- `tbs/candidates/elicitation_det_v2p.py` (candidate `det_v2p`; control `det_v2`, which is unchanged).
  - It uses **no regular expressions** (checked by `tests/test_det_v2p.py`). Each det_v2 pattern is
    rewritten as character and token steps that reproduce the regex's backtracking order.
    - Literal alternations become ordered lists, with an optional suffix tried before its absence.
    - Lazy filler words (`{0,4}?`, `{0,2}?`) are tried fewest first.
    - `\b` is a function of the characters on either side.
    - `re.finditer` becomes a scan from the end of each match.
  - **Character tests follow Python.** `\w` is `str.isalnum()` or "_", `\d` is
    `str.isdecimal()`, and `isalpha` and `isupper` are used as they are.
    - Above U+007F they are looked up in code-point ranges frozen from this Python (3.14.10,
      Unicode 16.0.0). The tables are `tbs/candidates/det_v2p_unicode.json`, 18 KB, with 767,
      675, 655 and 70 ranges.
    - The JavaScript reads the same tables, so neither side depends on its runtime's Unicode data.
    - A test checks that the tables equal this Python's tests on every code point. It is skipped
      on a Python with other Unicode data.
    - For the record: in this Python `isalnum`, `isalpha` and `isdecimal` equal the categories
      L|N, L and Nd above U+007F. One character's `isupper` accepts 1,832 Lu, 16 Nl and 104 So
      characters, which is the Uppercase property.
  - Three differences from det_v2 are by design:
    - The 23 other characters Python treats as whitespace (`OTHER_SPACE`, among them U+00A0 and
      U+2028) become a plain space first.
    - Case folding is ASCII.
    - The tables stay at Unicode 16.0.0, while det_v2 follows the running Python's Unicode data.
  - `RULES` holds everything the JavaScript reads: det_v2's 22 word sets (exported sorted) and 2
    ordered lists, the expanded alternatives, the question texts and the Unicode tables. Every
    rule literal is ASCII (tested).
- `extension/det_v2p.js`: a line-by-line transcription, with no regular expressions either
  (tested). Every Python step has a JavaScript function of the same name in camelCase (tested by
  name). Strings are arrays of code points, so indexes mean the same as in Python.
- The popup's **Check my request offline** action is enabled. It reads the focused box with
  `chrome.scripting.executeScript` and lists the questions in the popup, without changing the
  page. A "check text pasted here" box does the same for pasted text. The popup labels the
  checker as a weak baseline (F1 0.29 on v3, EXP-0007).
- `tests/js/det_v2p_parity.js` and the fixture `tests/js/det_v2p_cases.js` (415 cases with
  det_v2p's Python output) are for any JavaScript engine. `tests/test_det_v2p.py` runs them only
  when `TBS_JS_ENGINE` is set. The elicitation gate's holdout texts are left out of the fixture.

## Method

`research/experiments/exp_0026_det_v2p_parity.py` compares `elicit(text)` of det_v2 and det_v2p:
the sentences, then every ambiguity's kind, span, sentence index and question. The groups are:
1. every committed elicitation benchmark text (texts only, no gold): v1 (32), holdout v1 (16),
   v2 (60) and v3 (60);
2. 52 hand-written shared cases, one rule or backtracking corner each;
3. 5,000 random ASCII texts made from the rules' own words (seed 26);
4. 5,000 structured random texts, made of clauses shaped like the decision, limit, vague and
   pronoun patterns, with perturbations at their boundaries;
5. 11 non-ASCII texts (the 11th, a letter assigned in Unicode 15, was added after the review).

Then eight mutations, each breaking one step of det_v2p, check that the comparison is not vacuous.

```
python3 -m research.experiments.exp_0026_det_v2p_parity --random 5000 --seed 26 --mutations --out research/experiments/EXP-0026/results.json
```

## Results (`EXP-0026/stdout.txt`, `EXP-0026/results.json`)

| Group | Equal | det_v2 ambiguities | Question forms reached |
|---|---|---|---|
| Benchmark texts | 168 / 168 | 63 | 13 of 15 |
| Shared cases | 52 / 52 | 70 | 14 of 15 |
| Random ASCII | 5,000 / 5,000 | 7,465 | 14 of 15 |
| Structured random | 5,000 / 5,000 | 3,873 | 10 of 15 |
| Non-ASCII | 9 / 11 | 13 | 7 of 15 |

- The checked groups (1 to 4) reach all 15 question forms, the rarest 92 times ("more/less"
  without a target).
- `split_sentences` equals det_v1's on groups 1 to 4.
- **Non-ASCII.** The 2 differing texts differ only in sentence text: U+00A0 and U+2028 show as a
  space. Their ambiguities are equal, and the ambiguities are equal on all 11 texts.
- The results above are from the final port, which uses the frozen Unicode tables. Before the
  review, the same command gave the same counts on groups 1 to 4 and 8 of 10 on group 5.
- **The first port used ASCII word characters.** On non-ASCII text it missed "the café budget"
  and flagged "QUIPE" in "ÉQUIPE". Matching Python's Unicode `\w`, `isalpha`, `isupper` and `\d`
  fixed both. The mutation "word characters ASCII only" now changes 36 texts.
- **Mutations.** Each mutation was run on the 168 benchmark texts, the 52 cases, and 1,500 texts
  from each random group (3,220 texts).

  | Mutation | Texts that differ |
  |---|---|
  | Verb list without "like" | 4 |
  | Word boundary always true | 446 |
  | Word characters ASCII only | 36 |
  | Context phrases without "the usual" | 15 |
  | No `-ish` rule | 86 |
  | No name actors | 50 |
  | Limit fillers tried most first (greedy instead of lazy) | 6 |
  | Acronym runs of 3 to 7 capitals | 170 |

  The first version of the greedy-filler mutation changed nothing. That was a bug in the
  mutation (it took the longest of the lazy results), not a gap in the comparison. Rewritten to
  try the most fillers first, it changes 6 texts.

## Limits

- **The JavaScript has not been executed.** Sessions have no `node`. The macOS JavaScriptCore
  shell exists at `/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc`, but
  running it needed an approval this unattended session could not get, so the session did not
  route around that. What is checked:
  - the structure: every step has a JavaScript function of the same name, every rule group is
    read, and the bundle has no network or remote-code APIs;
  - an independent read-only review (below);
  - the owner checklist (`extension/INSTALL.md` items 8 to 12, with expected outputs from the
    Python port).
- Agreement with det_v2 is all this shows. det_v2's quality is unchanged: F1 0.29 on v3, and its
  v2 score is in-sample (EXP-0007).
- The character tables are frozen at Unicode 16.0.0, so the checker does not follow later Unicode
  versions. det_v2 on another Python follows that Python's Unicode data, so the two can differ
  there, on characters assigned in between.

## Review

A general-purpose subagent read `extension/det_v2p.js`, `popup.js` and `popup.html` against the
Python, without running anything. Its findings and what was done about them are below.

It ran for 655 s and used 157,414 subagent tokens, which the ledger misses.

**Result: no transcription bug found.** It checked every branch, loop bound and slice window,
string-versus-array use, `includes` and character comparisons, Set membership, the collector's key,
the question texts and the output key order. It also checked `popup.js` for errors at load and on
click.

| Finding | Action |
|---|---|
| `elicit(text, null)` throws in JS, while Python accepts `None` (the popup never passes it) | Fixed: `definedTerms \|\| []`, as Python's `or set()` |
| `\p{...}` follows Chrome's own Unicode data. Chrome 102, the manifest's minimum, predates Unicode 15, so for example `"\u{31350}TBD now."` would flag TBD in Chrome but not in Python | Fixed: the tables are exported from Python and both sides look characters up in them. The JS now has no regular expressions. The case is added to the non-ASCII group and the fixture |
| `readFocusedBox` accepted `<input type="text">`, which `appendToFocusedBox` cannot write | Already removed before the review finished; a test now checks the two accept the same boxes |
| Boxes inside iframes or behind a shadow root read as "no box" | Not changed. The owner checklist's frames item covers it, and wider access needs host permissions (owner decision) |
| Raw U+2028 and U+2029 in `tbs_data.js` are legal since ES2019 | The data file is now written ASCII-only anyway (tested) |

## Hashes at the end of session 29 (sha256)

Computed with `python3 orchestrator/state/hashes.py <files>` after the review fixes, on the tree
the session hands to the runner:

```
e1f4c46aa92eb214691754404f06c398a206a7b89fe6c1b798d96009ff5e45f5 tbs/candidates/elicitation_det_v2p.py
a4e65918184a58b1c93cdc64192234a824d02bba62547d67a954e183cb275ac5 tbs/candidates/det_v2p_unicode.json
8c542b06854cbb4eb067d211457f08778bbe8c728ab21bbdae083a4251b64bfc tbs/candidates/elicitation_det_v2.py (control, unchanged)
ad7532780668cfd92192beefc5563149a299e6ae0c66e51efc4d59e6a01863ea extension/det_v2p.js
468dcc0757073c3f16475c33f7a5419d291dc6a397c074d1629ecc1907dfb032 extension/popup.js
675f62e8f14506e9c3f249149b2007a5c840d541d9db86ecc3177cc67eaaf29a extension/popup.html
0af76edf7f2d4a8f05dfc12b6990ed9e32d43c8d00bee557db049380393cc596 extension/generated/tbs_data.js
90698ff0cb1bf9c441db9e36d06c98326f9d6af78db1b2e4091c957cd11f3367 tests/js/det_v2p_cases.js
2829a0f2e7746cc8b24f02137e058a6e1c7e5d5444aac755ff33ca8f2f8f298b tests/js/det_v2p_parity.js
041da35e1e0eb48eb7f76c9d82e0f08166c0a4aeba623b7b23fe00ddb867e547 research/experiments/exp_0026_det_v2p_parity.py
aff568b7877ee4aafe0083374fb0870377e4dc595c1d2edefbc6c699cb3fb19a tbs/extension_export.py
e6bddcec0d6b8c68d7ae2acf866fdfc7f56fc89fda467b70633ece20bddea3bb tests/test_det_v2p.py
```
