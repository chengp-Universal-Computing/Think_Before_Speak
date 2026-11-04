"""EXP-0034: the exact prompt strings of arm 3S's sender and arm 5's writer, fixed before any task existed.

Written by runner session 42 while the authors ran and before any task file existed, so the
strings could not be fitted to the tasks; the record states this file's sha256. The receivers'
strings are EXP-0024's (``research/experiments/exp_0024.py``), imported unchanged by the driver.

- **Arm 3S, the sender** (analysis plan §3): sees the context documents only, rendered as arm 2's
  material (``cross_context.context_text``). It writes the sender's notes as concepts, with the
  workspace rules of the author brief. It sees no message, work order, referent or budget.
- **Arm 5, the writer** (analysis plan §3): sees the message and the same rendering of the
  context, not the work order. It writes, in plain natural language and in at most B words, what
  the message needs from the documents, and says what they do not settle (as arm 3S's packet
  lists unresolved mentions as open questions). B is arm 3's rendered word count for the task.

Placeholders are filled with ``str.replace``, so the braces in the JSON examples stay literal.
"""

from __future__ import annotations

from typing import Any

from research.benchmarks.cross_context import context_text

SENDER_SYSTEM = "You keep structured notes on your own work. You have no tools and no other context."

SENDER_PROMPT = """Below are the documents of a piece of work you have been doing for weeks: design notes, decision logs, chat threads and the like.

Write your notes on this work, so that you can later brief colleagues who have never seen these documents. Write one note, a concept, per decision, rule, value, document or entity: 12 to 30 concepts in all. Each concept is a JSON object with these fields:
- "id": lowercase letters and digits, optionally joined by "-", "_" or ".";
- "name": the item's name;
- "kind": one of "term", "entity", "goal", "constraint", "action", "metric", "decision";
- "definition": states the current value or values explicitly, for example "Logs are kept 90 days (changed from 30 days on 12 March)".

Optional fields:
- "attributes": an object of strings;
- "constraints", "examples", "counterexamples" and "open_questions": lists of strings;
- "aliases": other names the documents themselves use for this item;
- "relations": a list of {"type": ..., "target": ..., "note": ...}. "type" is one of "depends_on", "part_of", "refines", "conflicts_with", "example_of", "measured_by" and "related_to", and "target" is another concept's "id". Use "depends_on", "part_of" or "refines" where one item cannot be understood or applied without another.

Be faithful: state every value in the same words or numbers as the documents. Where a decision changed, give the current value and say what it replaced.

Reply with only a JSON list of the concepts.

=== DOCUMENTS START ===
{context}
=== DOCUMENTS END ===
"""

WRITER_SYSTEM = "You brief a colleague in plain language. You have no tools and no other context."

WRITER_PROMPT = """Below are the documents of a piece of work you have been doing for weeks, and a message you have just written to a colleague who has never seen any of these documents.

Write, for that colleague, what the message needs from your documents: the decisions, rules and values they will need to act on it. Where a decision changed, give the current one. If the message refers to something your documents do not settle, say that it is not settled. Add nothing that is not in the documents.

Use plain natural language, in at most {budget} words. Reply with only the text you would send.

=== MESSAGE START ===
{message}
=== MESSAGE END ===

=== DOCUMENTS START ===
{context}
=== DOCUMENTS END ===
"""

WRITER_MAX = 1.2  # accepted if at most 1.2 x B words (analysis plan section 3)


def sender_prompt(task: dict[str, Any]) -> str:
    return SENDER_PROMPT.replace("{context}", context_text(task).strip())


def writer_prompt(task: dict[str, Any], budget: int) -> str:
    if not isinstance(budget, int) or budget < 1:
        raise ValueError(f"budget must be a positive integer, not {budget!r}")
    return (WRITER_PROMPT.replace("{budget}", str(budget))
            .replace("{message}", task["message"].strip())
            .replace("{context}", context_text(task).strip()))


def writer_issues(text: str, budget: int) -> list[str]:
    """Why a digest is not accepted for arm 5 (an empty list means accepted)."""
    issues = []
    words = len(text.split())
    if words == 0:
        issues.append("empty")
    if words > WRITER_MAX * budget:
        issues.append(f"{words} words, want at most {WRITER_MAX * budget:.0f}")
    if "sha256:" in text:
        issues.append("has a hash")
    return issues
