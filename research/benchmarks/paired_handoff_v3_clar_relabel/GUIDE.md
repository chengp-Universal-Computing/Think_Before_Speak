# Clarification labelling guide

Each item is a handoff from a colleague (a long chat thread about a piece of software work) and
four candidate clarifying questions that the receiver might ask before starting that work.

Label every candidate with exactly one of:

- `answered`: the handoff already answers it. If a later message changed an earlier
  decision, the latest decision counts as the answer. An answer also counts when it has to be
  put together from several messages, or follows from what they state by simple arithmetic.
- `required`: the handoff does not answer it, and a careful engineer would need the answer
  before starting the work, because guessing could plausibly produce the wrong result.
- `not_needed`: the handoff does not answer it, but a careful engineer could reasonably start
  without it (it is outside the scope of the work, can be settled later without rework, or has
  an obvious standard answer).

Judge only from the handoff text. Do not assume facts that are not in it.
