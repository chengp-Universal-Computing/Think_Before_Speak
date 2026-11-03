# TBS protocol 0.2: references, scope, closure and packages (draft)

- Status: **draft 2** (runner session 26, 2026-11-03; draft 1 was session 25, draft 0 session 13).
  It is for the owner to review together with ADR-0004, which is itself only proposed.
- Implemented so far:
  - the reference parser of §3 (`tbs/references.py`, `tbs/portable_regex.py`,
    `tests/test_references.py`);
  - the resolver of §4.1 and §4.2 (`tbs/resolver.py`) and the 0.2 concept digest of §7.2
    (`tbs/canonical.py`), tested in `tests/test_resolver.py`;
  - shared cases for a JavaScript port, written by hand: `docs/protocol/conformance/digests-0.2.json`
    (10 digests, 6 rejects) and `docs/protocol/conformance/resolver-0.2.json` (10 units, 50
    entries).

  Closure, inlining, packets, packages and §4.3 receiver parity over packets are not built.
- §11 lists the decisions still open. None of D1 to D7 is settled; draft 1 adds a recommendation
  for D5. The resolver implements the draft defaults for D1 and D2.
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
  - the packet `intent`.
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
4. If C is at the depth limit, record each followed reference whose target is not in the closure
   as `left_out` with reason `depth`.

Each `left_out` entry is `{from, via, target, reason}`.
- `via` is a relation type or `text`.
- `reason` is one of `not_followed`, `depth` or `budget`.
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

## 6. Recursive inlining (a rendering option, off by default)

- At each reference's point of use in a rendered text field, the renderer appends the target's
  definition after the reference text, as `name [= definition]`.
- The inlined definition's own references are inlined in turn, up to depth k.
- A target already on the current inlining path is not inlined again but rendered as a plain
  reference, so cycles terminate.
- The renderer reports the characters inlining added. Before any receiver sees inlined packets,
  that cost is measured on saved packets (ADR-0004).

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

## 9. Packet fields: `tbs.packet/0.2`

| Field | Content |
|---|---|
| `schema` | `tbs.packet/0.2` |
| `intent` | string; may contain references |
| `sender`, `receiver` | strings |
| `status` | `ready` or `needs_clarification` (derived) |
| `primary` | the targets the sender selected, in order |
| `concepts` | the closure, in breadth-first order |
| `imports` | `[{name, version, hash, concepts?}]` (optional; `concepts` only when self-contained, §8) |
| `closure` | `{follow, text_refs, depth, max_concepts, max_chars, left_out}` |
| `resolution` | `[{from, field, via, target, class, flags, reason?, resolved_to?, digest?, candidates?}]` (optional; receivers recompute it and compare). Draft 2 adds `via` (relation type or `text`), `reason` (§4.2, on `unresolved`) and `digest` (the found concept's digest, on `hash_mismatch`). |
| `open_questions` | derived from the concepts |
| `notes` | strings, hashed in 0.2 |
| `hash` | the packet digest (§7.2) |

`status` is `needs_clarification` if any of these hold:
- a concept has an open question or no definition;
- a reference is `unresolved`, `ambiguous` or `hash_mismatch`.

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
  pinned Cycle 1 corpus (`tests/test_cycle1_packets.py`).
- **Inlining:** it terminates on cycles, respects depth k, and reports added characters.
- **Hashes and packages:** 0.1 and 0.2 rules, tamper detection, import resolution, and import
  cycles rejected.
- **Bytes:** the round trip reproduces the file, and two runs give identical bytes.

## 11. Open decisions

| # | Question | This draft |
|---|---|---|
| D1 | May an unqualified name fall back to imports? | No. With fallback, adding an import could change what an existing unqualified name means. |
| D2 | Section-qualified references `[[a/b/id]]`. They are not in ADR-0004's list, but strict lexical scope otherwise gives no way to refer into a section. | Added |
| D3 | Does the closure follow in-text references? | Yes, by default |
| D4 | The order in which budgets cut | Breadth-first order. The alternative is priority by relation type. |
| D5 | How a message written in prose gets references: sender-side linking or a deterministic mention linker (ADR-0004 section 5) | Not decided; it has to be decided before the cross-context benchmark is registered. Draft 1 recommends, pending the owner, a deterministic mention linker over concept names and D7 aliases. The CLI and the extension would offer its matches for the sender to accept as `[[id]]`, so sender-side linking becomes a UI on the linker's output. Reasons: the linker runs without a model, which is the property ADR-0004 section 5 names as TBS's distinct contribution (only the gold labels need labellers); and the measure is then the linker itself, not how diligent a sender is. Still to specify before registration: the matching rule (case, word boundaries, plurals) and what counts as an unmatched definite description. |
| D6 | Do packets carry the resolution report? | Optional. Receivers always recompute it and compare. |
| D7 | Concept `aliases` (names a mention linker may match) | Added as an optional list of strings. They are hashed, because they change what a message can refer to. |
