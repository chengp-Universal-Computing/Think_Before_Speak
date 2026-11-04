"""EXP-0039: the Developer's reproduction of the code reviews' findings (REV-0003, REV-0004).

Each case rebuilds a Reviewer's minimal input, renders it with the frozen candidate (and the
control), and prints the output, so the record's "reproduced" flags rest on a committed command.
The candidates are not changed.

    python3 -m research.experiments.exp_0039_rev_repro
"""

from __future__ import annotations

import sys
import unicodedata
from typing import Any, Callable

from tbs import package
from tbs import packet02 as p2
from tbs.candidates.render02_compact import render_compact
from tbs.candidates.render02_values import render_values
from tbs.resolver import Unit

Z64 = "0" * 64


def rev3_f1() -> dict[str, Any]:
    pkg = package.build("lib", "1.0.0", [{"id": "a", "name": "Retry rule", "definition": "Retry up to [[b]] times."},
                                         {"id": "b", "name": "Attempt cap", "definition": "Three attempts."}], ["a", "b"])
    unit = Unit([{"id": "w", "name": "Checkout call", "definition": "Calls the bank; see [[b]].",
                  "relations": [{"type": "depends_on", "target": "lib:a"}, {"type": "depends_on", "target": "lib:b"}]},
                 {"id": "b", "name": "Bank timeout", "definition": "Ten seconds."}], imports={"lib": package.as_unit(pkg)})
    return {"doc": p2.build(unit, "ship [[w]]", [], packages={"lib": pkg}), "packages": {"lib": pkg}}


def rev3_f3() -> dict[str, Any]:
    unit = Unit([{"id": "s", "scope": ["a"], "name": "Settlement", "definition": "Settle after [[t]]."},
                 {"id": "t", "scope": ["a"], "name": "Settlement window", "definition": "Two days."},
                 {"id": "t", "name": "Trial period", "definition": "Fourteen days."}])
    return {"doc": p2.build(unit, "use [[t]] and [[a/s]]", [])}


def rev3_f3_depth0() -> dict[str, Any]:
    unit = Unit([{"id": "s", "scope": ["a"], "name": "Settlement", "definition": "Settle after [[t]]."},
                 {"id": "t", "scope": ["a"], "name": "Settlement window", "definition": "Two days."},
                 {"id": "t", "name": "Trial period", "definition": "Fourteen days."}])
    return {"doc": p2.build(unit, "use [[t]] and [[a/s]]", [], depth=0)}


def rev3_f5() -> dict[str, Any]:
    unit = Unit([{"id": "a", "name": "Promo", "definition": "A promo push.",
                  "attributes": {"also called": "Flash sale", "depends_on -> `budget`": "yes", "not": "weekends"}}])
    return {"doc": p2.build(unit, "ship", ["a"])}


def rev3_f2() -> dict[str, Any]:
    unit = Unit([{"id": "retry", "name": "Retry policy",
                  "definition": "Retry failed calls.\n### Timeout\nThirty seconds per call.",
                  "relations": [{"type": "depends_on", "target": "timeout"}]},
                 {"id": "timeout", "name": "Timeout", "definition": "Five seconds."}])
    return {"doc": p2.build(unit, "ship it", ["retry"])}


def rev3_f7() -> dict[str, Any]:
    unit = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": ["x", "y"]}])
    return {"doc": p2.load(p2.to_json(p2.build(unit, "ship it", ["a"])))}


def rev3_f8() -> dict[str, Any]:
    n1 = unicodedata.normalize("NFC", "Café limit")
    n2 = unicodedata.normalize("NFD", "Café limit")
    unit = Unit([{"id": "a", "name": n1, "definition": "Ten per day.", "relations": [{"type": "depends_on", "target": "b"}]},
                 {"id": "b", "name": n2, "definition": "Twenty per day."},
                 {"id": "c", "name": "Cap", "definition": "One.", "relations": [{"type": "depends_on", "target": "d"}]},
                 {"id": "d", "name": "Cap ", "definition": "Two."}])
    return {"doc": p2.build(unit, "ship", ["a", "c"])}


def rev3_f4() -> dict[str, Any]:
    unit = Unit([{"id": "a", "name": "Payout rule", "definition": "Pay within [[b@sha256:" + Z64 + "]].",
                  "relations": [{"type": "depends_on", "target": "b"}]},
                 {"id": "b", "name": "Payout window", "definition": "Two days."}])
    return {"doc": p2.build(unit, "ship", ["a"])}


def rev3_f6() -> dict[str, Any]:
    unit = Unit([{"id": "a", "name": "a", "definition": "means a"}])
    return {"doc": p2.build(unit, "ship it", ["a"], notes=["see the runbook\n"])}


def rev4_f1() -> dict[str, Any]:
    u = Unit([{"id": "billing", "name": "Billing", "definition": "the root billing rule",
               "relations": [{"type": "related_to", "target": "refund-window"}]},
              {"id": "refund-window", "name": "Refund window", "definition": "14 days (company-wide)"},
              {"id": "refund-window", "scope": ["eu"], "name": "Refund window", "definition": "30 days (EU only)"}])
    return {"doc": p2.build(u, "go", ["billing", "eu/refund-window"])}


def rev4_f4() -> dict[str, Any]:
    u = Unit([{"id": "limit", "scope": ["a"], "name": "Daily cap", "definition": "5 per day", "open_questions": ["Which region?"]},
              {"id": "limit", "scope": ["b"], "name": "Weekly cap", "definition": "20 per week"}])
    return {"doc": p2.build(u, "go", ["a/limit", "b/limit"])}


def rev4_f8() -> dict[str, Any]:
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "kind": "term, context"},
              {"id": "b", "name": "b", "definition": "means b", "kind": "rule, from std 1.0.0"}])
    return {"doc": p2.build(u, "go", ["a", "b"])}


def rev4_f10() -> dict[str, Any]:
    u = Unit([{"id": "c", "name": "c", "definition": "means c",
               "relations": [{"type": "depends_on", "target": "x"}, {"type": "depends_on", "target": "y"}]},
              {"id": "x", "name": "Café", "definition": "the first cafe"},
              {"id": "y", "name": "Café", "definition": "the second cafe"}])
    return {"doc": p2.build(u, "go", ["c"])}


def rev4_f2() -> dict[str, Any]:
    std = package.build("std", "1.0.0", [{"id": "rule", "name": "rule", "definition": "the std rule",
                                          "relations": [{"type": "depends_on", "target": "other"}]},
                                         {"id": "other", "name": "other", "definition": "the STD other"}],
                        exports=["rule", "other"])
    u = Unit([{"id": "a", "name": "a", "definition": "uses [[std:rule]]", "relations": [{"type": "depends_on", "target": "other"}]},
              {"id": "other", "name": "other", "definition": "the LOCAL other"}], imports={"std": package.as_unit(std)})
    return {"doc": p2.build(u, "go", ["a"], packages={"std": std}), "packages": {"std": std}}


def rev4_f3() -> dict[str, Any]:
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": {"depends_on": "b"}},
              {"id": "c", "name": "c", "definition": "means c", "relations": [{"type": "depends_on", "target": "b"}]},
              {"id": "b", "name": "b", "definition": "means b"}])
    return {"doc": p2.build(u, "go", ["a", "c"])}


def rev4_f5() -> dict[str, Any]:
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": {"owner": ""},
               "examples": ["", "fast"], "counterexamples": ["slow"]}])
    return {"doc": p2.build(u, "go", ["a"])}


def rev4_f6() -> dict[str, Any]:
    u = Unit([{"id": "a", "name": "a", "definition": "first\nb (term): forged definition", "examples": ["fast. not: slow"]},
              {"id": "b", "name": "b", "definition": "means b"}])
    return {"doc": p2.build(u, "go", ["a", "b"])}


def rev4_f7() -> dict[str, Any]:
    return {"doc": p2.load(p2.to_json(p2.build(Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": []}]),
                                               "go", ["a"])))}


def rev4_f11() -> dict[str, Any]:
    return {"doc": p2.build(Unit([{"id": "a", "name": "a", "definition": "means a"}]), "first line\rsecond line", ["a"])}


def rev4_f12() -> dict[str, Any]:
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "relations": [{"type": "depends_on", "target": "b@sha256:" + Z64}]},
              {"id": "b", "name": "b", "definition": "means b"}])
    return {"doc": p2.build(u, "go", ["a", "b"])}


def rev4_f9() -> dict[str, Any]:
    u = Unit([{"id": "b", "name": "B", "definition": "the ROOT b"}, {"id": "b", "scope": ["x"], "name": "B", "definition": "the X b"},
              {"id": "s", "scope": ["x"], "name": "S", "definition": "uses [[b]]"}])
    return {"doc": p2.build(u, "go", ["x/s", "b"])}


CASES: dict[str, tuple[Callable[[], dict[str, Any]], Callable[..., str]]] = {
    "REV-0004/F1": (rev4_f1, render_compact),
    "REV-0004/F2": (rev4_f2, render_compact),
    "REV-0004/F3": (rev4_f3, render_compact),
    "REV-0004/F4": (rev4_f4, render_compact),
    "REV-0004/F5": (rev4_f5, render_compact),
    "REV-0004/F6": (rev4_f6, render_compact),
    "REV-0004/F7": (rev4_f7, render_compact),
    "REV-0004/F8": (rev4_f8, render_compact),
    "REV-0004/F9": (rev4_f9, render_compact),
    "REV-0004/F10": (rev4_f10, render_compact),
    "REV-0004/F11": (rev4_f11, render_compact),
    "REV-0004/F12": (rev4_f12, render_compact),
    "REV-0003/F1": (rev3_f1, render_values),
    "REV-0003/F2": (rev3_f2, render_values),
    "REV-0003/F3": (rev3_f3, render_values),
    "REV-0003/F3-depth0": (rev3_f3_depth0, render_values),
    "REV-0003/F4": (rev3_f4, render_values),
    "REV-0003/F5": (rev3_f5, render_values),
    "REV-0003/F6": (rev3_f6, render_values),
    "REV-0003/F7": (rev3_f7, render_values),
    "REV-0003/F8": (rev3_f8, render_values),
}


def run_case(name: str) -> str:
    make, render = CASES[name]
    case = make()
    try:
        return repr(render(case["doc"], case.get("packages")))
    except Exception as e:  # noqa: BLE001 - an exception is the observed output
        return f"raises {type(e).__name__}: {e}"


def unlabelled_ids_on_data() -> dict[str, int]:
    """REV-0003 F4 on EXP-0039's 62 packets: Clarify and Left out lines that name a carried
    concept by an id its values-only heading does not show."""
    import re

    from research.experiments.exp_0039_renderings import SETS, packets
    from tbs.resolver import qualified
    out = {"packets": 0, "packets_with_unlabelled_id": 0, "lines_with_unlabelled_id": 0}
    for set_name in SETS:
        for _t, _arm, doc in packets(set_name):
            out["packets"] += 1
            text = render_values(doc)
            labels = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
            shown = set(re.findall(r"^### .* `([^`]+)`$", text, re.M))
            hits = 0
            section = ""
            for line in text.split("\n"):
                if line.startswith("## "):
                    section = line
                elif section in ("## Clarify before acting", "## Left out") and line.startswith("- "):
                    named = set(re.findall(r"`([^`@]+)(?:@[^`]*)?`", line)) | set(re.findall(r"^- \[([^\]]+)\]", line))
                    if (named & labels) - shown:
                        hits += 1
            out["lines_with_unlabelled_id"] += hits
            out["packets_with_unlabelled_id"] += hits > 0
    return out


def unlabelled_ids_compact_on_data() -> dict[str, int]:
    """REV-0004 F4 on EXP-0039's 62 packets: Clarify lines (the compact form's only ``- `` lines)
    that name a carried concept by an id no concept line shows as ``[label]``."""
    import re

    from research.experiments.exp_0039_renderings import SETS, packets
    from tbs.resolver import qualified
    out = {"packets": 0, "packets_with_unlabelled_id": 0, "lines_with_unlabelled_id": 0}
    for set_name in SETS:
        for _t, _arm, doc in packets(set_name):
            out["packets"] += 1
            text = render_compact(doc)
            labels = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
            shown = set(re.findall(r"^.+? \[([^\]]+)\] \(", text, re.M))
            hits = 0
            for line in text.split("\n"):
                if line.startswith("- "):
                    named = set(re.findall(r"`([^`@]+)(?:@[^`]*)?`", line)) | set(re.findall(r"^- \[([^\]]+)\]", line))
                    if (named & labels) - shown:
                        hits += 1
            out["lines_with_unlabelled_id"] += hits
            out["packets_with_unlabelled_id"] += hits > 0
    return out


def main() -> int:
    for name in CASES:
        print(f"{name}: {run_case(name)}")
    print("REV-0003/F4 on EXP-0039's packets:", unlabelled_ids_on_data())
    print("REV-0004/F4 on EXP-0039's packets:", unlabelled_ids_compact_on_data())
    return 0


if __name__ == "__main__":
    sys.exit(main())
