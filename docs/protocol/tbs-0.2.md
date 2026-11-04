# TBS protocol 0.2: references, scope, closure and packages (draft)

- Status: **draft 7** (runner session 32, 2026-11-03; draft 6 was session 31, draft 5 session 30,
  draft 4 session 28, draft 3 session 27, draft 2 session 26, draft 1 session 25, draft 0 session
  13). It is for the owner to review together with ADR-0004, which is itself only proposed.
- **Changes in draft 7** (EXP-0029). **Draft 6's known gap is closed by a draft default** (§4.3).
  - **The rule.** §5 closure choice 9: a reference whose pin is not the digest of the workspace
    concept it finds is listed as `left_out` with the new reason `hash_mismatch` when the packet
    does not carry that concept, whatever the settings. §9 packet choice 11: that entry blocks.
    So the receiver no longer searches outward for it, and cannot read it as `resolved`.
  - **No new field.** The entry is `{from, via, target, reason}` as before.
  - **What the receiver checks.** The entry must be on a pinned reference without a package.
    The mismatch itself is a sender claim, and it can only make a packet block.
  - **`build` no longer refuses** the known case. The parity guard (§9 packet choice 10) stays.
  - **0.1 mode does not apply the rule** (`compose_01`), so it still matches the Cycle 1 composer
    for a pin that does not match.
  - **Shared cases.** Two new cases and four rehashed rejects: 17 cases, 54 rejects (32 rehashed),
    2 accepts.
  - **From the independent review** (EXP-0029): `build` now also refuses a wrong pin in the intent
    to a primary the budget cut, which read `left_out` (§9 packet choices 10 and 11, an older
    defect, refused, not fixed). Cycle flags in a packet can disagree with the workspace (§4.3,
    "Cycle flags"; recorded, not fixed).
  - **EXP-0024 is unaffected:** none of its tasks has a pinned reference, and all 20 arm-3 and
    arm-3L packets are byte-identical.
- **Changes in draft 6** (EXP-0028).
  - **A budget defect, now fixed (§5, closure choice 8).** When a budget cut a concept that two
    carried concepts referred to, only the first reference was listed as `left_out`. The packet
    read the second against its own concepts. That made it undefined (a false blocking
    reference), or, when the packet carried a concept with that id at an outer scope, that
    concept. That is the misreading §9 packet choice 1 exists to prevent, in a packet marked
    `ready`. Now every followed reference to a cut concept is listed.
  - **Receivers now check the closure (§9, packet choice 9).** `load` used to recompute the
    report, the questions and the status, but not the closure. With its digest recomputed, a
    packet could carry an unreachable concept, list its concepts out of breadth-first order,
    exceed its budgets or name an unknown relation type, and still load. `load` now replays §5
    from the packet alone. That makes ADR-0004 §3's "the closure is minimal and within budget" a
    receiver check.
  - **The shared cases test more than the digest.** Every one of session 30's 22 rejects was
    caught by the packet digest alone, so a port that checked only digests passed them all. The
    23 new rejects are rehashed: the patch, then the digest of the edited packet (`hash_after`,
    pinned). Only a recomputed field can reject them.
  - **No EXP-0024 packet changes:** none uses a budget, and all 20 arm-3 and arm-3L packets are
    byte-identical in JSON and markdown.
  - **A known gap, found and refused (§4.3).** A pinned reference whose nearest target has another
    digest can read `resolved` in a packet that does not carry that target. A fix needs a
    protocol choice. Until then §9 packet choice 10 has `build` refuse any packet its receiver
    would read differently from the sender's workspace. No EXP-0024 task has a pinned reference.
  - **An independent review** (one subagent, given the code and the spec only) found five more
    problems:
    - a false reject from this gap;
    - a relation type named `primary` being read as a cut primary;
    - a count budget that cut the wrong concepts;
    - a forged entry that could hide a wrong pin;
    - unchecked entry counts and order.

    All five are fixed in §9 packet choices 9 and 10, each with a shared reject or a unit test.
- **Changes in draft 5.** Writing shared packet cases by hand found that the packet's intent, which
  §3.2 lists as a text field, was never read for references. A message containing `[[ghost]]`
  compiled to a `ready` packet, against ADR-0004 §3's first condition for a verified compilation.
  §9 packet choice 8 now fixes this: the intent's references are resolved from the root, they come
  first in the report, and they can block. Those that resolve to workspace concepts become
  primaries, and those that resolve to imported concepts are carried. In a self-contained packet,
  a `not_exported` reference now reads "is not exported by its package, or this packet does not
  carry it" (§9 choice 7). `docs/protocol/conformance/packets-0.2.json` adds 13 shared packet cases,
  22 rejects and 2 accepts (EXP-0027). §7.3 adds three byte-portability notes for a JavaScript
  writer. Neither change alters any EXP-0024 packet: all 20 arm-3 and arm-3L packets, dev and
  held-out, are byte-identical in JSON and markdown.
- **Changes in draft 4.** §9 is implemented as `tbs/packet02.py` (`tests/test_packet02.py`), with
  its markdown rendering, receiver parity over packets (§4.3) and the two import modes of §8. §9
  records seven packet choices for the owner. D8 gets a draft default: the `mentions` field.
  Implementing §4.3 found a gap in §5: a concept at the depth limit did not list its references
  that are not followed, so a packet would report their targets as undefined. §5 choice 7 fixes
  it in `tbs/closure.py`; the 0.1 mode is unaffected.
- **Changes in draft 3.** §3.4, the mention linker (linker v1), adds D5's draft recommendation as
  exact rules: tokens, case, plurals, joined tokens, labels, longest match, and which definite
  descriptions count as unresolved. It is provisional until the owner decides D5. It was frozen
  for EXP-0024 before any task of that benchmark existed. It is implemented in `tbs/linker.py`,
  with shared cases in `docs/protocol/conformance/linker-0.2.json`. §5 adds the closure's six
  choices, as implemented in `tbs/closure.py`. §6 adds four inlining choices (`tbs/inline.py`),
  and §8 adds the package's five choices (`tbs/package.py`). §11 adds D8.
- Implemented so far:
  - the reference parser of §3 (`tbs/references.py`, `tbs/portable_regex.py`,
    `tests/test_references.py`);
  - the resolver of §4.1 and §4.2 (`tbs/resolver.py`) and the 0.2 concept digest of §7.2
    (`tbs/canonical.py`), tested in `tests/test_resolver.py`;
  - shared cases for a JavaScript port, written by hand: `docs/protocol/conformance/digests-0.2.json`
    (10 digests, 6 rejects) and `docs/protocol/conformance/resolver-0.2.json` (10 units, 50
    entries).

  - the closure of §5 (`tbs/closure.py`, `tests/test_closure.py`, draft 3), with 0.1 mode;
  - the mention linker of §3.4 (`tbs/linker.py`, `tests/test_linker.py`, draft 3), with 27 shared
    cases in `docs/protocol/conformance/linker-0.2.json`.

  - packages of §8 (`tbs/package.py`, `tests/test_package.py`, draft 3);
  - inlining of §6 as a text function (`tbs/inline.py`, `tests/test_inline.py`, draft 3).
  - 0.2 packets of §9 with their markdown rendering, §4.3 receiver parity over packets, and the
    self-contained and pinned modes of §8 (`tbs/packet02.py`, `tests/test_packet02.py`, draft 4).
  - the intent's references (§9 packet choice 8, draft 5), and shared packet cases
    `docs/protocol/conformance/packets-0.2.json` (`tests/test_packet_conformance.py`, EXP-0027).

  Inlining is a packet rendering option, off by default (`render_markdown(..., inline_depth=k)`,
  draft 4). The CLI has `compile`, `resolve` and `pack`, and `verify` and `render` read 0.2
  packets and packages (`tests/test_cli02.py`). The runner still reads only 0.1 packets.
- §11 lists the decisions still open. None of D1 to D8 is settled.
  - Draft 1 added a recommendation for D5, and draft 3 specifies it as §3.4.
  - Draft 3 adds D8: where a packet carries the linker's questions about its message.
  - The resolver implements the draft defaults for D1 and D2. The closure implements those for D3
    and D4.
- **Changes in draft 2.** Implementing §4 showed where draft 1 left the resolver's behaviour open.
  §4.4 records each choice:
  1. a reason code for every `unresolved` result;
  2. `not_exported` also covers "not defined in the package", because receiver parity needs it;
  3. a relation target outside the grammar is `unresolved`, while malformed text stays a lint;
  4. what the `cycle` flag covers, and which edges count;
  5. a canonical report order;
  6. §9's resolution entry gains `via`, `reason` and `digest`.
- **Changes in draft 1.** Implementing §3 showed where draft 0 left the parser's behaviour open:
  1. §3.2 now fixes the masking rules (fenced blocks, code spans, URLs), so that a JavaScript port
     finds exactly the same references.
  2. URL schemes match in either case, and a URL ends at ASCII whitespace.
  3. The URL scheme is capped at 32 characters. Draft 0's `*` makes the scan quadratic on a long
     run of letters.
  4. Lints are reported only outside masked text, and relation targets outside the grammar are
     lints too.
  5. §3.3 orders attribute values by key, in code-point order.
  6. Offsets are not portable, and fields are named by JSON Pointer.
  7. §7.1 and §7.2 note that key order is by code point, which a JavaScript verifier has to copy.
- MUST, SHOULD and MAY are used as in RFC 2119.
- Background and yardstick: `research/decisions/ADR-0004-cycle2-plan.md`, sections 1 to 3.

## 1. Documents and compatibility

| Document | Schema ids | Change in 0.2 |
|---|---|---|
| Concept | `tbs.concept/0.1`, `tbs.concept/0.2` | 0.2 adds `scope` and `aliases` |
| Packet | `tbs.packet/0.1`, `tbs.packet/0.2` | 0.2 adds `imports`, `closure` and `resolution`, and hashes every field |
| Package | `tbs.package/0.1` | new |

1. A 0.2 reader MUST load every `tbs.packet/0.1` packet, verify it by the 0.1 hash rule (§7.1), and
   render it byte-identically to Cycle 1. `tests/test_cycle1_packets.py` pins the reference.
2. A 0.1 reader rejects 0.2 documents at the schema check.
   - The runner is a 0.1 reader: it loads handoffs with `ConceptPacket.from_json`.
   - It stays a 0.1 reader until the owner decides otherwise (ADR-0004, owner decision 4).
3. Every schema rejects unknown fields, so EXP-0018's invalid packet stays invalid.
4. All concepts in a 0.2 packet or package are `tbs.concept/0.2`. Upgrading a 0.1 concept is
   mechanical: add `scope: []` and `aliases: []`, then recompute the full hash (§7.2).

## 2. Names

| Name | Rule |
|---|---|
| Concept id, section id, package name | The 0.1 slug: `[a-z0-9]+(?:[-_.][a-z0-9]+)*` |
| Scope path | Zero or more section ids. Written `a/b` in references and `["a", "b"]` in JSON. The empty path is the root of the workspace or package. |
| Package version | `MAJOR.MINOR.PATCH`, digits only |

A workspace or package holds at most one concept per (scope path, id). The same id MAY exist
under different scope paths.

## 3. References

### 3.1 Syntax

```
reference = "[[" [ package ":" ] *( section "/" ) id [ "@" digest ] "]]"
package   = slug
section   = slug
id        = slug
slug      = 1*( %x61-7A / DIGIT ) *( ( "-" / "_" / "." ) 1*( %x61-7A / DIGIT ) )
digest    = "sha256:" 64( DIGIT / %x61-66 )      ; full lowercase hex digest
```

The same grammar as one regular expression:

```
\[\[(?:([a-z0-9]+(?:[-_.][a-z0-9]+)*):)?((?:[a-z0-9]+(?:[-_.][a-z0-9]+)*/)*)([a-z0-9]+(?:[-_.][a-z0-9]+)*)(?:@sha256:([0-9a-f]{64}))?\]\]
```

- The groups are 1 package, 2 section path (with its trailing `/`), 3 id and 4 digest.
- It uses only the common subset of Python `re` and JavaScript `RegExp`: no flags, no named groups,
  no lookaround.
- The slug never contains `:`, `/` or `@`, so the parts cannot be confused. That is why `.`, which
  slugs allow, is not used as the path separator.
- Checked on examples in Python (session 13): the valid forms below parse into those groups.
  `[[Retention]]`, a 16-hex pin and `[[1, 2], [3]]` do not match.

| Text | Meaning |
|---|---|
| `[[retention-rule]]` | Unqualified: resolved by scope (§4.2, step 3) |
| `[[w03/rollback]]` | Section-qualified: the path is absolute from the root |
| `[[policy:retention-rule]]` | Exported by the imported package `policy` |
| `[[policy:retention-rule@sha256:<64 hex>]]` | The same, pinned to that content hash |

### 3.2 Where references are recognised

- **In:**
  - `definition`, `constraints`, `examples`, `counterexamples` and `open_questions`;
  - string attribute values, recursively inside lists and objects;
  - relation `note`s;
  - the packet `intent`, resolved from the root (§9 packet choice 8, draft 5).
- **Not in:** `id`, `name`, `kind`, `source`, `scope` and `aliases`.
- **Not inside masked text.** There are three kinds of masked text, found in this order. Lines are
  split at `\n` only.
  1. **Fenced blocks.**
     - A line that starts, after at most 3 spaces, with 3 or more backticks or tildes opens a
       block. The exception is a backtick opener whose rest of line contains a backtick: that is
       inline code.
     - The block ends at the first later line that is, after at most 3 spaces, a run of the same
       character at least as long, followed only by spaces, tabs or `\r`.
     - An unclosed block runs to the end of the field.
     - Indented code blocks are not masked.
  2. **Code spans**, outside fenced blocks.
     - Text is cut into paragraphs at blank lines (only spaces, tabs or `\r`) and at fence lines.
     - Within a paragraph, a backtick run of length n opens a span, and the next run of exactly
       length n closes it, as in CommonMark.
     - A run with no closer is literal text, and the scan goes on after it.
     - Backslash escapes are not recognised.
  3. **URLs**, in the text left over: `[A-Za-z][A-Za-z0-9+.-]{0,31}://[^ \t\n\r\f\v]+`.
     - The scheme matches in either case (RFC 3986).
     - The scheme is capped at 32 characters, which keeps the scan linear. With `*`, every position
       in a long run of letters would rescan the run, in Python and in JavaScript.
- **Malformed text.** Outside masked text, text matching `\[\[[^\[\]\n]{1,200}\]\]` that is not a
  reference stays literal text, for example `[[Retention Rule]]` or a 16-hex pin. The parser
  reports it as a `malformed` lint, not an error. A relation target outside the grammar of §3.3
  (for example `Bad Id`) is a `malformed` lint too, with the relation type as `via`. The resolver
  decides what it means.
- **Positions.** Reports name a field by JSON Pointer (RFC 6901) into the concept or packet
  object, for example `/constraints/2` or `/attributes/answers/Which page?`. Character offsets are
  diagnostics only and never enter a hash or a compared report, because Python counts code points
  and JavaScript counts UTF-16 units.
- **Implementation and shared cases.**
  - The parser is `tbs/references.py`.
  - `docs/protocol/conformance/references-0.2.json` holds 46 cases, written by hand from this
    section. Every implementation must pass them, including the extension's.
  - The shared patterns pass `tbs/portable_regex.py`, the common-subset check of §10.

### 3.3 Relation targets

A relation's `target` uses the reference grammar without the brackets: `id`, `a/b/id`, `pkg:id`,
each with an optional `@sha256:...`. A 0.1 target, a plain id, is the unqualified case.

A concept's **references** are its relations, in the order written, followed by its in-text
references in field order and then by position. The field order is:
1. `definition`;
2. `constraints`, `examples`, `counterexamples` and `open_questions`, item by item;
3. string attribute values, recursively, with object keys in code-point order and list items in
   order;
4. each relation's `note`.

### 3.4 Mention linking (linker v1, provisional)

- **Status.** This is draft 1's recommendation for D5, and it stays provisional until the owner
  decides D5. It was frozen on 2026-11-03 (session 27) for EXP-0024, before any task of that
  benchmark existed. A change makes a new version, and v1 stays as the control.
- **What it does.** The linker reads a message written in prose and reports two things:
  - the workspace concepts it mentions by name or alias;
  - the definite descriptions in it that match no concept.

  It never changes the message. The CLI and the extension offer its `linked` entries for the
  sender to accept as `[[id]]`, and its `ambiguous` and `unresolved` entries as questions.
- **Inputs.** The text, and the candidate concepts. Each candidate has a scope path, an id, a
  name and `aliases`. In v1 the candidates are all of the workspace's concepts, in every scope: a
  mention is a phrase, not a reference, so §4's scope walk does not apply.
- **Portability.** The rules are steps over characters and tokens, not regular expressions, so a
  port follows the same steps. The shared cases are `docs/protocol/conformance/linker-0.2.json`.
  Lengths count code points.

**Rules.**
1. **Masked text.** No token is taken from text masked by §3.2 (fenced blocks, code spans, URLs),
   from a reference, or from a `malformed` lint.
2. **Tokens.** A token is a maximal run of word characters.
   - Word characters are ASCII letters and digits, plus every code point from U+00C0 up, except
     U+00D7, U+00F7, U+2000 to U+2BFF and U+3000 to U+303F.
   - **Possessive ending.** Take a token followed by an apostrophe (U+0027 or U+2019), then `s`
     or `S`, then a non-word character or the end of the text. Those two characters are its
     possessive ending: they form no token, and the token is marked possessive.
3. **Equal tokens.** Two tokens are equal when their forms with ASCII letters lowercased are
   equal (no other case mapping), or when the shorter form has at least 3 code points and the
   longer one is:
   - the shorter form followed by `s` or `es`; or
   - the shorter form, if it ends in `y`, with the `y` replaced by `ies`.

   So `rule` equals `Rules`, `policy` equals `policies` and `cache` equals `caches`. Irregular
   plurals (`analyses`, `indices`) are not equal to their singulars.
4. **Joined tokens.** Two consecutive tokens are joined when the text between them, not counting
   a possessive ending, is either one or more spaces or tabs, or exactly one of `-`, `_`, `.`,
   `/` and U+2013. Masked text between them is never joining. A line break or `. ` ends a
   phrase.
5. **Labels.** A concept's labels are its `name`, each of its `aliases` and its `id`, each cut
   into tokens by rule 2, so an id splits at `-`, `_` and `.`. These labels are dropped:
   - a label with no token;
   - a one-token label of fewer than 3 code points;
   - a one-token label that is a stop word (rule 7).
6. **Matching.** Tokens are scanned from the first.
   - A label matches at token i when its n tokens are equal (rule 3) to tokens i to i+n-1, and
     each of those tokens is joined to the next.
   - Among the labels that match at i, take those of greatest n. Their concepts, distinct by
     scope path and id, give one entry over tokens i to i+n-1: `linked` for one concept,
     `ambiguous` for more. The scan goes on at token i+n.
   - With no match, the scan goes on at token i+1.
7. **Definite descriptions.**
   - **Start.** A description starts at a token whose lowercase form is a determiner: `the`,
     `this`, `that`, `these`, `those`, `our`, `your`, `their` or `my`. It also starts at a
     possessive name: a possessive token whose first character is A to Z and whose lowercase
     form is neither a stop word nor `let` ("Denise's", but not "Let's" or "What's"). That token
     is part of the description. A determiner with a possessive ending ("that's") starts none,
     because it is a contraction.
   - **Content tokens.** It continues with content tokens, each joined to the one before. A
     content token is one whose lowercase form is not a stop word. The description ends at the
     first token that is not joined, is a stop word, or would be its fifth content token. It
     needs at least one content token, and its starting token does not count as one.
   - **Order.** Descriptions are found from left to right and do not overlap. After a
     description, the search goes on at the token after its last token. After a start that has
     no content token, it goes on at the next token.
   - **Stop words:** a, an, the, this, that, these, those, our, your, their, my, its, and, or, but,
     nor, so, to, for, with, from, in, on, at, by, of, as, into, onto, over, under, per, via,
     about, after, before, between, during, through, within, without, than, then, if, when,
     while, where, which, who, whom, whose, what, why, how, is, are, was, were, be, been, being,
     am, do, does, did, has, have, had, will, would, shall, should, can, could, may, might, must,
     not, no, it, we, you, they, i, he, she, him, her, them, us, me, there, here, also, just,
     only, very.
   - **Referential.** A description is referential if any of these hold:
     1. it starts with `our`, `your`, `their` or `my`, or with a possessive name;
     2. one of its content tokens is an anchor word: last, previous, earlier, prior, original,
        agreed, approved, same, usual, old, existing, current, latest, revised, updated, final,
        new, other, standard;
     3. one of its content tokens is in title case: an ASCII capital followed by an ASCII
        lowercase letter ("the March review"). A name after the noun is a content token too, so
        "the cap Denise gave us" gives the description "the cap Denise gave";
     4. the token right after it is joined to it and is one of these:
        - `from`;
        - `we`, `you`, `they`, `i`, `he` or `she`;
        - `that` or `which`, joined to one of those pronouns.
   - **Unresolved.** A referential description none of whose tokens is in a `linked` or
     `ambiguous` entry gives an `unresolved` entry over its tokens.
8. **Output.** The entries are listed in text order. Each entry has:
   - `kind`: `linked`, `ambiguous` or `unresolved`;
   - `text`: the message from its first token to the end of its last token, including a
     possessive ending;
   - `candidates`: for `linked` and `ambiguous`, the concepts as `[scope path, id]`, sorted.
     For `unresolved` it is empty.

   Offsets are diagnostics only (§3.2).
9. **In a packet.** The primaries are the `linked` concepts in order of first mention, each once.
   `ambiguous` and `unresolved` entries become open questions, so the packet is
   `needs_clarification`.

**Not linked:** a pronoun on its own ("it", "that one"), because a description needs a content
token; an indefinite phrase ("a retention rule"); a description that is not referential ("the
config"); and an irregular plural of a label.

## 4. Scope and resolution

### 4.1 Scopes

Every 0.2 concept has `scope`, its section path (default `[]`). Sections are implicit: a section
exists when some concept's path passes through it.

### 4.2 Resolving a target from concept C, whose scope path is P = [s1, ..., sn]

1. **Package-qualified** (`pkg:...`).
   - The package must be imported; otherwise the reference is `unresolved` ("not imported").
   - The rest of the target is resolved from the package root, and it must be listed in the
     package's `exports`; otherwise it is `unresolved` ("not exported").
2. **Section-qualified** (`a/b/id`, no package). The path is absolute from the root and must exist
   exactly; otherwise the reference is `unresolved`.
3. **Unqualified** (`id`). Try the scope paths P, then [s1, ..., s(n-1)], and so on up to [], in
   that order. The first path that defines `id` wins, and the reference is `resolved`.
   - If a definition at an enclosing path is hidden by the winner, the result also carries the
     flag `shadowed`.
   - Unqualified names never fall back to imports in this draft (§11, decision D1).
4. **Not visible.** If no path from step 3 defines `id`, count its definitions at other paths:
   - 2 or more: `ambiguous`, listing each candidate's qualified form;
   - exactly 1: `unresolved`, with the hint "defined at `w03`; write `[[w03/id]]`";
   - 0: `unresolved`.
5. **Pins.** If the target carries a digest, the resolved concept's full content hash (§7.2) must
   equal it. Otherwise the result is `hash_mismatch`, and the found concept is still reported.
6. **Cycles.** After resolution, the `depends_on` relations form a graph. Every strongly connected
   component with more than one member is reported as a cycle (Tarjan's algorithm, members sorted,
   components in order of their smallest member). A reference whose two ends are in one such
   component carries the flag `cycle`.

The classes are `resolved` (optionally flagged `shadowed` and/or `cycle`), `unresolved`,
`ambiguous` and `hash_mismatch`, plus the `malformed` lint (§3.2). A packet's report adds one
more, `left_out` (§4.3).

An `unresolved` result carries one `reason` (draft 2):

| Reason | When |
|---|---|
| `not_imported` | step 1: the package is not imported |
| `not_exported` | step 1: the package does not export the target, whether or not it defines it |
| `not_defined` | step 2: nothing at that exact path; step 4: no definition anywhere |
| `not_visible` | step 4: exactly one definition, at a path the scope rule cannot see; it is the single entry of `candidates`, and the hint is rendered from it |
| `malformed` | a relation target outside the grammar (§4.4, item 1) |

### 4.3 Receiver parity

- **What a packet carries.** Every concept's `scope`, and its `imports` with their hashes.
- **What the report is computed against.** The packet's resolution report is computed against the
  packet's own concepts and imports, not the sender's whole workspace.
  - A reference whose target exists in the workspace but was left out of the closure is reported
    as `left_out`, with the closure's reason (§5).
- **What the receiver must get.** A receiver that re-resolves the packet MUST get the identical
  report.
  - A self-contained packet needs nothing else.
  - A pinned-import packet needs the named packages.
- **A hazard for the closure (draft 2).** A self-contained import entry carries only the imported
  concepts the closure uses. The closure must embed every import-resolved reference of every
  closure concept, or list it as `left_out`. Otherwise the sender reads `resolved` where the
  receiver reads `not_exported`.
- **A known gap, found in draft 6 (EXP-0028) and closed by a draft default in draft 7
  (EXP-0029).**
  - **The case.** A pinned reference `[[c@sha256:…]]` is `hash_mismatch` when the nearest `c`
    visible from it has another digest. Through draft 6, neither the closure nor `left_out` kept
    that nearest concept, so a packet might not carry it. The receiver's search then went on
    outward. If the packet carried an outer `c` whose digest is the pin, the receiver read
    `resolved`, and in drafts 4 and 5 the packet could be `ready`. Draft 6's §9 packet choice 10
    made `build` refuse it.
  - **Example.** `s/a depends_on c@<digest of the root c>`, with `s/c` and the root `c`
    defined, and primaries `s/a` and `c`. The workspace says `hash_mismatch` against `s/c`; the
    draft-6 packet said `resolved` to the root `c`.
  - **The other blocking classes cannot flip.** A packet's concepts are a subset of the
    workspace's. So a reference that is unresolved or ambiguous there finds no more in the packet,
    and still blocks.
  - **Possible fixes listed in draft 6:**
    1. carry the mismatched concept, as a closure concept at the depth limit;
    2. a `left_out` form that keeps the block;
    3. a receiver rule that a pinned reference resolving past an unfilled scope blocks. The
       receiver cannot see that, so this one would need sender data too.
  - **Draft 7 takes fix 2, as a draft default for the owner:** §5 closure choice 9 lists the
    reference as `left_out` with reason `hash_mismatch`, and §9 packet choice 11 makes that entry
    block. It needs no new field: the receiver does not get `resolved_to` or the digest of a
    concept it does not hold, and the rendering does not name it. Fix 1 was set aside because it
    would carry a concept the pin says was not meant, with its references, and a budget could
    still cut it.
  - **Tests.** `tests/test_packet02.py` (`PinMismatch`): the example builds, blocks and loads;
    the entry is listed under every setting; a carried mismatched concept needs no entry; with
    closure choice 9 undone, packet choice 10 refuses the packet again. The intent property test
    met the case once in 300 packets (seed 98), and all three property tests now expect no
    refusal. No EXP-0024 workspace has a pinned reference.
- **Cycle flags (found by session 32's review; older than draft 7; not fixed).** A packet's
  `cycle` flags are computed over the `depends_on` edges the packet itself resolves, including the
  edges of references the closure left out, read against the packet's concepts. Such an edge can
  point at another concept than in the workspace. So a packet can flag a reference `cycle` where
  the workspace does not. Example: root `c depends_on s/a`, `s/a depends_on c@<digest of the root
  c>`, and `s/c`. The workspace's `s/a` edge goes to `s/c`; the packet's goes to the root `c`, so
  it flags `c depends_on s/a` as `cycle`. With an unpinned `c` and `follow: []` the packet is
  `ready` with the same flag. Flags do not change a class or the status, and the parity guard
  compares classes only. In the reviewer's fuzz: 24 spurious flags in 10 packets, from
  `not_followed` (6), `hash_mismatch` (3), `budget` (1) and `depth` (1) entries. Whether flags must
  agree with the workspace is for the owner. One fix would leave left-out references' edges out of
  the packet's cycle graph, in sender and receiver alike.

### 4.4 Resolver choices (draft 2)

`tbs/resolver.py` makes these choices where draft 1 was open or silent. They are listed so the
owner can overrule them.

1. **A relation target outside the grammar** (for example `Bad Id`) is an entry: `unresolved`,
   reason `malformed`. A relation has to point at a concept. Malformed text inside a text field
   stays a lint, as §3.2 says, and does not block a packet.
2. **`not_exported` is the only reason after the import check.** "Defined but not exported" and
   "not defined" give the same reason. A self-contained packet carries only the imported concepts
   it uses, so a receiver cannot tell the two cases apart, and a finer reason would break §4.3.
3. **Flags go on every reference that found a concept, `hash_mismatch` included.** `shadowed`
   describes the lookup, and the class says whether the result is acceptable.
4. **Cycles.**
   - Edges: only `depends_on` relations make edges, and only those that found a concept in the
     same unit (`resolved` or `hash_mismatch`). Imports cannot close a cycle, because packages
     cannot import back.
   - Flag: the `cycle` flag goes on a reference of any `via` (any relation type or `text`) whose
     two ends are in one component, as step 6 reads.
   - Self-loops: a component of one member, so not a cycle. `Concept.validate` already reports a
     concept that relates to itself.
5. **Canonical order.** The report lists concepts by qualified form (`a/b/id`) in code-point
   order. Within a concept it follows §3.3 order: relations as written, then text fields. A sender
   and a receiver then get the same list however they store concepts.
   - Positions inside one string are in the same order in Python and JavaScript, even though the
     offsets themselves differ (§3.2).

Measured on the 56 committed Cycle 1 packets (EXP-0023). Each packet's own concepts were resolved
at scope `[]`.
- **Relation targets.** 287 of the 288 resolve.
- **The `unresolved` one** is the corpus's only 0.1 note. It is in the bootstrap handoff:
  ``context `paired-handoff-benchmark` depends_on `runner-handoff-log`, not included (closure
  depth 1)``. Against the packet's own concepts it reads `not_defined`. A 0.2 packet's report
  would list it as `left_out`, reason `depth` (§4.3, §5).
- **Cycles.** There are two `depends_on` cycles, which 0.1 never reported:
  - `go-no-go` and `rollback-triggers`;
  - `paging-ack-timeout` and `paging-routing`.

## 5. Closure

Inputs:
- the workspace;
- the ordered primary targets;
- `follow`, the relation types to follow (default `depends_on`, `part_of`, `refines`);
- `text_refs`, whether to follow in-text references (default on);
- `depth` (default unlimited);
- `max_concepts` and `max_chars`, the rendered characters in the chosen rendering (default none).

The algorithm is a deterministic breadth-first search:

1. Start a queue with the primaries in order, at depth 0.
2. Take the next concept C. Admit it if both budgets still allow it. Otherwise record it as
   `left_out` with reason `budget`, and do not expand it.
3. If C's depth is below `depth`, go through C's references in order (§3.3):
   - followed and resolved inside the workspace, and not yet seen: queue it at depth + 1;
   - resolved to an import: record it under `imports` (embedded or pinned, §8);
   - a relation type not in `follow`: record it as `left_out` with reason `not_followed`;
   - unresolved, ambiguous or hash mismatch: record it in the resolution report only. These are
     ADR-0004's "undefined target" cases, and they make the packet `needs_clarification`.
     A hash mismatch against a workspace concept is also listed as `left_out` with reason
     `hash_mismatch` (choice 9, draft 7), at any depth.
4. If C is at the depth limit, record each followed reference whose target is not in the closure
   as `left_out` with reason `depth`.

Each `left_out` entry is `{from, via, target, reason}`.
- `via` is a relation type or `text`.
- `reason` is one of `not_followed`, `depth`, `budget` or `hash_mismatch` (draft 7).
- Entries are listed in discovery order.

**Minimality, as tested.** Every concept in the closure is reachable from a primary through
followed references within `depth`. Every followed reference of a closure concept either points
into the closure or has a `left_out` entry. Without budgets, the closure is the unique least set
that contains the primaries and is closed under followed references up to `depth`.

**0.1 mode.** This mode MUST reproduce Cycle 1's packets byte-identically:
- `follow` is all seven relation types, `depth` is 1, `text_refs` is off and there are no budgets;
- the notes are 0.1's exact strings, with literal backticks:
  - `` `<from>` <type> `<target>`, which is not defined in the workspace ``
  - `` context `<from>` <type> `<target>`, not included (closure depth 1) ``

**Closure choices (draft 3, implemented in `tbs/closure.py`; choice 7 is draft 4, choice 8 draft
6, choice 9 draft 7).** This section left these open. Each is for the owner to confirm.
1. **A `left_out` entry is kept only if its target is not in the final closure.** A `related_to`
   reference to a concept that another path brought in is not listed, because nothing was left
   out. The check runs after the search, so budget cuts count.
2. **Imports are recorded whether or not the reference is followed**, so a self-contained packet
   can embed every import-resolved reference (§4.3).
3. **A budget entry names the reference that first discovered the concept.** A primary cut by a
   budget has `from` empty and `via` `primary`.
4. **In-text references with `text_refs` off are not followed**, and are listed as
   `not_followed` when they resolve inside the workspace.
5. **At the depth limit**, an unresolved reference is listed both as `left_out` with reason
   `depth` (when followed) and in the resolution report.
6. **The 0.1 notes come from the closure:**
   - an unresolved relation target of a primary gives the "not defined" note;
   - a followed reference of a depth-1 concept that is not in the closure gives the "closure
     depth 1" note, even when its target is undefined, as in 0.1.

   Checked in `tests/test_closure.py`:
   - on 300 generated workspaces, the 0.1-mode packet equals `Composer.compose` in JSON and
     markdown;
   - all 55 saved Cycle 1 sender packets are rebuilt identically.
7. **At the depth limit, a reference that is not followed is still listed** (draft 4), as
   `not_followed`, when it resolves to a workspace concept outside the closure. Step 4 above
   listed only followed references there. A packet then reported the target as undefined, or, if
   the packet carried another concept with that id at an outer scope, as that concept (§4.3).
   Found while writing §4.3 for packets, not from benchmark data; `tests/test_closure.py` has a
   case for it, and the packet's property test exercises it. The 0.1 notes use only `depth`
   entries, so 0.1 mode is unchanged (both checks above still pass).
8. **Every followed reference to a concept the budget cut is listed** (draft 6), not only the
   reference that discovered it (choice 3).
   - **Order.** At the cut, the discoverer's entry comes first, then the other references found
     before the cut, in discovery order. A reference found after the cut is listed when it is
     found.
   - **Why.** Step 2 queues a concept once. So a second reference to a cut concept had no
     `left_out` entry, and the packet resolved it against its own concepts: as undefined, which
     blocks falsely, or, when the packet carried a concept with that id at an outer scope, as
     that concept, in a `ready` packet. This is the misreading packet choice 1 prevents.
   - **Found** in session 31, by reasoning through the receiver's replay (§9, packet choice 9),
     not from benchmark data. `tests/test_packet02.py`'s property test had no budgets. Its new
     budgeted variant would have caught it: on 300 seeded workspaces, a reference to a workspace
     concept the packet does not carry must be `left_out`.
   - **Unaffected:** without a budget nothing changes, so 0.1 mode and every EXP-0024 packet are
     byte-identical.
   - **Checked:** `tests/test_closure.py`, `tests/test_packet02.py` (`BudgetCuts`,
     `test_generated_with_budgets`) and the shared case
     `budget-cuts-a-concept-two-carried-concepts-refer-to`.
9. **A pin that does not match is listed** (draft 7, a draft default for the owner; it closes
   draft 6's known gap, §4.3).
   - **The rule.** A reference of a closure concept whose pin is not the digest of the workspace
     concept it finds (`hash_mismatch`, that concept not an import) is never followed. It is
     listed as `left_out` with reason `hash_mismatch`, whatever `follow`, `depth` and the budgets
     say, in discovery order. Choice 1 applies: if the closure carries the mismatched concept
     anyway, the entry is dropped, and the receiver finds that concept and recomputes the mismatch.
   - **What a packet makes of it.** §9 packet choice 11: the entry blocks.
   - **Why this form and not the others** listed in §4.3. Carrying the mismatched concept would
     queue a concept the pin says was not meant, with its own references, and a budget could
     still cut it. A receiver rule cannot work without sender data. The entry needs no new field:
     `{from, via, target, reason}` with one new reason.
   - **What the receiver cannot check.** It does not hold the mismatched concept, so the mismatch
     is a sender claim. The claim can only make a packet block. `load` checks that it is on a
     pinned reference without a package (a package-qualified reference never searches outward),
     and that the packet does not resolve the reference to a concept it carries at the
     reference's own scope or, for a section-qualified target, at that path.
   - **Unaffected:** the closure's concepts and their order, and every packet without a
     mismatched pin. Every EXP-0024 packet is byte-identical (no task has a pinned reference).
   - **0.1 mode does not apply it** (`compose_01` passes `list_mismatches=False`). Cycle 1 had no
     pins. Its composer reads a pinned target as an undefined id. Draft 6's closure matched that
     for a pin that does not match, at depth 0 and at depth 1, and still does. With this choice,
     the depth-1 case lost its "closure depth 1" note, which a probe in session 32 showed before
     the switch was added. A pin that matches already differed before draft 7: the closure
     follows it. `tests/test_closure.py` (`test_pinned_targets`) holds all four cases.
   - **Checked:** `tests/test_packet02.py` (`PinMismatch`, and the three property tests, which now
     expect no refusal from `build`), the shared case
     `pinned-reference-whose-nearest-target-has-another-digest` and four rehashed rejects
     (EXP-0029).

## 6. Recursive inlining (a rendering option, off by default)

- At each reference's point of use in a rendered text field, the renderer appends the target's
  definition after the reference text, as `name [= definition]`.
- The inlined definition's own references are inlined in turn, up to depth k.
- A target already on the current inlining path is not inlined again but rendered as a plain
  reference, so cycles terminate.
- The renderer reports the characters inlining added. Before any receiver sees inlined packets,
  that cost is measured on saved packets (ADR-0004).

**Inlining choices (draft 3, implemented in `tbs/inline.py`, tested in `tests/test_inline.py`).**
Each is for the owner to confirm.
1. **A "plain reference" is the reference text as written** (`[[...]]`). It is used for a target
   on the path, at the depth limit, and for a reference that does not resolve (`unresolved`,
   `ambiguous` or `hash_mismatch`).
2. **The concept whose field is rendered starts the path**, so it never inlines a reference to
   itself.
3. **What is inlined** is the target's `definition` only. Nested references resolve from the
   target's own scope, and an imported target resolves inside its package.
4. **Text masked by §3.2** holds no references, so it is never inlined.

Cost on saved packets has not been measured yet: no Cycle 1 packet has an in-text reference.

**In a packet (draft 4).** `tbs/packet02.py` renders inlined packets with
`render_markdown(doc, inline_depth=k)`; `inlining_added` gives the characters added. References
resolve against the packet (§4.3). A reference listed in `closure.left_out` stays as written, even
when the packet carries another concept with that id at an outer scope: inlining that concept's
definition would hand the reader the wrong meaning (§9, packet choice 1). `tbs/inline.py` gained
an optional `skip` hook for this; without it, behaviour is unchanged.

## 7. Hashes and bytes

### 7.1 The 0.1 rule (unchanged, documented exactly)

- **Concept.** `"sha256:"` followed by the first 16 hex digits of the SHA-256 of
  `json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`, encoded as UTF-8.
  - `d` is the concept's fields without `version`, `source` and `confidence`.
  - Its relations are sorted `[type, target, note]` triples.
- **Packet.** `"sha256:"` followed by the first 16 hex digits of the SHA-256 of
  `json.dumps({"intent": intent, "concepts": sorted(concept hashes), "primary": sorted(primary)},
  sort_keys=True, separators=(",", ":"))`.
  - This call leaves `ensure_ascii` at its default, so non-ASCII text in the intent is hashed as
    `\uXXXX` escapes, unlike the concept hash.
  - JavaScript's `JSON.stringify` does not escape non-ASCII, so a JavaScript verifier has to
    escape it explicitly.
- **Not hashed:** `notes`, `sender`, `receiver`, and the derived `status` and `open_questions`.
- **Checked against the code** (session 13). On a concept with non-ASCII text and a packet with a
  non-ASCII intent:
  - both formulas above reproduce `content_hash()` and `packet_hash()`;
  - the packet formula with `ensure_ascii=False` does not.
- **Strength.** 16 hex digits detect accidental change. They do not detect a deliberate collision,
  which needs about 2^32 attempts.
- **Key order** (draft 1). `sort_keys` orders keys by code point. JavaScript's default sort
  compares UTF-16 units, which puts characters above U+FFFF before U+E000 to U+FFFF. So a
  JavaScript verifier must sort keys by code point. The same applies to every 0.2 hash.

### 7.2 The 0.2 rule

- **Digest:** `"sha256:"` followed by all 64 lowercase hex digits.
- **Canonical JSON, one rule for every 0.2 hash:** `json.dumps(x, sort_keys=True,
  separators=(",", ":"), ensure_ascii=False)`, encoded as UTF-8.
- **Concept:** 0.1's field rule applied to the 0.2 fields, so `scope` and `aliases` are covered,
  with the full digest.
  - The implementation is `tbs/canonical.py`, `concept_digest`.
  - As in 0.1, only relations are sorted. They become `[type, target, note]` triples, compared
    item by item in code-point order. `aliases`, like `constraints`, are hashed in the order
    written.
  - Missing fields take 0.1's defaults, so a sparse concept and its filled-in form hash alike.
  - Shared cases: `docs/protocol/conformance/digests-0.2.json` gives, for each input, the exact
    canonical string, written by hand, and its digest. A port that differs can tell whether its
    canonical form or its hashing is wrong. The cases cover code-point order against UTF-16
    order, string escapes, U+2028 and DEL, which stay raw, and the rejects.
  - Checked on all 596 committed Cycle 1 concepts (`tests/test_resolver.py`): dropping `scope` and
    `aliases` and cutting the digest to 16 hex digits gives back each concept's 0.1 hash.
- **No portable form, so rejected** (draft 2): NaN and infinities, which Python writes as `NaN`,
  which is not JSON; and lone surrogates, which UTF-8 cannot encode. JavaScript's `TextEncoder`
  silently writes U+FFFD for a lone surrogate, so a JavaScript verifier must reject it explicitly.
- **Packet:** the canonical JSON of the whole packet object except `hash`. Notes, the closure
  report, imports and scope paths are all covered.
- **Package:** the canonical JSON of `{name, version, exports (sorted), concepts (sorted concept
  digests), imports (sorted by name)}`.
- **Numbers.** Values that enter a hash SHOULD be strings, integers, booleans, lists or objects.
  JSON floats are written differently by Python and JavaScript (`1.0` and `1`; `1e+16` and
  `10000000000000000`), so a float would break cross-language verification. `confidence`, the one
  float field today, is excluded from the hash.

### 7.3 File bytes

- A document is written as `json.dumps(doc, indent=2, ensure_ascii=False)`, in schema field order,
  followed by one newline. That is Cycle 1's practice: the committed bootstrap handoff is
  `to_json()` plus a newline.
- Loading a file and writing it back MUST reproduce its bytes.
- The same inputs MUST give the same bytes.
- **Portability notes for a JavaScript writer** (draft 5, found while pinning the packet cases).
  `JSON.stringify(doc, null, 2)` writes the same layout as Python's `indent=2`, with `": "` after
  keys and raw non-ASCII. Three things differ:
  1. **Floats.** Python writes `1.0` and `1e-07`, and JavaScript writes `1` and `1e-7`. A concept
     document's `confidence` is a float. It is outside every digest, but it is in the file bytes.
     So a port reproduces a file's bytes only when both languages write every `confidence` the
     same way, as they do the default `0.5`.
  2. **Integer-like keys.** A JavaScript object lists keys such as `"10"` before all other keys,
     whatever their order in the file. An attribute object with such a key therefore changes
     order in a JavaScript round trip. Digests are unaffected, because canonical JSON sorts keys.
  3. **Attribute values in markdown** (§9 choice 7) are Python's `json.dumps(value,
     ensure_ascii=False)`, with `", "` between items and `": "` after keys, for example
     `["x", "y"]`. `JSON.stringify` writes `["x","y"]`, so a port has to add the spaces.

  The shared packet cases avoid 1 and 2, and they include an instance of 3.

## 8. Packages: `tbs.package/0.1`

| Field | Content |
|---|---|
| `schema` | `tbs.package/0.1` |
| `name`, `version` | as in §2 |
| `exports` | targets (`id` or `a/b/id`) of concepts in the package |
| `concepts` | `tbs.concept/0.2` concepts, each with its hash |
| `imports` | `[{name, version, hash}]` |
| `hash` | the package digest (§7.2) |

- Every export names a concept in the package.
- References inside a package resolve by §4, with the package root as the root.
- An import cycle between packages is an error.
- **Two packet modes:**
  - **Self-contained:** each import entry carries the imported concepts the closure uses
    (`imports[].concepts`). They are not put in the packet's own `concepts`, so their ids cannot
    clash with the sender's.
  - **Pinned:** each import entry carries only `{name, version, hash}`, and references carry
    digests. The packet is smaller, but the receiver needs the packages.
- **Tamper detection, as tested:** changing any byte of a concept's meaning fields, an export or an
  import changes the package digest, and verification fails.

**Package choices (draft 3, implemented in `tbs/package.py`, tested in `tests/test_package.py`).**
Each is for the owner to confirm.
1. **Order.** Concepts are listed in canonical order, by qualified key. Exports are sorted and
   unique. Imports are sorted by name and unique, and a package may not import itself. `load`
   rejects unsorted or repeated exports and imports, so every package has one byte form.
2. **A `tbs.concept/0.2` document** is `schema`, the fields in schema order, then `hash`, which
   is the full digest. An empty relation `note` is left out, as in 0.1 documents.
3. **What the digest leaves out.** A concept's `confidence`, `source` and `version` are outside
   the concept digest, as in 0.1, so they are outside the package digest too. Changing them is not
   tampering.
4. **Import resolution** needs an exact match of name, version and hash. A stale pin is an error,
   not a fallback to another version.
5. **Import cycles** are found across a set of packages (`import_cycles`), because one package
   cannot see a cycle on its own.

## 9. Packet fields: `tbs.packet/0.2`

| Field | Content |
|---|---|
| `schema` | `tbs.packet/0.2` |
| `intent` | string; may contain references |
| `sender`, `receiver` | strings |
| `status` | `ready` or `needs_clarification` (derived) |
| `primary` | the targets the sender selected, in order |
| `concepts` | the closure, in breadth-first order |
| `imports` | `[{name, version, hash, concepts?}]` (`concepts` only when self-contained, §8; draft 4 always writes the field, possibly empty) |
| `closure` | `{follow, text_refs, depth, max_concepts, max_chars, left_out}` |
| `resolution` | `[{from, field, via, target, class, flags, reason?, resolved_to?, digest?, candidates?}]` (optional; receivers recompute it and compare). Draft 2 adds `via` (relation type or `text`), `reason` (§4.2, on `unresolved`) and `digest` (the found concept's digest, on `hash_mismatch`). Draft 4 adds class `left_out`, with the closure's `reason` (packet choice 1). |
| `mentions` | (draft 4, D8 draft default) the mention linker's `ambiguous` and `unresolved` entries over the intent: `[{kind, text, candidates}]`, candidates as qualified targets |
| `open_questions` | derived from the concepts |
| `notes` | strings, hashed in 0.2 |
| `hash` | the packet digest (§7.2) |

`status` is `needs_clarification` if any of these hold:
- a concept has an open question or no definition;
- a reference is `unresolved`, `ambiguous` or `hash_mismatch`;
- `mentions` is not empty (draft 4).

**Packet choices (draft 4, implemented in `tbs/packet02.py`, tested in `tests/test_packet02.py`;
choice 8 and the last paragraph of choice 7 are draft 5, choices 9 and 10 are draft 6).** Each is
for the owner to confirm.
1. **Resolution is computed against the packet** (§4.3), its concepts and its imports. A
   reference listed in `closure.left_out` (matched on `from`, `via` and `target`) gets class
   `left_out` and the closure's `reason`, whatever the packet's own concepts would make of it.
   `left_out` does not block. This is how §4.3's "reported as `left_out`" is written in the report.
2. **`closure.left_out` lists only references to workspace concepts.** A reference at the depth
   limit whose target does not resolve was not left out: it is undefined. The packet reports it
   in `resolution` as the packet resolves it, which blocks. A receiver can then recompute the
   whole report from the packet alone. `tbs/closure.py` still lists it, because the 0.1 notes
   need it.
3. **The packet digest** (§7.2) is computed with every concept document, in `concepts` and in
   `imports[].concepts`, replaced by its digest. So `confidence`, `source` and `version` stay
   outside it, as in packages, and no float enters it. Field order inside the hashed object does
   not matter (keys are sorted), but list order does: concepts are in breadth-first order.
4. **Mentions** (D8, draft default) hold each distinct linker entry once, in text order. They are
   a sender claim: hashed, not recomputed, because the receiver does not hold the workspace.
5. **A packet may have no primaries**, for a message whose mentions link nothing. Its closure is
   then empty. It still needs an intent. A primary cut by a budget stays in `primary`, the
   sender's choice, and its `left_out` entry (`via` `primary`) explains its absence.
6. **Fields** are written in the order of the table above. `resolution` is optional (D6); every
   other field is always present, and `imports` and `mentions` may be empty lists.
7. **Markdown** follows the 0.1 rendering. It adds:
   - qualified ids;
   - `also called` for aliases;
   - in "Clarify before acting": the message's open mentions first, then concept questions,
     missing definitions and blocking references;
   - "Imported concepts" (self-contained mode) and "Imports" (pinned mode);
   - "Left out", with each reason in words.

   Attribute values that are not strings are written as JSON. 0.1 wrote Python's `repr`, which a
   JavaScript port cannot reproduce. A multi-line intent goes below the title.

   Draft 5 adds two rules. A blocking reference in the intent is labelled `[message]`. In a
   self-contained packet, a `not_exported` reference reads "is not exported by its package, or
   this packet does not carry it". The class covers both cases (§4.4, item 2), and the draft 4
   words, "is not exported by its package", were wrong whenever the package does export the
   concept.
8. **The intent's references** (draft 5). §3.2 lists the intent as a text field, but drafts 1 to
   4 never read it. A message containing `[[ghost]]` therefore compiled to a `ready` packet.
   - **Resolution.** Each reference is resolved from the root (scope `[]`).
   - **In `build`.**
     - One that resolves to a workspace concept is a primary, after the given primaries, in
       order of position.
     - One that resolves to an imported concept is carried as an import, embedded or pinned
       (§8).
     - With `compile_message`, the linked concepts come first. The linker takes no token from
       inside a reference, so a link the sender accepted as `[[id]]` reaches the packet only by
       this rule.
   - **In the report.**
     - Intent references come first, as `from: ""`, `field: "/intent"`, `via: "text"`. The
       empty source sorts first in the canonical order (§4.4, item 5).
     - They are resolved against the packet like every other reference (choice 1), so one that
       is undefined, ambiguous or pinned to the wrong digest blocks.
     - One whose target, without its pin, is a primary that a budget cut (`via` `primary`) is
       `left_out` with that reason.
   - **A known asymmetry.** A reference that does not resolve in the workspace is not a primary,
     so the packet reports it as the packet resolves it. For example, `[[z]]` with `z` defined
     only at `s/z` reads `not_defined` in the packet, where the workspace says `not_visible`.
     It blocks either way.
   - **Checked.**
     - The cases and rejects in `docs/protocol/conformance/packets-0.2.json`, and
       `tests/test_packet02.py` (`IntentReferences`, 7 tests).
     - No EXP-0024 packet changes: no message there contains `[[`.
9. **Receivers check the closure** (draft 6; `tbs/packet02.py` lists it as its choice 10, because
   that list counts the import modes as a choice of their own). `load` replays §5 from the packet
   alone, after the field checks and before the report. The packet is rejected unless all of
   these hold.
    - **Settings.** `follow` lists relation types; `text_refs` is a boolean; `depth`,
      `max_concepts` and `max_chars` are null or non-negative integers. `build` refuses settings
      that `load` would reject.
    - **The replay.**
      - The search starts from the carried primaries, in order, and goes over the carried
        concepts' references (§3.3).
      - A reference that matches a `left_out` entry (on `from`, `via` and `target`) is not
        followed. Its reason must be the one the settings give it: `not_followed` for a reference
        outside `follow`, or an in-text one with `text_refs` off; `depth` for a followed one at
        the depth limit; otherwise `budget`, which needs a budget.
      - Concepts the budget cut took no part in the order of the others, because a cut concept is
        never expanded and admission depends only on what was admitted before it. So the replay
        MUST give exactly the carried concepts, in their order. That is minimality, reachability
        and breadth-first order in one check.
    - **Entries.**
      - Every `left_out` entry is a reference that a carried concept makes, or a primary the
        budget cut. A cut primary is told apart by its empty `from`, because a reference always
        has a source. So a relation whose type is the string `primary` is an ordinary reference.
      - No reference has two reasons.
      - Entries are listed once per occurrence of the reference.
      - Entries other than budget cuts are in discovery order.
      - **An impossible entry is rejected.** If the packet resolves a reference to a carried
        concept at the source's own scope, or through a section path, the sender found that same
        concept, so nothing was left out. Such an entry could hide a wrong pin (independent
        review, session 31).
    - **Budgets.**
      - The carried concepts are within `max_concepts`.
      - Their markdown blocks, as `build` measures them, are within `max_chars`.
      - With `max_concepts` alone, the first concepts queued are admitted, so a cut leaves
        exactly `max_concepts` concepts. No budget cut is found before the last carried concept
        is queued. A cut primary leaves no later primary, and no other concept, carried.
    - **Imports.** Every import entry, and every concept it carries, is used by a reference of a
      carried concept or of the intent.
    - **The intent** (choice 8). An intent reference that resolves to a carried concept names a
      primary.

    What a receiver still cannot check:
    - that the sender's workspace held nothing else;
    - that a reference the packet reads as undefined was undefined there;
    - the size of a concept the budget cut.

    A sender that drops a `left_out` entry and recomputes everything produces a consistent packet
    that says something else. Closure choice 8 is a sender rule for that reason, and the
    receiver cannot enforce it.

    **Checked:**
    - `tests/test_packet02.py`: `ClosureVerification` (10 tests) and three property tests (900
      packets, with budgets and with references in the intent), in which every honest packet
      loads;
    - 28 rehashed shared rejects (EXP-0028). Disabling any one check lets at least one shared
      reject load. The exception is the unused-entry check, which the per-occurrence count
      subsumes; it is kept for its message.
10. **`build` refuses a packet its receiver would misread** (draft 6; `tbs/packet02.py` choice
    11). After building, the sender compares each reference of each carried concept as the packet
    reads it with how the workspace reads it:
    - one that resolves locally must resolve to the same concept, or be `left_out` for a reason
      that does not block when that concept is not carried;
    - one that resolves to an import must resolve;
    - one that blocks must still block (choice 11 counts a `hash_mismatch` entry as blocking).

    On any difference, `build` raises `PacketError` naming the reference. In draft 6 the one known
    case was §4.3's known gap. This choice keeps both symptoms away from a receiver: the silent
    misreading, and an honest packet that `load` would reject because the misread reference
    changes the replay's order (the independent review's first case). With closure choice 8
    reverted, it also refuses the old budget misreading. It is a guard, not a fix. Draft 7 gives
    the gap a faithful form (closure choice 9, packet choice 11). Since draft 7 the guard also
    compares the intent's rows with the workspace's resolution from the root. The one case known
    to reach it now is a wrong pin in the intent to a primary the budget cut (choice 11, "Not
    covered"). It stays, so that a future defect is refused rather than sent.
11. **A `left_out` entry with reason `hash_mismatch` blocks** (draft 7, a draft default;
    `tbs/packet02.py` choice 12). The resolution report gives it class `left_out` with that reason,
    as for the other reasons, and `status` counts it with the blocking classes, so the packet is
    `needs_clarification`. The markdown lists it under "Clarify before acting": "`<target>`
    (`<via>`) is pinned to a digest that the concept it names does not have; this packet does not
    carry that concept", with "in its text" in place of "(`<via>`)" for an in-text reference.
    Under "Left out" the reason reads "its pin is not the digest of the concept it names".
    - **Receiver checks** (in the replay of choice 9): the entry is on a pinned reference without
      a package, whatever the settings. The nearest-scope check of choice 9 applies to it too.
    - **Not checkable:** the mismatch itself (closure choice 9). Removing the entry and also
      rewriting the report and the status gives a packet that loads; so does any edit made with
      the digest recomputed, because the digest is not a signature.
    - **Measured (EXP-0029)** on the packets of the three property tests (900 packets): 97
      carry such an entry (112 entries). Without the entry, 111 of those references read as
      `unresolved` in the packet and 1 (seed 98 of the intent test) as `resolved`, the misreading
      of drafts 4 and 5. (The first version of the measuring script replayed the first test's
      draws wrongly and gave 94 and 110; session 32's review found it.)
    - **Not covered: the intent.** An intent reference is resolved from the root, and §9 packet
      choice 8 reads one whose target, without its pin, names a primary the budget cut as
      `left_out` with reason `budget`, whatever its pin. A wrong pin there gave a `ready` packet
      while the workspace says `hash_mismatch` (found by session 32's review; older than draft 7).
      Draft 7 does not give it a faithful form. `build` refuses it instead (choice 10, which now
      compares the intent's rows too). A faithful form would need an intent entry in `left_out`,
      for the owner.

**Checked in `tests/test_packet02.py`:**
- the field order, the closure report and the resolution classes;
- the bytes round trip, and identical bytes from two builds;
- 18 kinds of tampering or malformed input, each rejected with `PacketError`. Changing
  `confidence` is not tampering;
- choice 1 against a shadowing concept, the depth limit, budgets and blocking references;
- mentions from linker v1, and a packet with no primaries;
- self-contained and pinned imports, and a missing or stale pinned package;
- a golden rendering;
- 0.1 packets loaded through `load_any`;
- since draft 7, `PinMismatch` (10 tests): closure choice 9 and packet choice 11 under each
  setting, the parity guard with choice 9 undone and with a blocking entry on a resolved reference,
  rehashed edits that `load` rejects (a package reference's entry among them), and the intent
  case `build` refuses.

A property test runs on the resolver's 300 seeded workspaces, which have sections, shadowing,
cycles, imports and pins. It uses random primaries, `follow`, `text_refs`, depth and import mode,
and checks receiver parity: loading the bytes recomputes the identical report, in any concept
order. It also checks agreement with the sender's workspace:
- a reference that resolves to a carried concept or an import resolves to the same target;
- a reference to a workspace concept that is not carried is `left_out`;
- a reference that blocks in the workspace still blocks. A mismatched pin whose concept is not
  carried is `left_out` with reason `hash_mismatch`; one whose concept is carried reads as
  `hash_mismatch` against that concept (draft 7).

Since draft 7 the property tests, with budgets and with intent references too, expect `build` to
refuse none of their 900 packets.

## 10. Conformance tests (what "verified compilation" means)

These follow ADR-0004 section 3.
- **Parser** (built in draft 1: `tests/test_references.py`):
  - the grammar examples;
  - code-span, fenced-block and URL masking;
  - the `malformed` lint;
  - a test that rejects Python-only regex syntax in exported rule data. `tbs/portable_regex.py`
    is that check. The shared patterns pass it, and the extension's exported rule data will have to
    pass it too.
- **Resolver:** one test per class and flag, and a seeded generator. The generator builds random
  workspaces with sections, shadowing, `depends_on` cycles and imports, and checks that sender-side
  and receiver-side resolution are equal.
  - Built in draft 2: `tests/test_resolver.py`.
  - There is one test per class, reason and flag. The same rules are in the shared cases of
    `docs/protocol/conformance/resolver-0.2.json`, with the expected reports written by hand.
  - The generator covers 400 seeded workspaces with sections, shadowing, cycles, imports with
    exports, and pins (correct, wrong in the last hex digit, all zero). Each is checked against an
    independent brute-force reading of §4.2.
  - Until packets exist, "receiver-side" means rebuilding the unit from JSON bytes, in shuffled
    concept order. That gives the identical report.
  - Tarjan's algorithm is checked against brute-force reachability.
  - Eight planted faults are each caught by the generator (EXP-0023).
- **Closure:** minimality, every `left_out` reason, budgets, and 0.1 mode byte-identical on the
  pinned Cycle 1 corpus (`tests/test_cycle1_packets.py`). Since draft 6, a receiver also replays
  the closure from the packet (§9 packet choice 9), and the packet property test runs with budgets
  as well (closure choice 8).
- **Inlining:** it terminates on cycles, respects depth k, and reports added characters.
- **Hashes and packages:** 0.1 and 0.2 rules, tamper detection, import resolution, and import
  cycles rejected.
- **Bytes:** the round trip reproduces the file, and two runs give identical bytes.
- **Packets** (draft 5): `docs/protocol/conformance/packets-0.2.json`, checked by
  `tests/test_packet_conformance.py` and EXP-0027.
  - **13 cases.** The inputs and the expected derived fields were written by hand from §3.2, §4,
    §5, §8 and §9: primaries, carried concepts in order, imports, the closure field, the
    resolution report, mentions, open questions and status.
  - **One hand-written canonical form.** Case `one-concept-ready` also has the canonical JSON of
    its packet digest and of its concept, so a port can tell whether its canonical form or its
    hashing is wrong.
  - **What is pinned from the Python reference**, and not written by hand: each packet document,
    the sha256 of its file bytes, its digest and its markdown renderings, including inlining at
    depths 1 and 2.
  - **22 rejects and 2 accepts**, as JSON Patch edits of a pinned packet.
  - **A receiver port** needs only the pinned packet and, for a pinned import, the package.
  - **Draft 6 (EXP-0028)** adds 2 cases and 23 **rehashed** rejects: 15 cases, 45 rejects and 2
    accepts in all.
    - A rehashed reject applies its patch, then sets `hash` to its pinned `hash_after`, the digest
      of the edited packet. The digest therefore verifies, and only a recomputed field can reject
      it.
    - A receiver that checks only digests rejects all 22 of draft 5's rejects and none of the 23
      rehashed ones, so the file now tells such a port from a verifier.
    - The new cases' expectations were written by hand and matched on the first run.
    - After the independent review, 5 more rehashed rejects: 15 cases, 50 rejects (28 rehashed).
  - **Draft 7 (EXP-0029)** adds 2 cases for closure choice 9 and packet choice 11 (default
    settings, and `follow: []`), and 4 rehashed rejects: 17 cases, 54 rejects (32 rehashed) and 2
    accepts. The expectations were written by hand and matched on the first run. Each new reject
    is rejected first by the check it was written for (the recomputed report, the reason check,
    the pinned-reference check and the nearest-scope check), and a digest-only receiver accepts
    all four. The `follow: []` case was added after the independent review, which found that a
    receiver accepting the entry only on a followed reference passed every shared case.

## 11. Open decisions

| # | Question | This draft |
|---|---|---|
| D1 | May an unqualified name fall back to imports? | No. With fallback, adding an import could change what an existing unqualified name means. |
| D2 | Section-qualified references `[[a/b/id]]`. They are not in ADR-0004's list, but strict lexical scope otherwise gives no way to refer into a section. | Added |
| D3 | Does the closure follow in-text references? | Yes, by default |
| D4 | The order in which budgets cut | Breadth-first order. The alternative is priority by relation type. |
| D5 | How a message written in prose gets references: sender-side linking or a deterministic mention linker (ADR-0004 section 5) | Not decided; it has to be decided before the cross-context benchmark is registered. Draft 1 recommends, pending the owner, a deterministic mention linker over concept names and D7 aliases. The CLI and the extension would offer its matches for the sender to accept as `[[id]]`, so sender-side linking becomes a UI on the linker's output. Reasons: the linker runs without a model, which is the property ADR-0004 section 5 names as TBS's distinct contribution (only the gold labels need labellers); and the measure is then the linker itself, not how diligent a sender is. Draft 3 specifies the rule as §3.4 (linker v1): case, word boundaries, plurals and which definite descriptions count as unresolved. EXP-0024 registered it as provisional. |
| D6 | Do packets carry the resolution report? | Optional. Receivers always recompute it and compare. |
| D7 | Concept `aliases` (names a mention linker may match) | Added as an optional list of strings. They are hashed, because they change what a message can refer to. |
| D8 | Where a packet carries the linker's questions about its message (§3.4 rule 9). §9's `open_questions` are derived from concepts, and an unresolved mention in the intent belongs to no concept. Found in draft 3, while EXP-0024's arm 3L was designed. | Not decided. Proposal: a hashed packet field `mentions`, which holds the linker's `ambiguous` and `unresolved` entries over the intent as `{kind, text, candidates}`. A non-empty `mentions` makes the packet `needs_clarification`. Receivers recompute it only if they hold the same workspace, so it is a sender claim, like `notes`. **Draft 4 implements this proposal as the draft default** (§9, packet choice 4), because EXP-0024's arm 3L needs a place for these questions. The owner may still choose otherwise. |
