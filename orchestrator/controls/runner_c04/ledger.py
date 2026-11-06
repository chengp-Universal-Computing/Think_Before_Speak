"""Token ledger: one JSON line per agent session, append-only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def total_tokens(usage: dict[str, Any]) -> int:
    """All tokens processed, cache reads included (conservative for the budget)."""
    return sum(int(usage.get(k) or 0) for k in TOKEN_FIELDS)


class TokenLedger:
    def __init__(self, path: Path):
        self.path = path

    def append(self, entry: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")

    def entries(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        out = []
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue  # a torn final line from a crash is skipped, not fatal
        return out

    def totals(self, entries: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
        sums = {k: 0 for k in TOKEN_FIELDS}
        cost = 0.0
        n = 0
        for e in entries if entries is not None else self.entries():
            n += 1
            for k in TOKEN_FIELDS:
                sums[k] += int(e.get("usage", {}).get(k) or 0)
            cost += float(e.get("cost_usd") or 0)
        sums["total_tokens"] = sum(sums[k] for k in TOKEN_FIELDS)
        sums["sessions"] = n
        sums["reported_cost_usd"] = round(cost, 4)
        return sums

    def for_cycle(self, cycle: int) -> dict[str, Any]:
        return self.totals(e for e in self.entries() if e.get("cycle") == cycle)
