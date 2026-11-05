"""EXP-0039: which features of a 0.2 packet the frozen task sets exercise (design input, read
before the rendering candidates were written; runner session 46).

Counts, over the packets EXP-0039 measures (v1 arms 3 and 3L, v2 arms 3, 3L and 3S): statuses,
imports, left-out entries, mentions, notes, sender or receiver, multi-line intents, and per
concept scopes, in-text references, aliases, relations (with notes), attributes (non-string,
``answers``), examples, counterexamples, constraints, empty and multi-line definitions.

    python3 -m research.experiments.exp_0039_features
"""

from __future__ import annotations

import sys
from collections import Counter
from typing import Any

from research.experiments.exp_0039_renderings import SETS, packets


def features(doc: dict[str, Any], feat: Counter) -> None:
    feat["packets"] += 1
    feat["status=" + doc["status"]] += 1
    for key, present in (("imports", doc["imports"]), ("left_out", doc["closure"]["left_out"]),
                         ("mentions", doc["mentions"]), ("notes", doc["notes"]),
                         ("sender_or_receiver", doc["sender"] or doc["receiver"]),
                         ("multiline_intent", "\n" in doc["intent"].strip())):
        if present:
            feat[key] += 1
    for c in doc["concepts"]:
        feat["concepts"] += 1
        texts = [c["definition"], *c["constraints"], *c["examples"], *c["counterexamples"]]
        texts += [str(v) for v in c["attributes"].values()] + [r.get("note") or "" for r in c["relations"]]
        for key, present in (("scoped_concept", c["scope"]), ("concept_with_text_ref", any("[[" in t for t in texts)),
                             ("concept_with_aliases", c["aliases"]), ("concept_with_relations", c["relations"]),
                             ("concept_with_examples", c["examples"]),
                             ("concept_with_counterexamples", c["counterexamples"]),
                             ("concept_with_constraints", c["constraints"]),
                             ("empty_definition", not c["definition"].strip()),
                             ("multiline_definition", "\n" in c["definition"])):
            if present:
                feat[key] += 1
        feat["relation"] += len(c["relations"])
        feat["relation_note"] += sum(1 for r in c["relations"] if r.get("note"))
        feat["attribute"] += len(c["attributes"])
        feat["attribute_nonstring"] += sum(1 for v in c["attributes"].values() if not isinstance(v, str))
        feat["answers"] += int("answers" in c["attributes"])


def main() -> int:
    total: Counter = Counter()
    for set_name in SETS:
        feat: Counter = Counter()
        for _task, _arm, doc in packets(set_name):
            features(doc, feat)
        total.update(feat)
        print(set_name, ", ".join(f"{k} {v}" for k, v in sorted(feat.items())))
    print("all", ", ".join(f"{k} {v}" for k, v in sorted(total.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
