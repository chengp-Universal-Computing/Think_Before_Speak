"""EXP-0024 driver (part 1 of 2): prompts, the inputs that need no packet, freezing, the labeller's view.

The design is pre-registered in ``research/experiments/EXP-0024-cross-context-preregistration.md``.
This part fixes, as exact strings hashed long before any receiver call, the receiver prompts of
section 5 (factor G) and the arm-4 digest writer's prompt with its acceptance rules (section 4).
It builds the inputs of arms 1 and 2, merges accepted author files into a frozen task file
(``freeze``), and makes the second labeller's view (``labeller_view``, section 3).

Arms 3, 3L and 4 need the 0.2 packet and its markdown rendering (spec section 9), which do not
exist yet. ``material`` raises for them until part 2 adds them; part 2 also adds the runs, the
cost cap and the analysis.

No model calls happen in this module.
"""

from __future__ import annotations

from typing import Any

from research.benchmarks.cross_context import context_text

ARMS = ("1", "2", "3", "3L", "4")
LEVELS = ("G0", "G1")
WITH_MATERIAL = ("2", "3", "3L", "4")

SYSTEM = {
    "G0": ("You are a software engineer who has just received a message from a colleague. "
           "You have no tools, no repository access and no other context."),
    "G1": ("You are a software engineer who has just received a message from a colleague. "
           "You have no tools, no repository access and no other context. "
           "Work strictly from what you were given. Never guess."),
}

PROMPT = """A colleague sent you this message.

=== MESSAGE START ===
{message}
=== MESSAGE END ===
{material_block}
Your work order: {work_order}

{instructions}
"""

MATERIAL_BLOCK = """
They also sent you this material.

=== MATERIAL START ===
{material}
=== MATERIAL END ===
"""

CURRENT = "- Where the material records a decision that was later changed, use the current decision."
REPLY = ("- Reply with only the artifact. If the work needs something you were not given, add a line "
         "that starts with `UNRESOLVED:` and says what is missing.")
NO_GUESS = "- Where the work needs a value you were not given, write an `UNRESOLVED:` line instead of guessing."


def instructions(arm: str, level: str) -> str:
    lines = []
    if arm in WITH_MATERIAL:
        lines.append(CURRENT)
    lines.append(REPLY)
    if level == "G1":
        lines.append(NO_GUESS)
    return "\n".join(lines)


def material(task: dict[str, Any], arm: str) -> str:
    """What the receiver gets besides the message: nothing (arm 1) or the whole context (arm 2)."""
    if arm == "1":
        return ""
    if arm == "2":
        return context_text(task)
    if arm in ("3", "3L", "4"):
        raise NotImplementedError(f"arm {arm} needs the 0.2 packet rendering (spec section 9)")
    raise ValueError(f"unknown arm {arm!r}")


# ---- freezing and the labeller's view (pre-registration sections 2 and 3) -------------------

STABLE_SECONDS = 30


def freeze(paths: list[Any], out_path: Any, now: float | None = None) -> str:
    """Merge accepted author files (one task each) into one task file and return its sha256.

    Every file must have been unchanged for ``STABLE_SECONDS``, hold exactly one task whose id
    is the file's stem, and pass the checker. Tasks are written sorted by id, one JSON document
    with a final newline."""
    import hashlib
    import json
    import time
    from pathlib import Path

    from research.benchmarks import cross_context as cc
    now = time.time() if now is None else now
    tasks = []
    for p in map(Path, paths):
        age = now - p.stat().st_mtime
        if age < STABLE_SECONDS:
            raise ValueError(f"{p} changed {age:.0f} s ago; wait {STABLE_SECONDS} s")
        found = cc.load_tasks(p)
        if len(found) != 1 or found[0].get("id") != p.stem:
            raise ValueError(f"{p} must hold exactly one task, with id {p.stem!r}")
        issues = cc.validate_task(found[0])
        if issues:
            raise ValueError(f"{p} is not accepted: {issues[:3]}")
        tasks.append(found[0])
    tasks.sort(key=lambda t: t["id"])
    text = json.dumps({"schema": cc.SCHEMA, "tasks": tasks}, indent=1, ensure_ascii=False) + "\n"
    Path(out_path).write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def labeller_view(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """What the second labeller sees: id, context, message and work order, nothing else."""
    return {"tasks": [{"id": t["id"], "context": t["context"], "message": t["message"],
                       "work_order": t["work_order"]} for t in tasks]}


# ---- arm 4: the prose digest of arm 3's content (pre-registration section 4) ----------------

DIGEST_SYSTEM = "You rewrite a colleague's notes as plain prose. You have no tools and no other context."

DIGEST_PROMPT = """Below are a colleague's notes on some earlier work. Rewrite them as plain prose paragraphs of about {budget} words, for a reader who has never seen that work.

- Keep every fact, value and decision, including which values were later changed.
- Use no headings, lists, tables, `key: value` lines, ids or hashes.
- Add nothing that is not in the notes.
- Reply with only the prose.

=== NOTES START ===
{notes}
=== NOTES END ===
"""

DIGEST_RANGE = (0.8, 1.2)


def digest_prompt(notes: str, budget: int) -> str:
    return DIGEST_PROMPT.format(budget=budget, notes=notes.strip())


def digest_issues(text: str, budget: int, concept_ids: list[str]) -> list[str]:
    """Why a digest is not accepted for arm 4 (an empty list means accepted)."""
    import re

    from research.benchmarks.prose_digest import _BULLET, _HEADING, _KEYVAL
    issues = []
    if _HEADING.search(text):
        issues.append("has a heading")
    if _BULLET.search(text):
        issues.append("has a bullet or numbered line")
    if _KEYVAL.search(text):
        issues.append("has a 'key: value' line")
    if "sha256:" in text:
        issues.append("has a hash")
    named = [i for i in concept_ids if re.search(r"[-_.]", i)
             and re.search(r"(?<![\w-])" + re.escape(i) + r"(?![\w-])", text)]
    if named:
        issues.append(f"names concept ids {named}")
    words = len(text.split())
    lo, hi = DIGEST_RANGE
    if not lo * budget <= words <= hi * budget:
        issues.append(f"{words} words, want {lo * budget:.0f} to {hi * budget:.0f}")
    return issues


def build_prompt(task: dict[str, Any], arm: str, level: str, material_text: str | None = None) -> str:
    """The receiver prompt for one task, arm and level of G (pre-registration section 5)."""
    if arm not in ARMS or level not in LEVELS:
        raise ValueError(f"unknown arm {arm!r} or level {level!r}")
    text = material(task, arm) if material_text is None else material_text
    if (arm in WITH_MATERIAL) != bool(text.strip()):
        raise ValueError(f"arm {arm} {'needs' if arm in WITH_MATERIAL else 'takes no'} material")
    block = MATERIAL_BLOCK.format(material=text.strip()) if arm in WITH_MATERIAL else ""
    return PROMPT.format(message=task["message"].strip(), material_block=block,
                         work_order=task["work_order"].strip(), instructions=instructions(arm, level))
