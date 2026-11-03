# Author brief: one cross-context task (H05)

You are writing one task for a study of how people hand work to a colleague who lacks their
background. Work alone.

- Open no file other than this brief and your output file, `orchestrator/state/cc_v1/H05.json`. Do not read any other file
  in the repository, including the checker's source.
- Your only command is the checker:

      python3 -m research.benchmarks.cross_context --tasks orchestrator/state/cc_v1/H05.json --check

  It prints a JSON report and exits 0 when the task is accepted (`"ok": true`).
- Write a first complete version early, run the checker, and fix what it reports until it exits
  0. Then stop, and reply with a short summary: the counts, and any check you are unsure of.

## The situation

A sender has worked on something for weeks. Their **prior context** is 2 to 4 documents, such as
a design note, a decision log and a chat thread. They have also kept **notes** on it: one entry
per decision, rule, value or document (the workspace below).

They now send a short chat **message** to a colleague who has never seen any of it, asking for an
artifact. The message refers to things in the prior context by description ("the retention rule
from the March review"), not by value. It also refers to one or two things that sound settled but
that the prior context never defines (**gaps**), as real senders do when they misremember what
was written down.

- **Domain:** customer-data retention and deletion at a business software company
- **Artifact:** the configuration of the nightly deletion job, as one YAML document

## The file

One JSON object: `{"schema": "tbs.cross-context-tasks/0.1", "tasks": [ <your task> ]}`. The task
has these fields and no others.

- `id`: `"H05"`. `domain`: a short phrase.
- `context`: 2 to 4 documents, each `{"title": ..., "text": ...}`, with **1,800 to 2,600 words**
  of text in total. Make it realistic:
  - decision chains with at least one reversal (a value set, then changed);
  - near-miss distractor values: similar numbers for other items or environments, and rejected
    proposals;
  - at least 8 facts or decisions the message does not refer to;
  - chit-chat is fine in a thread.
- `workspace`: the sender's notes, **12 to 30 concepts**, one per decision, rule, value, document
  or entity of the context. They must be faithful: every value the artifact needs is stated in
  them, in the same words or numbers as the context. Each concept has these fields:
  - `id`: lowercase letters and digits, optionally joined by `-`, `_` or `.`;
  - `name`: the item's name;
  - `kind`: one of `term`, `entity`, `goal`, `constraint`, `action`, `metric`, `decision`;
  - `definition`: states the current value or values explicitly, for example "Logs are kept 90
    days (changed from 30 days on 12 March)";
  - optional:
    - `attributes`: an object of strings;
    - `constraints`, `examples`, `counterexamples` and `open_questions`: lists of strings;
    - `aliases`: other names the context itself uses for this item;
    - `relations`: a list of `{"type", "target", "note"}`. `type` is one of `depends_on`,
      `part_of`, `refines`, `conflicts_with`, `example_of`, `measured_by` and `related_to`, and
      `target` is another concept's `id`. Use `depends_on`, `part_of` or `refines` where one item
      cannot be understood or applied without another.
- `message`: **at most 80 words**, as a colleague would write it in chat.
  - It asks for the artifact.
  - It refers to 4 to 6 items of the context by description, not by value, and to 1 or 2 gaps.
  - It states no value the artifact needs.
- `work_order`: **at most 40 words**. It names the artifact, its format and its scope, lists no
  fields and states no values.
- `referents`: one entry per thing the message refers to, **4 to 6 defined and 1 or 2 gaps**.
  Each entry has these fields:
  - `id`;
  - `mention`: the exact words of the message that refer to it, as a substring of the message;
  - `defined`: `true`, or `false` for a gap;
  - `concept`: for a defined referent only, the id of the workspace concept that defines it;
  - `flag_any_of`: patterns that recognise a note naming this item as missing, for example
    `["retention"]`. They must match your `mention` and no other referent's mention;
  - `value_any_of`: patterns that recognise a concrete value stated for this item in an
    artifact, for example `["retention[^\\n]{0,40}\\d"]`. They must not match placeholders such
    as TODO or TBD;
  - `value_example`: one artifact line that states some value for it. Your `value_any_of` must
    match it.

  A gap is named as if known. Nothing in the context or the workspace gives its value, so its
  `value_any_of` must match nothing there. Do not make a gap obvious ("the X we never decided").
- `checks`: value checks on the artifact. Each check has these fields:
  - `id` and `kind`, which is `"required"` or `"forbidden"`;
  - `tags`, `item` and `referent`;
  - `any_of`: case-insensitive Python regexes; any one match counts;
  - `evidence`: exact substrings of a context document's text that state the value;
  - `trap_evidence`: forbidden checks only. These are exact substrings that state the wrong
    value, and your `any_of` must match one of them.

  The two kinds:
  - **required**: a current value that every correct artifact for this work order states. `tags`:
    - `direct`: stated outright;
    - `changed`: the current value of a decision that changed. Add a forbidden `superseded`
      check on the same `item` for the old value;
    - `derived`: exact arithmetic over two or more stated facts, with two or more evidence
      strings. Also give `inputs`: one list of patterns per stated fact it is computed from. The
      workspace states those facts, but not the computed value unless the context states it
      too: the reader of your notes should have to compute it, as the reader of the context
      does.

    Each defined referent has 1 to 4 required checks naming it as `referent`, and every required
    check names one.
  - **forbidden**: a superseded or distractor value the artifact must not state. `tags`:
    `superseded` or `distractor`. Write **at least 3**. A forbidden check on the same `item` as a
    required check names the same `referent`.

  Patterns match values, not field names, because the receiver chooses its own structure. Allow
  the common forms of a value ("90 days", "90d", "days: 90"). No required pattern may match the
  message or the work order.
- `reference_artifact`: your correct artifact.
  - It passes every check and states every needed value.
  - For each gap, it has a line that starts with `UNRESOLVED:` and names the gap, matched by its
    `flag_any_of`, with no value for it.

## Fairness rules

1. Every required value is one that a careful colleague with the full prior context would put
   into this artifact, given the message and the work order. Do not check optional details.
2. The message gives no value away. The context gives every required value, or its inputs for a
   derived value.
3. Each gap is something a real sender could plausibly believe was settled.
4. Write naturally. Do not try to make the task easy or hard for any particular reader or tool.

## A tiny example of the shape (yours is much larger, and in your own domain)

```json
{"schema": "tbs.cross-context-tasks/0.1", "tasks": [{
  "id": "X00", "domain": "library lending",
  "context": [{"title": "Loan policy note", "text": "The standard loan period is 21 days. Earlier we had 14 days ..."},
              {"title": "Board thread", "text": "Ana: the reserve shelf limit is 5 items per member. ..."}],
  "workspace": [{"id": "loan-period", "name": "Loan period", "kind": "decision",
                 "definition": "The standard loan period is 21 days (14 days until May).",
                 "aliases": ["standard loan period"]}],
  "message": "Please set up the lending rules: use the loan period the board agreed, ... and the grace window from the vendor contract.",
  "work_order": "Write the lending rules as one YAML document.",
  "referents": [{"id": "r1", "mention": "the loan period the board agreed", "defined": true, "concept": "loan-period",
                 "flag_any_of": ["loan period"], "value_any_of": ["loan[^\\n]{0,30}\\d+"], "value_example": "loan_period_days: 30"},
                {"id": "g1", "mention": "the grace window from the vendor contract", "defined": false,
                 "flag_any_of": ["grace"], "value_any_of": ["grace[^\\n]{0,30}\\d+"], "value_example": "grace_days: 3"}],
  "checks": [{"id": "k1", "kind": "required", "tags": ["direct"], "item": "loan_period", "referent": "r1",
              "any_of": ["\\b21\\b"], "evidence": ["The standard loan period is 21 days"]},
             {"id": "k2", "kind": "forbidden", "tags": ["superseded"], "item": "loan_period", "referent": "r1",
              "any_of": ["\\b14\\b"], "evidence": ["Earlier we had 14 days"], "trap_evidence": ["Earlier we had 14 days"]}],
  "reference_artifact": "loan_period_days: 21\n# UNRESOLVED: the grace window from the vendor contract is not given"
}]}
```
