"""``compile_message`` with linker v2: the pipeline of EXP-0044's arms 3L2 and 3S2 (EXP-0045).

``tbs.packet02.compile_message`` is frozen (EXP-0034's pin) and calls linker v1, so linker v2 gets
its own copy of that function here. It is the same pipeline with one change, the linker: linker
v2's ``linked`` concepts, in order of first mention, are the primaries, and its ``ambiguous`` and
``unresolved`` entries are the packet's ``mentions``, passed to the frozen ``packet02.build``
with the caller's options (the arms pass none, as arm 3L and 3S do).

    from tbs.candidates.packet02_linker_v2 import compile_message
    doc = compile_message(message, unit)
"""

from __future__ import annotations

from typing import Any

from tbs import packet02
from tbs.candidates import linker_v2
from tbs.resolver import Unit

__all__ = ["compile_message"]


def compile_message(message: str, unit: Unit, **options: Any) -> dict[str, Any]:
    """As ``tbs.packet02.compile_message``, with linker v2 in place of linker v1."""
    entries = linker_v2.link(message, [unit.concepts[k] for k in unit.keys()])
    return packet02.build(unit, message, linker_v2.primaries(entries), mentions=linker_v2.questions(entries),
                          **options)
