# Review: values 0.3 (REV-0006 F1 fix), commit a6f6d64

**Verdict: PASS.** Values 0.3 fixes REV-0006 F1 without altering values 0.2 or the historical evidence.

I reproduced F1 on 0.2 with my own inputs. On 0.3, no JSON token from item 7 is cut, and each decodes to exactly the packet's value, types included. I checked 1,486 packets placing all 237 Cc, Cf, Zl and Zp characters in keys, nested values, the attributes line and answers. Those characters include all 10 line boundaries and 127 above U+FFFF. My oracle found 0 problems, and EXP-0046's P2 holds on all of them (0.2 fails on 21). All 8 mutants of the fix are caught. 0.3 is byte-identical to 0.2 on the measured packets, and every difference I found is an escape. Remaining gaps, outside F1: raw text can still forge lines (F1 below), and P1 now fails on 60 packets (F2).

## Provenance
- `git ls-remote origin candidate/values-0.3-f1` returns a6f6d642…, the commit I archived (exit 0). Its parent is 85dbf86.
- The diff from 85dbf86: 15 files, +2937/−2. 12 files are new, 3 are modified and none are deleted. `pool.json` and `frozen.json` only have entries added. The 2 deleted lines are in `tests/test_frozen_registry.py`, which still checks the exact set and now expects 242 entries instead of 240. `gates/`, the benchmark data and the earlier EXP records are untouched.
- `render02_values_0_2.py` is the same blob (8c3751ff, sha256 03492bb4…) in both commits. The sha256 of 0.3 is c6adec6f…, as recorded.

## Evidence (scripts r1–r7 and their outputs are in this folder)
- **r1 (0.2 defect):** the input `{"z\u2028- constraint: forged by key": "v"}` renders on 0.2 as `- attribute "z`, followed by a forged `- constraint: forged by key": v`. On 0.3 it renders as one line: `- attribute "z\u2028- constraint: forged by key": v`. Nested values, the attributes line and answers behave the same way.
- **r2 (adversarial):** I raw-decoded each token and compared it with the value, compared each escape with the stdlib's, counted lines, and classified each line as structural or not, both raw and after NFKC. The inputs also cover keys that look like reserved words (varied by case, U+00A0, U+3000, U+00AD, U+200B, U+017F), nesting 200 deep, empty values, 200k-character values, and backslashes. 0.3 marks the same keys as 0.2.
- **r3 (byte identity):** EXP-0039's 62 packets and EXP-0042's 24 are all identical (sha256 of the 62 texts: 5a767ba2… for both). Of EXP-0046's 810 seeded packets, 60 differ, all separator_key or separator_json. Of REV-0006's 23 cases, 4 differ, all F1. In every differing case (those 60 and 4, plus 1,250 from r2), undoing the escapes and applying 0.2's line rule gives 0.2's text exactly.
- **r4 (negative controls, in a separate copy):** I made 8 mutants: no-op escaping, Zl/Zp only, Cf left raw, uppercase hex, no surrogate pairs, and each of 0.2's key, value and attributes-line forms. Every mutant makes `tests.test_render02_values_0_3` fail (exit 1, 3 to 463 failures), and my probe flags every one. Restored (sha256 checked): 27 OK.
- `build` and `load` refuse lone surrogates. On a hand-made document, 0.3's text encodes as UTF-8 and 0.2's does not.

## Findings
**F1 (medium): an attribute key can still forge a line.** Input: `{"answers": {"ok?\u2028- constraint: forged by key": "yes"}}`. Output on 0.3, identical to 0.2: `- clarified: ok?` followed by `- constraint: forged by key -> yes`. P2 reports forged clarified and constraint lines, and a lost clarified line. Expected: one clarified line. Raw string values and definitions do the same. 0.3 documents this as a raw-text residual. It falls under REV-0006 F5, which asks for the question to be written as JSON when it holds a line break. Reproduced (r5).

**F2 (medium): P1 now fails on 60 packets.** EXP-0046's frozen `check_case` on the 810 packets gives P1 810 and P2 479 for 0.2, against P1 750 and P2 539 for 0.3. All 60 P1 failures are in separator_key or separator_json, because P1's matcher does not recognise escaped values. This matches EXP-0049 §6, and P1 is unchanged. I found no registered threshold on P1 (searched `governance/`, `research/hypotheses`, `research/decisions`, `docs/`). Whether a receiver reads `\u2028` as the character it stands for is unmeasured. Reproduced.

**F3 (low): new rendering collisions.** `{"k": ["p\u2028q"]}` and `{"k": "[\"p\\u2028q\"]"}` (a string with a literal backslash) both render on 0.3 as `- k: ["p\u2028q"]`, but are told apart by 0.2 and the markdown control. 0.2 already has this kind of collision: `{"k": ["x"]}` and `{"k": "[\"x\"]"}` render the same. Reproduced (r7).

**F4 (low): the docstring overclaims.** It says escaping means no character can "hide part of a key". That holds for Cf only. Invisible characters in other categories stay raw inside tokens: U+034F, U+FE0F and U+E0100 (Mn), and U+3164 and U+115F (Lo), for example in the key `"k:\u3164"`. No line is forged by this, and 0.2 behaves the same. Reproduced.

**F5 (low): output depends on the Unicode database.** 39 code points change escape status between the stdlib's 3.2.0 database and 16.0.0, for example U+00AD (Pd→Cf). All 10 line boundaries are escaped under both, so the F1 guarantee holds either way. This is documented; I did not test another interpreter.

**Still open:** REV-0006 F2 to F10 behave as on 0.2, with the same P2 failures. The raw-text limit is unchanged.

## Commands (Python 3.14.10, Unicode 16.0.0)
- The brief's 7 test modules: Ran 109, OK (skipped=1), exit 0. The 2 new modules: Ran 31, OK, exit 0.
- `research.pool check`: 17 problems (exit 1) in the archive, all of them git-ancestry checks, because the archive has no `.git`. In a git clone at a6f6d64: 0 problems (exit 0). Apart from `.git`, the clone and the archive are identical (`diff -r` is clean).
- `research.frozen check`: 242 entries, 0 problems, exit 0. `research.review check --git` (in the clone): 9 records, exit 0.
- Full suite: Ran 1416, OK, exit 0 both times. The archive run had skipped=3 and the clone run skipped=1; the extra 2 skips are due to the missing `.git`.
- r1 to r7: exit 0.
