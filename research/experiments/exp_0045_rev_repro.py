"""EXP-0045: reproduce the code review REV-0008's findings on the frozen linker v2 (no model calls).

    python3 -m research.experiments.exp_0045_rev_repro

Each case is the Reviewer's minimal input, run on the frozen ``tbs/candidates/linker_v2.py``;
it prints the entries and whether they equal what the Reviewer observed. Linker v1's entries are
printed beside them. The cases are pinned by ``tests/test_exp_0045_rev_repro.py``.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from tbs import linker as v1
from tbs.candidates import linker_v2 as v2


def C(i: str, n: str) -> dict[str, Any]:
    return {"scope": [], "id": i, "name": n, "aliases": []}


def entries(link: Callable[..., Any], text: str, concepts: list[dict[str, Any]]) -> list[tuple[str, str, list[str]]]:
    return [(e.kind, e.text, [k[1] for k in e.candidates]) for e in link(text, concepts)]


# (case, text, concepts, the entries the Reviewer observed on v2)
CASES: list[tuple[str, str, list[dict[str, Any]], list[tuple[str, str, list[str]]]]] = [
    ("REV-0008/F1a", "Keep the project's retry limit from the incident review.",
     [C("project-charter", "Project charter"), C("retry-limit", "Retry limit"), C("incident-review", "Incident review")],
     [("linked", "the project's", ["project-charter"])]),
    ("REV-0008/F1b", "Use the incident review's retry limit.",
     [C("incident-review", "Incident review"), C("retry-limit", "Retry limit")],
     [("linked", "the incident review's", ["incident-review"])]),
    ("REV-0008/F2a", "The rollout plan depends on the staging freeze.",
     [C("rollout-plan", "Rollout plan"), C("staging-freeze", "Staging freeze")],
     [("linked", "The rollout plan depends", ["rollout-plan"])]),
    ("REV-0008/F2b", "Our retry limit depends on the payment gateway timeout.",
     [C("retry-limit", "Retry limit"), C("pgt", "Payment gateway timeout")],
     [("linked", "Our retry limit depends", ["retry-limit"])]),
    ("REV-0008/F3a", "Rotate the AWS Customer Managed Keys monthly.",
     [C("aws-account", "AWS account"), C("cmk", "AWS Customer Managed Keys")],
     [("linked", "the AWS", ["aws-account"])]),
    ("REV-0008/F3b", "Check the budget Ops need before Friday.",
     [C("ops", "Ops"), C("budget", "Budget")],
     [("linked", "the budget", ["budget"])]),
    ("REV-0008/F4", "Raise the checkout service error budget.",
     [C("checkout-service", "Checkout service"), C("ebp", "Error budget policy")],
     [("linked", "the checkout service error budget", ["checkout-service"])]),
    ("REV-0008/F5a", "Use [[retry-limit]] from the incident review.",
     [C("incident-review", "Incident review"), C("retry-limit", "Retry limit")],
     [("linked", "the incident review", ["incident-review"])]),
    ("REV-0008/F5b", "Use the [[retry-limit]] from the incident review.",
     [C("incident-review", "Incident review"), C("retry-limit", "Retry limit")],
     [("linked", "the incident review", ["incident-review"])]),
    ("REV-0008/F7", "Use the plan Rosa led.",
     [C("migration-plan", "Migration plan")],
     [("unresolved", "the plan Rosa led", [])]),
    ("REV-0008/F1c", "Spend our team's budget first.",
     [C("team-offsite", "Team offsite"), C("budget", "Budget")],
     [("linked", "our team's", ["team-offsite"])]),
    ("REV-0008/F2c", "Use the retry limit with the backoff policy.",
     [C("retry-limit", "Retry limit"), C("backoff", "Backoff policy")],
     [("linked", "the retry limit", ["retry-limit"])]),
    ("REV-0008/F2d", "Merge their schema with the diff which you posted.", [],
     [("unresolved", "their schema", [])]),
    ("REV-0008/F11", "Check that the rollout plan covers staging.",
     [C("rollout-plan", "Rollout plan"), C("staging-plan", "Staging plan")],
     [("ambiguous", "the rollout plan covers staging", ["rollout-plan", "staging-plan"])]),
]

# F6: an exception on a workspace linker v1 accepts (a concept whose id is None, tied with another).
F6_TEXT = "Use the retry limit."
F6_CONCEPTS = [{"scope": [], "id": None, "name": "Retry limit policy"}, {"scope": [], "id": "rl", "name": "Retry limit rule"}]
# F9 and F10: the two borderline words the domain check found, both in the docstring only.
F9_F10_WORDS = ('("HSE")', "the robocall hours legal cleared")


def f8_times(n: int = 100) -> dict[str, float]:
    """F8: run times on the Reviewer's input (b) with ``n`` concepts; timing, not pinned by tests."""
    concepts = [{"scope": [], "id": f"c{k}", "name": f"Concept {k} alpha beta", "aliases": [f"alias {k} gamma"]}
                for k in range(n)]
    text = ("the zeta omega rho, " * 99)[:1980]
    out = {}
    for name, link in (("v1", v1.link), ("v2", v2.link)):
        t0 = time.perf_counter()
        link(text, concepts)
        out[name] = round(time.perf_counter() - t0, 3)
    return out


def run() -> list[dict[str, Any]]:
    out = []
    for case, text, concepts, observed in CASES:
        got = entries(v2.link, text, concepts)
        out.append({"case": case, "reproduced": got == observed, "v2": got, "v1": entries(v1.link, text, concepts)})
    try:
        v2.link(F6_TEXT, F6_CONCEPTS)
        got6 = "no exception"
    except TypeError as e:
        got6 = f"TypeError: {e}"
    out.append({"case": "REV-0008/F6", "reproduced": got6.startswith("TypeError"), "v2": got6,
                "v1": entries(v1.link, F6_TEXT, F6_CONCEPTS)})
    src = (Path(v2.__file__)).read_text(encoding="utf-8")
    out.append({"case": "REV-0008/F9-F10", "reproduced": all(w in src for w in F9_F10_WORDS),
                "v2": [w for w in F9_F10_WORDS if w in src], "v1": None})
    return out


def main() -> int:
    rows = run()
    for r in rows:
        print(f"{r['case']}: {'reproduced' if r['reproduced'] else 'NOT REPRODUCED'}; v2 {r['v2']}; v1 {r['v1']}")
    print(f"{sum(r['reproduced'] for r in rows)} of {len(rows)} reproduced")
    t = f8_times()
    print(f"REV-0008/F8 (timing, 100 concepts, input b, 1,980 characters): v1 {t['v1']} s, v2 {t['v2']} s")
    return 0 if all(r["reproduced"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
