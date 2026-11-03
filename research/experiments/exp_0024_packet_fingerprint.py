"""EXP-0024: fingerprint every packet arm (3 and 3L) on the dev and held-out tasks.

Run before and after a change to the packet code, to show that the change leaves every packet
the registered benchmark will use byte-identical. For each task file and arm it prints the
number of packets, how many are ``ready``, and one sha256 over every packet's JSON bytes and
default markdown rendering, in task order. It prints no task content, so the held-out tasks stay
unread. It also counts messages containing ``[[`` (an explicit reference in the intent).

    python3 -m research.experiments.exp_0024_packet_fingerprint

Deterministic; no model calls.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_runs as runs
from tbs import packet02

ROOT = Path(__file__).resolve().parents[2]
TASK_FILES = ("dev.json", "heldout.json")


def fingerprint() -> list[str]:
    lines = []
    for name in TASK_FILES:
        tasks = cc.load_tasks(ROOT / "research/benchmarks/cross_context_v1" / name)
        explicit = sum(1 for t in tasks if "[[" in t["message"])
        lines.append(f"{name} tasks {len(tasks)} messages with [[ {explicit}")
        for arm in ("3", "3L"):
            h = hashlib.sha256()
            statuses = []
            for t in tasks:
                doc = runs.packet_for(t, arm)
                h.update(packet02.to_json(doc).encode("utf-8"))
                h.update(packet02.render_markdown(doc).encode("utf-8"))
                statuses.append(doc["status"])
            lines.append(f" arm {arm} packets {len(statuses)} ready {statuses.count(packet02.READY)} "
                         f"sha256 {h.hexdigest()}")
    return lines


if __name__ == "__main__":
    print("\n".join(fingerprint()))
