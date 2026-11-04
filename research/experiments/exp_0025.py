"""EXP-0025: the 0.2 closure in 0.1 mode against the Cycle 1 composer, with counts.

Deterministic, no model calls. It repeats the comparisons of ``tests/test_closure.py`` and prints
what they cover: generated workspaces compared, the notes of each 0.1 kind, and the saved Cycle 1
sender packets rebuilt.

    python3 -m research.experiments.exp_0025
"""

from __future__ import annotations

import json
import random

from research.benchmarks.paired_handoff import build_packet
from tbs.closure import compose_01
from tbs.composer import Composer
from tbs.workspace import Workspace
from tests.test_closure import random_workspace
from tests.test_cycle1_packets import saved_packets


def main() -> int:
    rng = random.Random(2027)
    stats = {"generated": 0, "equal_json": 0, "equal_markdown": 0, "notes_undefined": 0,
             "notes_depth": 0, "context_concepts": 0}
    for _ in range(300):
        ws = random_workspace(rng, rng.randrange(1, 9))
        ids = list(ws.concepts)
        primary = rng.sample(ids, rng.randrange(1, len(ids) + 1))
        if rng.random() < 0.2:
            primary.append(primary[0])
        want = Composer(ws).compose("intent", primary, sender="s", receiver="r", notes=["n0"])
        got = compose_01(ws, "intent", primary, sender="s", receiver="r", notes=["n0"])
        stats["generated"] += 1
        stats["equal_json"] += got.to_json() == want.to_json()
        stats["equal_markdown"] += got.render_markdown() == want.render_markdown()
        stats["notes_undefined"] += sum("not defined in the workspace" in n for n in want.notes)
        stats["notes_depth"] += sum("(closure depth 1)" in n for n in want.notes)
        stats["context_concepts"] += len(want.concepts) - len(dict.fromkeys(primary))
    rebuilt = equal = notes = 0
    for p in saved_packets():
        if p["issues"]:
            continue
        task = {"id": p["task"], "intent": p["packet"]["intent"], "concepts": p["packet"]["concepts"]}
        want = build_packet(task)
        ws = Workspace(name=task["id"])
        for c in want.concepts:
            ws.add(c)
        got = compose_01(ws, task["intent"], [c["id"] for c in task["concepts"]],
                         sender="previous session", receiver="next session")
        rebuilt += 1
        equal += (got.to_json() == want.to_json() and got.render_markdown() == want.render_markdown()
                  and got.render_compact() == want.render_compact())
        notes += len(want.notes)
    stats.update({"cycle1_packets": rebuilt, "cycle1_identical": equal, "cycle1_notes": notes})
    print(json.dumps(stats, indent=1))
    return 0 if stats["equal_json"] == stats["generated"] and equal == rebuilt else 1


if __name__ == "__main__":
    raise SystemExit(main())
