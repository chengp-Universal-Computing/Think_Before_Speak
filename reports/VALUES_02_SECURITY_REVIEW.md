# Values 0.2 security review: REV-0006 F1 (Cycle 05, P0)

**Outcome.** REV-0006 F1, the high-severity line forgery in values 0.2, is **fixed in a new,
isolated candidate, values 0.3**, on branch `candidate/values-0.3-f1` (commit
`a6f6d64260ada91a28e9579acdf0ea01d82cff23`, pushed and verified on `origin`). An independent
Reviewer working from a clean copy found the fix correct: **PASS**. Values 0.2 is unchanged, and
**neither 0.2 nor 0.3 is approved for promotion** (D-02). Two medium findings remain outside F1,
and one decision is the founder's (§9).

| Status | |
|---|---|
| Implemented | yes, values 0.3 (`tbs/candidates/render02_values_0_3.py`, sha256 `c6adec6f3326bfacba626103f345572b7fa0a0b0efe33f98ad00f8794dafed6b`, frozen) |
| Tested | yes: 31 new tests; 1,416 tests OK on the candidate branch |
| Independently reviewed | yes, PASS, with 5 findings (`research/review/c05/values-0.3/REVIEW.md`) |
| Human approved | **no**: promotion PENDING the founder |
| Merged | no: the candidate stays on its own branch |

## 1. Original failure

`research/review/records/REV-0006.json`, finding F1 (high, `false_reading`): values 0.2 writes a
"marked" attribute key as JSON (`json.dumps(..., ensure_ascii=False)`), which leaves U+2028, U+2029
and U+0085 raw; its line rule then splits every field at every `str.splitlines()` boundary, so the
key's tail becomes a line of its own and "can forge any line". The same holds for every value
written as JSON (non-string values, clarified answers, the `- attributes:` line).

**Reproduced before any fix** (2026-11-06T04:53:54Z, on unchanged 0.2), `python3 -m
research.experiments.exp_0040_rev_repro`:

```text
REV-0006/F1 [0]: '## Concepts\n### a\nmeans a\n- attribute "x\n- constraint: fake": v\n'
REV-0006/F1 [3]: '...\n- clarified: list? -> ["p\n- not: q"]\n'
```

The original failing inputs are preserved, frozen, as `research/experiments/EXP-0049/f1_inputs.json`
on the candidate branch (written with `ensure_ascii=True`, so the separators show as escapes).

## 2. Root cause

The rendering's two rules disagree. Item 7 promises a marked key or a JSON value is one token on one
line; item 8 splits at every line boundary Python knows. `json.dumps(ensure_ascii=False)` escapes the
C0 controls but not U+0085 (C1) or U+2028 and U+2029 (Zl, Zp), which `str.splitlines` treats as line
breaks. Source commit of the defect: values 0.2 as frozen in runner session 47 (2026-11-04).

## 3. The change

Values 0.3 is a new file whose control is 0.2 (0.2 is frozen and is never edited, per REV-0006's
fix note). It changes only item 7's four JSON tokens: a marked key, a non-string value at any depth,
the `- attributes:` value and a non-string answer. In them, every character of Unicode categories
Cc, Cf, Zl, Zp and Cs is written as a JSON `\uXXXX` escape (a surrogate pair above U+FFFF). Outside
string literals json output is ASCII and holds none of those characters, so the escape is always
inside a string literal, the token holds no line boundary, and `json.loads(token)` returns exactly
the original value. **No input is dropped or changed in meaning**: the protocol allows every string
in keys and values (`docs/protocol/tbs-0.2.md` §2 and §7.2; `tbs/canonical.py`), and 0.3 keeps them
all. Raw text fields (definitions, constraints, examples, string values, clarified questions) are
untouched, so 0.2's documented limit stays: "a field's second and later lines are not indented, so
one that starts with `- ` reads like a line of its own".

## 4. Verification (the developer's, EXP-0049, on the candidate branch)

- 31 new tests: every `str.splitlines` boundary (`\n`, `\r`, `\r\n`, `\v`, `\f`, U+001C to U+001E,
  U+0085, U+2028, U+2029) in keys and nested values, embedded and repeated separators, Cf characters
  (U+200B, U+FEFF, U+202E, U+2066, U+E0001), malicious key names mimicking reserved lines, empty
  keys and values, 100,000-character values, escaped JSON strings, decode round trips, and a seeded
  property test over 400 sets with EXP-0046's strict reader.
- **Byte identity with 0.2:** identical on EXP-0039's 62 packets and on EXP-0042's 24; on EXP-0046's
  810 seeded packets, 750 identical and 60 different, exactly the 30 `separator_key` and 30
  `separator_json` packets.
- **Property P2** (EXP-0046's strict reader): `separator_key` and `separator_json` fail on 30 of 30
  packets with 0.2 and on 0 of 30 with 0.3; overall P2 holds on 479 of 810 (0.2) and 539 of 810 (0.3).
- Full suite on the branch: 1,416 tests OK (skipped=1); `gates check` all 5 pass; `pool check`,
  `frozen check` (242 entries) and `review check --git` clean.

## 5. Compression, remeasured

On the 62 packets EXP-0040 measured, 0.3 is **x0.6844** of the markdown control's characters
(185,606 of 271,215), the same as 0.2, because its text is byte-identical there. **EXP-0042's token
measurement (x0.7773 haiku, x0.7756 sonnet, and x0.8374 / x0.8360 for sender-built packets) was not
rerun**: that needs model calls. It carries over to 0.3 only because 0.3's text is byte-identical
on all 24 of EXP-0042's packets. The earlier figure is unchanged history and is not re-asserted
here. No receiver has read 0.3's escaped text.

## 6. Independent review

A fresh Reviewer (an Agent-tool context that had not written the code), working from `git archive`
of the pushed commit, with no write access to the tree, 2026-11-06T05:29Z to 05:46Z. Verdict
**PASS**: "Values 0.3 fixes REV-0006 F1 without altering values 0.2 or the historical evidence."
Its evidence: provenance against GitHub; F1 reproduced on 0.2 with its own inputs; 1,486 packets
placing every one of the 237 Cc, Cf, Zl and Zp characters in keys, nested values, the attributes
line and answers, with 0 problems by its own checker and P2 holding on all; byte identity confirmed
and every difference explained by an escape; all 8 mutants of the fix caught by the new tests. Its
findings (full text and scripts: `research/review/c05/values-0.3/`):

| Id | Severity | Finding |
|---|---|---|
| F1 | medium | a clarified question (a key of `answers`) is written raw, so `ok?` + U+2028 + `- constraint: ...` still forges a line in 0.3, as in 0.2 (the raw-text limit; REV-0006 F5 asks for such questions as JSON) |
| F2 | medium | EXP-0046's frozen P1 does not recognise escaped values, so 0.3 fails P1 on 60 of 810 packets (0.2: 0); P1 itself is unchanged and no registered threshold on P1 exists |
| F3 | low | new collision: `{"k": ["p\u2028q"]}` and the string `["p\\u2028q"]` render alike (extends a collision 0.2 already has) |
| F4 | low | the docstring overclaims: invisible characters outside Cf (Mn such as U+034F, Lo such as U+3164) stay raw; no line is forged |
| F5 | low | which characters are escaped depends on Python's Unicode database (39 code points differ between 3.2.0 and 16.0.0); all 10 line boundaries are escaped under both |

REV-0006 F2 to F10 are out of scope and behave as on 0.2.

## 7. Remaining limitations

The raw-text limit (F1 above and the stated limit) means values 0.3 is **not** a line-safe
serialization of every field; it closes the one hole in the part that was meant to be single-token.
Whether receivers read `\u2028` escapes as intended is unmeasured. Promotion needs a held-back batch
for 0.3, which does not exist.

## 8. Commit and push

Candidate: `a6f6d64` on `candidate/values-0.3-f1`, verified with `git ls-remote origin`. This report
and the Reviewer's files: on `dev/tbs-stabilization-cycle-05`.

## 9. Promotion review proposal (PENDING the founder; this is not a promotion)

Values 0.2 stays **NOT APPROVED FOR PROMOTION** (D-02). Before promoting any values rendering, the
founder would need to decide:

1. **The frozen P1 property (finding F2).** Keep P1 as frozen (then 0.3 fails it on 60 packets), or
   approve a new, separately versioned P1 that accepts the JSON-escaped form, with its own review.
   Changing the frozen P1 itself is not proposed.
2. **The raw-text limit (finding F1, REV-0006 F5).** Accept it as stated, or ask for a version that
   writes clarified questions containing line breaks as JSON, or indents a field's later lines.
3. **Evidence still missing:** a held-back batch for 0.3 written by a fresh Reviewer before the
   candidate's first run on it; a receiver measurement on packets that contain escapes (none of
   EXP-0042's do); and a decision on F2 to F10.
4. **Whether a values rendering should be promoted at all** under D-01: the research direction is now
   context selection, and EXP-0024 Q2 found no form effect at matched content.

Founder decision: ___  Date: ___

---

## Addendum, 2026-11-06: follow-up review and dispositions (added by runner session 3; the text above, including §9's founder line, is unchanged)

**Reviewer decision on the follow-up (taskbook §14, field 9): UNKNOWN.** A fresh Reviewer checked
commit `a6f6d64` and this report at `bf3ad7f` (`research/review/c05/values-0.3-followup/REVIEW.md`;
summary `reports/INDEPENDENT_REVIEW_C05.md`). The fix holds: provenance (V1), the promotion proposal
(V4) and the tests (V5: 31 tests OK; three new mutants of the fix caught) PASS, and every §5 input
class has a named test. Not PASS: three pre-launch findings had no disposition (V2), and the valid
input domain is not defined by the protocol (V3). The pre-launch review's PASS (§6) stands.

**Dispositions proposed by session 3 for the pre-launch findings that had none** (all three are low;
each stays open and goes to the promotion review, PENDING the founder):

- **F3, rendering collisions** (for example `{"k": ["p q"]}` and a string holding a literal
  backslash render alike on 0.3): open; values 0.2 already has collisions of this kind. A promotion
  review should decide whether the rendering must be injective.
- **F4, the docstring** (`tbs/candidates/render02_values_0_3.py` on `candidate/values-0.3-f1`, a
  frozen file; lines 44 to 46 read "no format character (a bidirectional override such as U+202E, a
  zero-width space, a tag character) stands raw inside a token, so none can reorder or hide part of a
  key or value written as JSON", printed by session 3 with `git show a6f6d64:...`): open. As written
  the sentence is about format (Cf) characters, and for them it holds. It must not be read as "no
  invisible character": characters of other categories stay raw inside tokens (the pre-launch review
  names U+034F, U+FE0F, U+E0100, U+3164 and U+115F), though no line is forged by them. The file is
  frozen, so this clarification lives here.
- **F5, output depends on the Unicode database**: open and documented; all 10 line boundaries are
  escaped under both databases the pre-launch review compared, so the F1 guarantee holds.

**Correction to §3, lines 52 and 53 (follow-up finding F2, medium).** "The protocol allows every
string in keys and values (`docs/protocol/tbs-0.2.md` §2 and §7.2)" is not what those sections say.
Session 3 read them: §2 ("Names", lines 148 to 157) gives rules only for ids, scope paths and package
versions; §7.2 ("The 0.2 rule", lines 667 to 687) defines the hashes and rejects NaN, infinities and
lone surrogates. The protocol defines no valid input domain for keys and values, which taskbook §5
requires ("The precise valid input domain must be defined by the protocol"). Defining it is a
protocol decision: **added to the founder's open decisions (PENDING)**.

**Other follow-up findings (low).** F3: the re-measured packets (§5) never differ from 0.2, so the
escape cost does not show; on the 60 packets that do differ the Reviewer measured +300 characters
(x1.0116). F4: wording ("one decision is the founder's", while §9 lists four). F5: on `dev`, values
0.2's registry entry still says "PROPOSED FOR PROMOTION" and `research/candidates/pool.json` never
mentions D-02; an appended pool step recording D-02 (as AUDIT-0001 did for Linker v2) is still to do.

**Commit and push (field 10):** this report was committed in `a302fe6`, an ancestor of `bf3ad7f`,
which the runner verified on `origin/dev/tbs-stabilization-cycle-05` at 06:39:35Z
(`orchestrator/state/runner/runner.log`). This addendum is committed and pushed by the runner at the
end of session 3. Values 0.3 itself stays on `candidate/values-0.3-f1` (`a6f6d64`), not merged and not promoted.

## Addendum, 2026-11-06: the registry records D-02 (added by runner session 4; the text above is unchanged)

The item the session 3 addendum left open (follow-up finding F5) is done: values 0.2's entry in
`research/candidates/pool.json` has a dated note appended to its `next` list. The note says that the
founder's decision D-02 answers the Cycle 3 promotion proposal (first written in `1581a0f`): values
0.2 is **NOT APPROVED FOR PROMOTION**. No status step was added, so the status stays `scored`,
because D-02 freezes promotion and does not reject the candidate. The correction record, with the
original line and the checks, is `research/candidates/AUDIT-0002-values-0.2.md`.
`python3 -m research.pool check` reports `ok: 8 candidates, 0 problems` after the change, and a
structural check finds the change append-only (`research/experiments/C05/session04/`). Not yet
independently reviewed.

## Addendum, 2026-11-06: taskbook §14's ten fields (added by runner session 7; the text above is unchanged)

Where this report gives each field of taskbook §14 (lines 989 to 998). Three it gives only in part
are completed below. Session 7 printed every commit and hash given here
(`research/experiments/C05/session07/README.md`). A fresh fact-check of this addendum's first text
(`research/review/c05/session07-addenda-check/FINDINGS.md`) found no wrong fact and asked for the
completions marked with its ids (A3, A10, A15). A check of that revision
(`research/review/c05/session07-fixcheck/FINDINGS_addenda.md`) asked for no change here except
B5, a sha256 for the session 7 record: see `research/experiments/C05/session07/final_hashes.txt`,
written last; the git outputs are in that folder's `addenda_facts.txt` (C8). The candidate's files are read with
`git show a6f6d64:<path>`: `a6f6d64` is the local branch `candidate/values-0.3-f1` and the
remote-tracking ref `origin/candidate/values-0.3-f1`. That ref shows what the last push or fetch
saw; session 7 has no network and ran no `git ls-remote` (A15).

| Field | Where |
|---|---|
| 1. Original failure | §1 (lines 18 to 35), with the reproduction before the fix |
| 2. Root cause | §2 (lines 37 to 42) |
| 3. Relevant source commit | **in part**: line 42 gives "values 0.2 as frozen in runner session 47 (2026-11-04)", with no commit; the fix's commit is in lines 4 and 5. Completed below |
| 4. Proposed change | §3 (lines 44 to 56), with the session 3 correction of lines 52 and 53 |
| 5. Verification commands | **in part**: lines 26 and 27 give the reproduction command; §4 names the checks, but not their commands. Completed below |
| 6. Test inputs and hashes | **in part**: line 12 gives values 0.3's sha256; line 34 names the frozen failing inputs, with no hash. Completed below |
| 7. Observed results | §1's reproduction, §4, §5 and §6 |
| 8. Remaining limitations | §7, and the session 3 addendum's dispositions |
| 9. Reviewer decision | §6: **PASS** (pre-launch review); the session 3 addendum: **UNKNOWN** (follow-up review) |
| 10. GitHub commit and push status | §8, and the session 3 addendum (lines 175 to 178), whose own push was stated before it happened; the session 4 addendum gives none. Checked now (A3): `git log` gives `a302fe6`, `13062db` and `dad4d48` as this file's commits. The runner's log has "[2026-11-06T07:45:34Z] pushed: session 3: remote dev/tbs-stabilization-cycle-05 = 13062db947 (verified)" (line 19) and "[2026-11-06T08:34:45Z] pushed: session 4: remote dev/tbs-stabilization-cycle-05 = dad4d48ce0 (verified)" (line 22) |

**Field 3.** The defect's source commit is `442e3d0` (2026-11-04T12:57:51Z, "REV-0005 batch fails
values 0.1 (one leak, B38); values 0.2 built and frozen ..."). It is the commit that added
`tbs/candidates/render02_values_0_2.py` (`git log --diff-filter=A`). The file's sha256 there is
`03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6`. That equals the working tree's
copy and the control's hash in EXP-0049's record (lines 15 and 16). The fix is
`a6f6d64260ada91a28e9579acdf0ea01d82cff23`, as lines 4 and 5 say.

**Field 5.** The commands in EXP-0049's record, `research/experiments/EXP-0049-values-0.3-f1-fix.md` at
`a6f6d64`:

```console
$ python3 -m research.experiments.exp_0040_rev_repro                 # line 33: before the fix, on 0.2
$ python3 research/experiments/EXP-0049/probe_0_3.py                 # line 84: after the fix, on 0.3
$ python3 -m unittest tests.test_render02_values_0_3 tests.test_exp_0049_values03 tests.test_render02_values_0_2 tests.test_exp_0040_rev_repro tests.test_exp_0046_fidelity tests.test_frozen_registry tests.test_pool   # line 214
$ python3 -m research.pool check                                     # line 217
$ python3 -m research.frozen check                                   # line 219
$ python3 -m research.review check --git                             # line 221
$ python3 -m unittest discover -s tests -t .                         # line 223
$ python3 -m gates check                                             # line 233
```

The record also names three scripts it ran without giving a command line (A10): the driver
`research/experiments/exp_0049_values03.py`, whose `--check` recomputes `results.json` (lines 19 to
21); `EXP-0049/probe_0_2.py` (line 43); and `EXP-0049/make_f1_inputs.py` (line 54).

**Field 6.** sha256 from `git show <commit>:<path> | shasum -a 256`:

| File | Commit | sha256 |
|---|---|---|
| `research/experiments/EXP-0049/f1_inputs.json` (the frozen failing inputs) | `a6f6d64` | `5681e70fefee008f11d8ffbdf59c906fb0a66a4003be8324e093cbaf474b408b` |
| `research/experiments/EXP-0049/results.json` | `a6f6d64` | `b02f1f80d8fa705b99b97988d5421b14dc420b2e1c4be837a413aae58d4dfd58` |
| `tbs/candidates/render02_values_0_3.py` | `a6f6d64` | `c6adec6f3326bfacba626103f345572b7fa0a0b0efe33f98ad00f8794dafed6b` |
| `tests/test_render02_values_0_3.py` | `a6f6d64` | `2c8922b9e6a5359eb579df43f1f627bef7c5cdf37e677023f95a8ca9a933f5fc` |
| `tests/test_exp_0049_values03.py` | `a6f6d64` | `d10472a3384b28149b1519059bfd8405b0dcdc5ad87e237c3d85f4fa88e81f0f` |
| `tbs/candidates/render02_values_0_2.py` (the control) | `442e3d0` | `03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6` |

The first two hashes equal the ones EXP-0049's record states (its lines 51 and 20).
