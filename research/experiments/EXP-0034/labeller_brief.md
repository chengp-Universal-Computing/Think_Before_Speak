# Labeller brief: what does each message refer to? (EXP-0024, second labeller)

You are labelling messages for a study of how people hand work to a colleague who lacks their
background. Work alone.

- Open no file other than this brief, the input file `orchestrator/state/cc_v2/labeller_view.json` and your output file `orchestrator/state/cc_v2/labels.json`.
  Do not read any other repository file.
- Run no command.

## The input

`orchestrator/state/cc_v2/labeller_view.json` holds several tasks. Each task has:
- `id`;
- `context`: 2 to 4 documents (`title`, `text`), the prior context that the **sender** has;
- `message`: the chat message the sender sends to a colleague who has **never seen** that context;
- `work_order`: what the colleague is asked to produce.

## What to label

For each task, list every phrase of the message that refers to a **specific thing from earlier
context** that the colleague would need in order to do the work order. Examples: a decision, a
rule, a value, a document, a meeting, or someone's input.

- Label the shortest phrase that names the thing. For example, label "the retention rule from the
  March review" as a whole, not "the" or "review".
- Do not label generic words that need no earlier context ("the config", "our users"), the
  artifact itself, or the colleague.
- For each phrase, decide whether the context **defines** it, that is, whether the context gives
  the colleague what they would need for it.
  - If it does, quote the exact words of the context that define it.
  - If the context never defines it, or never gives its value, mark it not defined. The sender
    may believe it was settled when it was not.

## The output

One JSON object:

```json
{"labels": {
  "<task id>": [
    {"mention": "<exact substring of the message>",
     "defined": true,
     "evidence": "<exact substring of one context document's text, or null when not defined>",
     "note": "<at most 15 words>"}
  ]
}}
```

Every `mention` must be an exact substring of that task's message. Every `evidence` must be an
exact substring of one of that task's context documents, or `null` when `defined` is false.
Check these yourself before you finish. Then reply with the number of phrases per task, and
nothing else.
