# Elicitation labelling guideline (v2)

This guideline defines the task for human or model labellers and for any elicitor
being evaluated. Your job is to find the places in a request where its meaning is not
pinned down, so that a careful receiver would have to ask before acting.

## The receiver

Imagine the request is handed to a competent receiver, for example a software engineer or
a capable assistant, who:

- has general professional knowledge: everyday words, common business terms, and terms
  and abbreviations that are widely used across the software industry;
- for software work, can open the project and find anything the text names explicitly,
  such as a service, file, table, endpoint, screen or setting ("the billing service",
  "`config.yaml`", "the orders table");
- was **not** present in earlier conversations, meetings or chats. They do not know the
  sender's people, customers, preferences, plans or past decisions unless the text states
  them.

## What to flag

Flag a span only if both of these hold:

1. **Its meaning is open.** A reasonable receiver could read it in more than one way, or
   would have to supply a value or referent that the text does not give.
2. **It matters.** If the receiver guessed, the result could plausibly be wrong, so a
   careful receiver would ask instead of assuming.

Do **not** flag:

- words that are precise in context, such as technical terms, names, defined terms, or
  words with a standard meaning in the domain;
- tone, politeness or urgency words that do not change what must be produced ("please",
  "just", "when you get a chance");
- decisions the text explicitly delegates to the receiver ("pick whatever library you
  prefer", "use your judgement on naming");
- anything the text pins down elsewhere: an amount given as a number, a term defined in
  the same text, or a pronoun whose antecedent is in the same text;
- ordinary implementation details that a professional is expected to choose and that the
  sender would not care about.

When in doubt, ask: *would a careful receiver stop and ask about this?* If not, do not
flag it.

## Kinds

Give each flagged issue exactly one kind:

| Kind | Use for | Examples of spans |
|---|---|---|
| `vague` | A quality, degree, amount, frequency or goal without a criterion the receiver could check | "snappy", "a handful of", "tidy up", "polish", "regularly" |
| `unquantified` | The text refers to a specific limit, budget, threshold, deadline or target but does not give its value | "within our budget", "before the cutoff", "the agreed SLO" |
| `dangling_reference` | A referent that is not identified in the text and that the receiver could not look up: a pronoun without an antecedent in the text, unnamed people or groups ("the client", "my lead"), or a reference to an earlier conversation or decision ("the approach we agreed on", "like last time") | "that", "the vendor", "per our call" |
| `placeholder` | An unfilled slot left in the text | "TBD", "TODO", "???", "<owner>", "[date]", "N days" |
| `undefined_acronym` | An abbreviation that is not defined in the text and is not widely used across the software industry or in everyday language (project-internal or niche domain abbreviations) | "the PXR job", "QBR deck" |
| `contradiction` | Two parts of the text that cannot both hold. Flag the second part and name the first in the question | "must stay synchronous" (after "make it async") |
| `missing_information` | Something without which the task cannot be done correctly at all, which no span names directly (for example the target, recipient, format or scope of a deliverable). Attach it to the shortest span the missing information belongs to. Use sparingly | "migrate the data" (to where?) |

## Span rules

- Copy the span **verbatim** from the text. Case may differ, but do not paraphrase.
- Keep it as short as possible while it still identifies the issue, usually 1 to 4 words:
  "a handful of", "the vendor", "TBD", "within our budget".
- Flag one entry per distinct issue. If the same unclear word appears twice with the same
  meaning, flag it once.
- A request with no issues is **ready**. Precise requests are expected and common; an
  empty list is a normal answer.

## Output

For each request, return its id and a list of issues. Each issue has a `kind`, a
verbatim `span` and the `question` the receiver would ask:

```json
{"id": "x01", "issues": [{"kind": "vague", "span": "snappy", "question": "What response time counts as snappy?"}]}
```
