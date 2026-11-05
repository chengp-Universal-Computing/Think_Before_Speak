"""cross_context_v2 (ADR-0005 §5, EXP-0034): write the per-task author briefs from the template.

EXP-0024 wrote its per-task briefs with a git-ignored scratch script; this one is committed, so
the briefs can be regenerated and checked byte for byte.

    python3 -m research.experiments.exp_0034_briefs [--out-dir research/experiments/EXP-0034]

It fills ``{TASK_ID}``, ``{OUT}``, ``{DOMAIN}`` and ``{ARTIFACT}`` in
``research/experiments/EXP-0034/author_brief_template.md`` for every task in ``PLAN``, writes
``author_brief_<ID>.md`` and prints each file's sha256. Each author writes its task to
``orchestrator/state/cc_v2/<ID>.json`` (git-ignored), as in EXP-0024.

**PLAN** was drafted by runner session 41: 2 dev and 12 held-out domains, none from Cycle 1's or
EXP-0024's tasks, with v1's mix of artifact formats (YAML, JSON, markdown). Runner session 42
reviewed it and replaced one domain: H16's food-safety temperature logs were a near neighbour of
EXP-0024's H02 (vaccine cold-chain temperature alerts). It then froze the plan and the template
(EXP-0034 states their sha256 and the briefs') before launching any author.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "EXP-0034" / "author_brief_template.md"
FIELDS = ("{TASK_ID}", "{OUT}", "{DOMAIN}", "{ARTIFACT}")

PLAN: list[tuple[str, str, str]] = [
    ("D11", "on-call paging escalation for a payments API", "the paging escalation policy, as one YAML document"),
    ("D12", "meeting-room bookings at a municipal library", "the room booking rules, as one JSON document"),
    ("H11", "wind-farm turbine maintenance scheduling", "the maintenance window rules, as one YAML document"),
    ("H12", "clinical-trial site monitoring visits", "the monitoring visit plan, as a markdown checklist"),
    ("H13", "inventory reservations for an online flash sale", "the reservation service configuration, as one JSON document"),
    ("H14", "school bus route changes in a school district", "the route-change notice procedure, as a markdown runbook"),
    ("H15", "database backup rotation at a software company", "the backup job configuration, as one YAML document"),
    ("H16", "volunteer shifts at a community food bank", "the volunteer shift rules, as a markdown checklist"),
    ("H17", "a feature-flag rollout in a mobile banking app", "the rollout configuration, as one JSON document"),
    ("H18", "research-grant budget rules at a university", "the grant budget rules, as one YAML document"),
    ("H19", "aircraft turnaround by an airport ground-handling team", "the turnaround checklist, as a markdown checklist"),
    ("H20", "failed-payment retries for a subscription service", "the payment retry schedule, as one JSON document"),
    ("H21", "forklift operator certification renewals at a warehouse", "the certification renewal policy, as one markdown document"),
    ("H22", "a city's water-main flushing programme", "the flushing schedule rules, as one YAML document"),
]


def out_path(task_id: str) -> str:
    return f"orchestrator/state/cc_v2/{task_id}.json"


def fill(template: str, task_id: str, domain: str, artifact: str) -> str:
    text = (template.replace("{TASK_ID}", task_id).replace("{OUT}", out_path(task_id))
            .replace("{DOMAIN}", domain).replace("{ARTIFACT}", artifact))
    left = [f for f in FIELDS if f in text]
    if left:
        raise ValueError(f"{task_id}: unfilled fields {left}")
    return text


def write_briefs(out_dir: Path, template_path: Path = TEMPLATE) -> list[tuple[str, str]]:
    template = template_path.read_text(encoding="utf-8")
    missing = [f for f in FIELDS if f not in template]
    if missing:
        raise ValueError(f"template lacks {missing}")
    out = []
    for task_id, domain, artifact in PLAN:
        p = Path(out_dir) / f"author_brief_{task_id}.md"
        p.write_text(fill(template, task_id, domain, artifact), encoding="utf-8")
        out.append((p.name, hashlib.sha256(p.read_bytes()).hexdigest()))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out-dir", type=Path, default=HERE / "EXP-0034")
    a = ap.parse_args(argv)
    print("template", hashlib.sha256(TEMPLATE.read_bytes()).hexdigest())
    for name, digest in write_briefs(a.out_dir):
        print(name, digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
