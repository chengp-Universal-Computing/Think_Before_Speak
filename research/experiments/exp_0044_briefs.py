"""cross_context_v3 (ADR-0006 §3, EXP-0044): write the 8 per-task author briefs from EXP-0034's template.

    python3 -m research.experiments.exp_0044_briefs [--out-dir research/experiments/EXP-0044]

ADR-0006 §3 keeps EXP-0034's template and task check unchanged. So this module does not copy the
template: it reads the frozen file ``research/experiments/EXP-0034/author_brief_template.md`` and
refuses to run if its sha256 is not the one ``research/frozen.json`` records. It fills
``{TASK_ID}``, ``{OUT}``, ``{DOMAIN}`` and ``{ARTIFACT}`` for every task in ``PLAN``, writes
``author_brief_<ID>.md`` and prints each file's sha256. Each author writes its task to
``orchestrator/state/cc_v3/<ID>.json`` (git-ignored), as in EXP-0024 and EXP-0034, and checks it
with ``python3 -m research.benchmarks.cross_context_v2 --tasks FILE --check`` (the template's
command, unchanged).

**PLAN** was drafted by runner session 55 (Cycle 4 research_planning, 2026-11-04): 8 held-out
domains and no dev task (the dev runs reuse EXP-0034's D11 and D12, which are development data
already). None repeats or neighbours a domain of Cycle 1's paired-handoff tasks (all software
work: billing proration, a mobile release, a data pipeline, SSO, a search reindex, alerting, a
model rollout, autoscaling, accessibility), of EXP-0024's 10 tasks or of EXP-0034's 14. It keeps
the mix of artifact formats: 3 YAML, 3 JSON and 2 markdown.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "EXP-0034" / "author_brief_template.md"
TEMPLATE_SHA256 = "ad23cb3dca7c454a6a0496fcb2405943577f8a464c62930d70c48c26f932bf79"
FIELDS = ("{TASK_ID}", "{OUT}", "{DOMAIN}", "{ARTIFACT}")

PLAN: list[tuple[str, str, str]] = [
    ("H31", "milk-quality payments at a dairy cooperative", "the milk-quality payment rules, as one YAML document"),
    ("H32", "lift-ticket pricing at a ski resort", "the lift-ticket price table, as one JSON document"),
    ("H33", "corrections and retractions at a regional newspaper", "the corrections policy, as one markdown document"),
    ("H34", "noise and working-hour limits at a housing construction site", "the site noise rules, as one YAML document"),
    ("H35", "pet adoption screening at an animal shelter", "the adoption screening steps, as a markdown checklist"),
    ("H36", "aid stations at a mountain trail race", "the aid-station plan, as one JSON document"),
    ("H37", "call-centre service levels at an electricity supplier", "the service-level targets, as one YAML document"),
    ("H38", "germination testing at a national seed bank", "the germination test schedule, as one JSON document"),
]


def out_path(task_id: str) -> str:
    return f"orchestrator/state/cc_v3/{task_id}.json"


def fill(template: str, task_id: str, domain: str, artifact: str) -> str:
    text = (template.replace("{TASK_ID}", task_id).replace("{OUT}", out_path(task_id))
            .replace("{DOMAIN}", domain).replace("{ARTIFACT}", artifact))
    left = [f for f in FIELDS if f in text]
    if left:
        raise ValueError(f"{task_id}: unfilled fields {left}")
    return text


def read_template(template_path: Path = TEMPLATE, sha256: str = TEMPLATE_SHA256) -> str:
    data = Path(template_path).read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != sha256:
        raise ValueError(f"template {template_path} has sha256 {got}, not the frozen {sha256}")
    template = data.decode("utf-8")
    missing = [f for f in FIELDS if f not in template]
    if missing:
        raise ValueError(f"template lacks {missing}")
    return template


def write_briefs(out_dir: Path, template_path: Path = TEMPLATE,
                 sha256: str = TEMPLATE_SHA256) -> list[tuple[str, str]]:
    template = read_template(template_path, sha256)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = []
    for task_id, domain, artifact in PLAN:
        p = Path(out_dir) / f"author_brief_{task_id}.md"
        p.write_text(fill(template, task_id, domain, artifact), encoding="utf-8")
        out.append((p.name, hashlib.sha256(p.read_bytes()).hexdigest()))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out-dir", type=Path, default=HERE / "EXP-0044")
    a = ap.parse_args(argv)
    print("template", hashlib.sha256(TEMPLATE.read_bytes()).hexdigest())
    for name, digest in write_briefs(a.out_dir):
        print(name, digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
