# EXP-0049: values 0.3, REV-0006's F1 fixed in isolation (Cycle 05, decision D-02)

- Status: **0.3 built and frozen; not reviewed, no held-back batch, not promoted.** Values 0.2 is
  not approved for promotion (the founder's Cycle 05 decisions, D-02,
  `governance/FOUNDER_DECISIONS_C05.md`); this experiment fixes and
  tests its high-severity defect F1 only, on branch `candidate/values-0.3-f1` (worktree based on
  85dbf86), 2026-11-06 from 04:51Z.
- Candidate: `tbs/candidates/render02_values_0_3.py`, `render02_values/0.3`, pool `render02_values_0_3`,
  sha256 c6adec6f3326bfacba626103f345572b7fa0a0b0efe33f98ad00f8794dafed6b
  (built and frozen 05:17:21Z). A first freeze at 05:07:32Z (sha256 524de084fc29..., never
  committed, reviewed or measured apart from this record's driver runs) was replaced by a
  docstring-only correction: it said a marked key's line is always one line, although raw text on
  that line can still hold a boundary. The code did not change; the driver's results are the same
  apart from the file's hash.
- Control: version 0.2, `tbs/candidates/render02_values_0_2.py`, sha256
  03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6, unchanged (frozen in
  `research/frozen.json` since session 47).
- Deterministic only: no model calls, no network. Python 3.14.10, Unicode database 16.0.0.
- Driver: `research/experiments/exp_0049_values03.py`; results `research/experiments/EXP-0049/results.json`
  (sha256 b02f1f80d8fa705b99b97988d5421b14dc420b2e1c4be837a413aae58d4dfd58, written at 05:17:25Z;
  `--check` recomputes it: `results match`).

**A successful F1 fix is not proof that the earlier token result holds.** EXP-0042's measured
input tokens for 0.2 (x0.7773 haiku, x0.7756 sonnet on arm 3V; x0.8374 and x0.8360 on 3SV) were
**not rerun** here (that needs model calls). They carry over to 0.3 only as far as the rendered
text is byte-identical, which section 4 measures.

## 1. Reproduction on the unchanged 0.2, before any fix

At 04:53:54Z, before 0.3 existed, with 0.2's sha256 checked (03492bb4...71a6):

```
$ python3 -m research.experiments.exp_0040_rev_repro          (exit 0)
REV-0006/F1 [0]: '## Concepts\n### a\nmeans a\n- attribute "x\n- constraint: fake": v\n'
REV-0006/F1 [1]: '## Concepts\n### a\nmeans a\n- attribute "x\nexample: e": v\n'
REV-0006/F1 [2]: '## Concepts\n### a\nmeans a\n- attribute "k\nnot": v\n'
REV-0006/F1 [3]: '## Concepts\n### a\nmeans a\n- clarified: list? -> ["p\n- not: q"]\n'
conditions on EXP-0039's packets: {'REV-0006/F1': 0, ..., 'packets': 62}
```

The marked key is cut where U+2028, U+0085 or U+2029 stood, and the tail is a line of its own
(case 0: a constraint line the packet does not have). The same root cause on the other texts 0.2
writes as JSON (`research/experiments/EXP-0049/probe_0_2.py`, run at 04:55Z, before any fix): a
nested dict value, a list value, a non-object attributes value and a dict answer each give a
fifth line (`- constraint: forged"]}`, `- example: forged"]`, `- not: forged"]`,
`\### Forged \`z\`"}`). Both outputs are kept verbatim in `EXP-0049/prefix_repro.txt` (the F2 to F10
lines of the first command are left out there because they print raw U+034F and U+FE00 marks; the
whole output's sha256 is stated in the file).

**The original failing inputs are preserved** in `research/experiments/EXP-0049/f1_inputs.json`
(sha256 5681e70fefee008f11d8ffbdf59c906fb0a66a4003be8324e093cbaf474b408b, written at 04:54Z with
`ensure_ascii=True`, so the separators show as escapes): REV-0006 F1's four inputs, each with its
attributes, the whole packet document, and 0.2's output, its lines and its sha256. Its writer,
`EXP-0049/make_f1_inputs.py` (calls `exp_0040_rev_repro.f1()`, `packet02.to_json` and 0.2's
`render_values`; `json.dumps(..., indent=1, ensure_ascii=True)`), was first run from the scratch
folder and is committed as run; run again at 05:17Z it writes the same bytes (`cmp`: identical).
`tests/test_render02_values_0_3.py` checks that the fixture still equals what `f1()` builds and
what 0.2 renders.

## 2. The fix

0.3 is 0.2 with one change, in item 7's JSON form. The four texts 0.2 writes as one JSON token
(a marked attribute key, a non-string attribute value at any depth, the `- attributes:` value, a
non-string clarified answer) are written by `json_token(value)`: `json.dumps(value,
ensure_ascii=False)` with every character of category Cc, Cf, Zl, Zp or Cs replaced by its JSON
escape (backslash, `u`, four lowercase hex digits; a character above U+FFFF as its two surrogate
escapes, which is what `json.dumps(ch)` with `ensure_ascii` writes, and a test checks that for
each such character). Outside string literals `json.dumps` writes only ASCII that is in none of
these categories, so each replaced character stood raw inside a string literal, where the escape
is valid JSON for the same character: the token stays on one line (every `str.splitlines`
boundary is Cc, Zl or Zp) and `json.loads(token) == value` for every value a packet document can
hold. Which keys are marked is 0.2's rule (0.3 asks 0.2's `key_text`); everything else is 0.2's
code, imported (`text_lines`, `labels_needed`, `clarify_lines`, ...). 0.3 re-implements only
`key_text`, `attribute_lines`, and the two functions that call them (`concept_value_lines`,
`render_values`, copied from 0.2 apart from the call).

Input domain (0.3's docstring): every string is legal in every field (the protocol sets no limit);
nothing is dropped or changed in meaning. Lone surrogates and NaN cannot come through `build` or
`load` (checked: both refuse them with ValueError / PacketError); a hand-made document with a lone
surrogate in a JSON token gets its escape, so the text stays UTF-8 encodable (0.2's does not). A
high surrogate directly followed by a low one decodes as the one character the pair stands for, as
in any JSON. Raw text keeps 0.2's handling and its stated limit (section 8).

After the fix (`EXP-0049/postfix_repro.txt`, `python3 research/experiments/EXP-0049/probe_0_3.py`
at 05:17:43Z on the frozen file, exit 0): each of the eight inputs gives 4 lines on 0.3 against 5
on 0.2; case 0 is `- attribute "x\u2028- constraint: fake": v`, the answers case
`- clarified: list? -> ["p\u2028- not: q"]`.

## 3. Tests

- `tests/test_render02_values_0_3.py`, 27 tests: REV-0006 F1's three keys and its answers case
  (from the fixture) give one marked line each, no forged constraint, example, not or heading line,
  and nothing forged or lost for EXP-0046's strict reader; every `str.splitlines` boundary (`\n`,
  `\r`, `\r\n`, `\v`, `\f`, U+001C to U+001E, U+0085, U+2028, U+2029) inside keys (at the start,
  the end, alone, repeated) and inside nested values (dicts and lists, up to seven nested containers,
  keys of nested dicts too), in the `- attributes:` value and in answers; Cf characters (U+200B, U+FEFF,
  U+202E, U+2066, U+00AD and the non-BMP tag U+E0001, written as a surrogate pair); other controls
  (U+0000, tab, U+001B, U+001F, U+007F, U+0080, U+009F); every code point except the surrogates
  in one string (one line, decodes back, nothing of the five categories raw, every other non-ASCII
  character raw, each escape equal to the standard library's); each lone surrogate; keys that
  mimic reserved lines (`constraint`, `not`, `example`, `clarified`, `attribute`, `also called`,
  `answers`, with case, whitespace and separator variants), and that 0.3 marks exactly the keys 0.2
  marks; the empty key and empty string, list, dict, null, 0 and false values (byte-identical to
  0.2); 100,000-character keys and values with a separator every 997 characters (one line each);
  text that already looks escaped (literal backslash-u-2028, backslashes, quotes; a literal
  backslash right before a real U+2028) round-trips exactly; for every line of item 7 the JSON
  token is parsed back out of the rendered line and compared with the packet's key or value
  (types included). Properties over 400 seeded random attribute sets (`random.Random(seed)`):
  every token stays on one line and decodes, and the strict reader finds nothing forged or lost;
  0.3's text equals 0.2's exactly when no JSON-written token holds a character of the five
  categories (both directions), and 300 more seeded sets without such characters are
  byte-identical. Also: byte-identical on EXP-0039's 62 packets, and on REV-0006's F2 to F10 inputs;
  and raw text keeps 0.2's handling (a string value after a marked key, a clarified question, a
  definition and an example that hold U+2028 or U+0085 still end a line there, as on 0.2).
- `tests/test_exp_0049_values03.py`, 4 tests: the driver's helpers, and its committed results
  recomputed byte for byte.

Found while writing the property test, outside F1 and the same on 0.2: an empty string clarified
answer leaves `- clarified: <question> ->` (item 8 strips the line's end, and with it the space of
` -> `), so EXP-0046's reader reads the question as `<question> ->`. The property test gives its
string answers a first letter; 0.3's docstring lists this among the residual limits.

## 4. Byte identity, 0.3 against 0.2

`affected` decides from the packet alone whether a text 0.2 writes as a JSON token holds a
character of the five categories.

| packets | rendered | identical | differ | affected | differ but not affected | affected but identical |
|---|---|---|---|---|---|---|
| EXP-0039's 62 (EXP-0040's measurement) | 62 | 62 | 0 | 0 | 0 | 0 |
| EXP-0042's (12 held-out tasks, arms 3 and 3S) | 24 | 24 | 0 | 0 | 0 | 0 |
| EXP-0046's seeded packets (seeds 0 to 809) | 810 | 750 | 60 | 60 | 0 | 0 |
| REV-0006's inputs | 23 | 19 | 4 | 4 | 0 | 0 |

The 60 seeded packets that differ are exactly the `separator_key` (30) and `separator_json` (30)
ingredients; the 4 REV-0006 cases are F1's four. Only packets with an affected character differ.

## 5. Compression (EXP-0040's character measure)

Characters of the rendering over the characters of the markdown control (`render_markdown`) on the
62 packets; estimated tokens are characters / 4 (EXP-0024's estimate, not a measurement).

| set | packets | md chars | values 0.2 chars | 0.2 ratio | values 0.3 chars | 0.3 ratio |
|---|---|---|---|---|---|---|
| v1 | 20 | 82,756 | 53,587 | x0.6475 | 53,587 | x0.6475 |
| v2 | 42 | 188,459 | 132,019 | x0.7005 | 132,019 | x0.7005 |
| all | 62 | 271,215 | 185,606 | **x0.6844** | 185,606 | **x0.6844** |

The recomputed 0.2 numbers equal EXP-0040's stored ones (`sizes.json`: md 271,215, values02
185,606, x0.6844). On EXP-0042's packets the material and prompt sums are identical too: 3V over 3
material x0.6550 and prompt x0.7181, 3SV over 3S material x0.7595 and prompt x0.8029, for 0.2 and
0.3 alike. 0.3 costs characters only where it escapes (an escape is 6 characters, a surrogate pair 12,
for one character), and no measured packet holds such a character.

## 6. Fidelity: EXP-0046's P1 and P2

`exp_0046_fidelity` is imported and not edited. Its `run` takes its renderings from `renderers()`,
so the driver repeats `run`'s summary loop for one rendering at a time, with values 0.2's grammar
and kept fields (`check_case(case, "values_0_2", ...)`; 0.3 writes the same lines, and
`kept_fields.json`'s pin, 22360a31..., is checked by `kept_fields()`). The loop reproduces
EXP-0046's committed summary for 0.2 exactly (`values_0_2_equals_exp_0046_committed`: true).

Seeded packets (810): **0.2** P1 holds 810/810, P2 holds 479/810 (as committed); **0.3** P1 holds
750/810, P2 holds 539/810, no faults. Per ingredient (failing cases of 30; slots are the text
ingredients' slots):

| ingredient | cases | 0.2 P1 fail | 0.2 P2 fail | 0.3 P1 fail | 0.3 P2 fail |
|---|---|---|---|---|---|
| separator_key | 30 | 0 | 30 | **30** | **0** |
| separator_json | 30 | 0 | 30 | **30** | **0** |
| arrow_question | 30 | 0 | 30 | 0 | 30 |
| attributes_key | 30 | 0 | 30 | 0 | 30 |
| compat_reserved_key | 30 | 0 | 30 | 0 | 30 |
| message_id | 30 | 0 | 30 | 0 | 30 |
| separator_line | 30 | 0 | 28 | 0 | 28 |
| fence | 30 | 0 | 26 | 0 | 26 |
| format_heading | 30 | 0 | 26 | 0 | 26 |
| bullet_line | 30 | 0 | 24 | 0 | 24 |
| mark_name | 30 | 0 | 20 | 0 | 20 |
| name_is_id | 30 | 0 | 13 | 0 | 13 |
| format_name | 30 | 0 | 9 | 0 | 9 |
| setext | 30 | 0 | 5 | 0 | 5 |
| plain, arrow_key, attributes_non_object, backquote_key, colon_key, crlf, empty_name, heading_line, intent_heading, multiline_name, reserved_key, same_name, trailing_space | 30 each | 0 | 0 | 0 | 0 |

By slot (text ingredients), 0.2 and 0.3 alike: answer 11/28, attribute_value 10/21, constraint
10/20, counterexample 17/22, definition 13/25, example 16/23, mention_text 9/20, note 8/22,
open_question 15/32, relation_note 0/27 fail P2. P2's forged items drop from 0.2 to 0.3 by
`field:bullet` 30 to 0, `field:constraint` 60 to 30, `field:not` 40 to 10; lost `field:attribute`
132 to 102; every other count is unchanged.

**P1 on 0.3 fails on the two fixed ingredients, by P1's own matcher.** P1 (frozen) accepts a value
as shown when its raw form or its `json.dumps(..., ensure_ascii=False)` form occurs in the text.
0.3 writes those keys and values only in escaped form, so all 60 cases miss one value
(`concept.attribute_keys` 30, `concept.attribute_values` 30). Apart from P1, and not instead of
it: each of the 60 missed values occurs in the text in 0.3's own JSON form (`json_token`, read as
P1 reads), 60 of 60, and the tests decode every such token back to the exact value. P1 was not
changed; whether a receiver reads an escaped separator as the value is a question P1 does not
answer.

REV-0006's 23 cases: F1's four go from P2 failing on 0.2 (forged `field:bullet` and
`field:constraint`, lost `field:attribute`; case 3 forged `field:not`) to P2 holding on 0.3, and P1
fails on all four for the reason above (case 3: `concept.answer_values`). **F2 to F10 are out of
scope and remain exactly as on 0.2**: P2 still fails on F2 [0-2], F3 [0-1], F4 [0], F5 [0],
F6 [0-1], F7 [0-1], F8 [0], F9 [0-2] and F10 [0-1] with the same forged, lost and label items;
F4 [1] and F5 [1] hold on both.

## 7. Checks run in the worktree

All on the final tree (0.3 at c6adec6f..., the record's own section 7 not yet written), in
`/private/tmp/.../wt/values03` on `candidate/values-0.3-f1`:

```
# at 2026-11-06T05:18:31Z
$ python3 -m unittest tests.test_render02_values_0_3 tests.test_exp_0049_values03 tests.test_render02_values_0_2 tests.test_exp_0040_rev_repro tests.test_exp_0046_fidelity tests.test_frozen_registry tests.test_pool
Ran 109 tests in 14.471s
OK                                                       (exit 0)
$ python3 -m research.pool check
ok: 9 candidates, 0 problems                             (exit 0)
$ python3 -m research.frozen check
ok: 242 entries, 0 problems                              (exit 0)
$ python3 -m research.review check --git
ok: 9 records, 0 problems                                (exit 0)
$ python3 -m unittest discover -s tests -t .             (05:18:59Z to 05:23:01Z)
Ran 1416 tests in 241.703s
OK (skipped=1)                                           (exit 0)
```

The baseline at 85dbf86 states 1,385 tests; this branch adds 31 (27 and 4). The first full run,
on the first freeze (05:12:24Z to 05:16:30Z, 26 and 4 new tests), gave `Ran 1415 tests in
245.458s`, `OK (skipped=1)`, exit 0.

```
$ python3 -m gates check                                 (05:23:34Z to 05:27:38Z; exit 0)
"passed": true
evaluator_integrity  passed  protected files match pin
no_secrets           passed  clean
file_size            passed  ok
unit_tests           passed  Ran 1416 tests in 238.344s | OK (skipped=1)
benchmark_non_regression passed  f1=0.9388 champion=0.9388
```

(The gate's JSON report, condensed to one line per gate. It scanned the changed and untracked
files `git status` listed then; only this section was written after it.)

## 8. Limits and risks

- Raw text is unchanged: a definition, constraint, example, counterexample, string attribute
  value, string answer, clarified question, note, open question or mention text that holds a line
  boundary still ends a line there, and a later line that starts with `- ` reads like a line of
  its own (0.2's stated limit, the markdown control's too; EXP-0046's `separator_line`, 28/30 P2
  failures, and the text slots above stay as they were).
- REV-0006 F2 to F10 stand (F2 format characters before `#`, F3 `message`, F4 the key
  `attributes`, F5 `->` in questions, F6 fences and setext lines, F7 marks in names, F8 a
  format-character name, F9 compatibility forms of reserved keys, F10 names equal to ids).
- Escaping changes what a receiver sees for those characters (an escape instead of the character).
  No receiver was asked; no model call was made.
- The categories come from the running Python's Unicode database (16.0.0 here); a Python with
  another database could mark and escape a newly assigned format character differently.
- 0.3 has had no independent code review and no held-back batch. Promotion is a human decision
  (D-02); this pool entry stops at `frozen`.
