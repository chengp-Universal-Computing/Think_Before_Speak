"""EXP-0034 driver, part 1: the arms' material, the receiver prompts and the pin check.

Written by runner session 42 before any held-out task text was read. The runs (senders, writers,
receivers, gold, elicitors and the cost cap) are part 2, written by a later session and registered
by sha256 before any held-out call (analysis plan §6, Amendment 2).

- **Arms** (analysis plan §3): 1 (message only), 2 (full context), 3 (the author's closure),
  3L (linker v1 over the author's workspace), 3S (linker v1 over the sender-built workspace) and
  5 (the natural-language digest). Arms 1 to 3L reuse EXP-0024's frozen code unchanged.
- **Prompts** are EXP-0024's G0 strings (``exp_0024.build_prompt``). That function knows arms 1
  to 4 only, and the material slot is the same for every arm with material, so arm 3S is built
  in arm 3L's slot and arm 5 in arm 4's (Amendment 2, item 14: "arms 2 to 4" means 2, 3, 3L, 3S
  and 5).
- **Pins** (Amendment 2, item 6): ``pin_problems()`` lists every pinned module whose sha256 differs
  from the registered one. The driver refuses to call any model while it is non-empty.
- **Models** (Amendment 2, item 10): full ids, never the CLI default.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from tbs import packet02
from tbs.resolver import Unit

ROOT = Path(__file__).resolve().parent.parent.parent
ARMS = ("1", "2", "3", "3L", "3S", "5")
SLOT = {"1": "1", "2": "2", "3": "3", "3L": "3L", "3S": "3L", "5": "4"}
RECEIVERS = ("claude-haiku-5-5", "claude-sonnet-5-5")       # haiku first: all its calls run first
SENDER_MODEL = WRITER_MODEL = "claude-opus-5-5"
GOLD_MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")
LEVEL = "G0"

# Amendment 2, item 6 (registered at 08:10Z by session 42).
PINNED = {
    "tbs/packet02.py": "c20476d4da1c6feeccfd6a07aa426f07293e738313b2af9eb1bd04d3d7286026",
    "tbs/resolver.py": "d1f0711f0e41f18ac968a8ae80a0c4f25f4bc473ead3210b685d17e14246aa6e",
    "tbs/linker.py": "6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d",
    "tbs/canonical.py": "9afbd71dd6c7f3e149947d2928e7ecec1ded74bd82ce03e708809ca0d72d28e4",
    "tbs/model_elicitor.py": "f2c0966720d1c84f311e2cd0df8eb3e6ae0fa446807c3eccfad5af1cbd7a5d5a",
    "tbs/elicitation.py": "25a68ff2f32702f799deac57b05b02f4a978c40321685de095bd5a6246d29a85",
    "tbs/candidates/elicitation_det_v2.py": "8c542b06854cbb4eb067d211457f08778bbe8c728ab21bbdae083a4251b64bfc",
    "research/experiments/exp_0024_analysis.py": "34aebedcbb0c6b75262bffdd67cced692027f5ec389b8f655c6458b92bc2baa3",
    "research/benchmarks/paired_handoff.py": "95b88185afeb22c829d7b79cab02dcf95e5a16956db89065df5a0b38bf310402",
}


def pin_problems(root: Path = ROOT) -> list[str]:
    out = []
    for rel, digest in PINNED.items():
        p = root / rel
        if not p.is_file():
            out.append(f"{rel}: missing")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            out.append(f"{rel}: sha256 differs from the registered pin")
    return out


def packet_3s(task: dict[str, Any], workspace: list[dict[str, Any]]) -> dict[str, Any]:
    """Arm 3S: linker v1 and the closure over the sender-built workspace (as arm 3L)."""
    return packet02.compile_message(task["message"], Unit(workspace))


def material(task: dict[str, Any], arm: str, workspace: list[dict[str, Any]] | None = None,
             digest: str | None = None) -> str:
    """What the receiver gets besides the message and the work order, for every arm."""
    if arm in ("1", "2", "3", "3L"):
        return runs.material(task, arm)
    if arm == "3S":
        if not workspace:
            raise LookupError(f"{task['id']}: no accepted arm-3S workspace")
        return packet02.render_markdown(packet_3s(task, workspace))
    if arm == "5":
        if not digest:
            raise LookupError(f"{task['id']}: no accepted arm-5 digest")
        return digest
    raise ValueError(f"unknown arm {arm!r}")


def build_prompt(task: dict[str, Any], arm: str, material_text: str) -> str:
    """EXP-0024's G0 receiver prompt, with arm 3S in arm 3L's slot and arm 5 in arm 4's."""
    if arm not in SLOT:
        raise ValueError(f"unknown arm {arm!r}")
    return part1.build_prompt(task, SLOT[arm], LEVEL, material_text)


def budget(task: dict[str, Any]) -> int:
    """B for arm 5: arm 3's rendered word count (EXP-0024's arm-4 budget)."""
    return runs.digest_budget(task)[0]
