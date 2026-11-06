"""Sample-size reasoning for the vNext preregistration proposal (Cycle 05, runner session 6).

Run from the repository root (stdlib only, no model calls, reads committed records only):

    python3 -I -B research/experiments/C05/session06/sample_size.py

It prints three things:

1. The spread of per-task differences between arms in the first run's held-out analyses
   (EXP-0034 and EXP-0044, the ``per_task_diff`` of every registered comparison), as anchors for
   the standard deviation of a per-task paired difference. These are historical records, read only.
2. The number of tasks a paired comparison needs, by the usual normal approximation with a
   Student-t correction: power ~= Phi(delta * sqrt(n) / sigma - t_{1-alpha, n-1}), for
   superiority or non-inferiority (one-sided alpha), and for equivalence by two one-sided tests
   (true difference 0). It also prints the smallest difference detectable at given n.
3. The call counts of the proposed design (arithmetic only).

Nothing here is a measurement of the vNext benchmark, which does not exist yet.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import NormalDist, mean, stdev

ROOT = Path(__file__).resolve().parents[4]
ANALYSES = ("research/experiments/EXP-0034/analysis_heldout.json",
            "research/experiments/EXP-0044/analysis_heldout.json")
Z = NormalDist()


def t_cdf(x: float, df: int) -> float:
    """Student-t CDF by Simpson integration of the density from 0 (symmetry for the rest)."""
    if x < 0:
        return 1.0 - t_cdf(-x, df)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    steps = 400
    h = x / steps
    total = 0.0
    for i in range(steps + 1):
        u = i * h
        w = 1 if i in (0, steps) else (4 if i % 2 else 2)
        total += w * c * (1 + u * u / df) ** (-(df + 1) / 2)
    return 0.5 + total * h / 3


_TQ: dict[tuple[float, int], float] = {}


def t_quantile(p: float, df: int) -> float:
    """The p-quantile of Student's t (p > 0.5) by bisection; memoised."""
    key = (p, df)
    if key not in _TQ:
        lo, hi = 0.0, 20.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if t_cdf(mid, df) < p:
                lo = mid
            else:
                hi = mid
        _TQ[key] = (lo + hi) / 2
    return _TQ[key]


def power_one_sided(n: int, delta: float, sigma: float, alpha: float) -> float:
    return Z.cdf(delta * math.sqrt(n) / sigma - t_quantile(1 - alpha, n - 1))


def n_one_sided(delta: float, sigma: float, alpha: float, power: float) -> int:
    # The t-based n is never below the normal-approximation n, so start the search there.
    z_n = ((Z.inv_cdf(1 - alpha) + Z.inv_cdf(power)) * sigma / delta) ** 2
    n = max(3, math.floor(z_n))
    while power_one_sided(n, delta, sigma, alpha) < power:
        n += 1
    return n


def power_tost(n: int, margin: float, sigma: float, alpha: float) -> float:
    """Power of two one-sided tests when the true difference is 0 (approximation)."""
    t = t_quantile(1 - alpha, n - 1)
    return max(0.0, 2 * Z.cdf(margin * math.sqrt(n) / sigma - t) - 1)


def n_tost(margin: float, sigma: float, alpha: float, power: float) -> int:
    z_n = ((Z.inv_cdf(1 - alpha) + Z.inv_cdf((1 + power) / 2)) * sigma / margin) ** 2
    n = max(3, math.floor(z_n))
    while power_tost(n, margin, sigma, alpha) < power:
        n += 1
    return n


def mde_one_sided(n: int, sigma: float, alpha: float, power: float) -> float:
    return (t_quantile(1 - alpha, n - 1) + Z.inv_cdf(power)) * sigma / math.sqrt(n)


def history() -> None:
    print("== 1. Per-task differences in the first run's held-out analyses (read only) ==")
    print("file | comparison | receiver | tasks | mean diff | SD of per-task diff")
    different = []   # rows comparing arms that carry different values: q5*, q6*, q9_ (not q9L)
    for rel in ANALYSES:
        data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        for name in sorted(data):
            q = data[name]
            if not (isinstance(q, dict) and isinstance(q.get("per_task_diff"), dict)):
                continue
            diffs = [float(v) for v in q["per_task_diff"].values()]
            sd = f"{stdev(diffs):.3f}" if len(diffs) > 1 else "n/a"
            print(f"{rel.split('/')[2]} | {name} ({q.get('a')} vs {q.get('b')}) | "
                  f"{q.get('receiver')} | {len(diffs)} | {mean(diffs):+.3f} | {sd}")
            if name.startswith(("q5", "q6", "q9_")) and len(diffs) > 1:
                different.append(stdev(diffs))
    different.sort()
    mid = len(different) // 2
    median = (different[mid] if len(different) % 2
              else (different[mid - 1] + different[mid]) / 2)
    print(f"rows comparing arms that carry different values (q5*, q6*, q9_): {len(different)}; "
          f"SD min {different[0]:.3f}, median {median:.4f}, max {different[-1]:.3f} "
          "(added by session 6 after the fresh check's P8)")


def tables() -> None:
    sigmas = (0.10, 0.15, 0.20, 0.25, 0.30)
    print()
    print("== 2a. Tasks needed, superiority or non-inferiority, one-sided alpha 0.025 ==")
    print("delta | power | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    for delta in (0.05, 0.10, 0.15):
        for power in (0.80, 0.90):
            row = [str(n_one_sided(delta, s, 0.025, power)) for s in sigmas]
            print(f"{delta:.2f} | {power:.2f} | " + " | ".join(row))
    print()
    print("== 2b. The same with one-sided alpha 0.0125 (Bonferroni over two questions) ==")
    print("delta | power | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    for delta in (0.05, 0.10):
        for power in (0.80, 0.90):
            row = [str(n_one_sided(delta, s, 0.0125, power)) for s in sigmas]
            print(f"{delta:.2f} | {power:.2f} | " + " | ".join(row))
    print()
    print("== 2c. Tasks needed, equivalence by two one-sided tests (alpha 0.05 each side), "
          "true difference 0 ==")
    print("margin | power | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    for margin in (0.05, 0.10):
        for power in (0.80, 0.90):
            row = [str(n_tost(margin, s, 0.05, power)) for s in sigmas]
            print(f"{margin:.2f} | {power:.2f} | " + " | ".join(row))
    print()
    print("== 2d. Smallest one-sided-detectable mean difference (alpha 0.025, power 0.80) ==")
    print("tasks | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    for n in (24, 32, 40, 48, 60):
        print(f"{n} | " + " | ".join(f"{mde_one_sided(n, s, 0.025, 0.80):.3f}" for s in sigmas))
    print()
    print("== 2e. Power at 40 tasks ==")
    print("test | delta or margin | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    print("superiority, alpha 0.025 | 0.10 | "
          + " | ".join(f"{power_one_sided(40, 0.10, s, 0.025):.3f}" for s in sigmas))
    print("non-inferiority, alpha 0.025, true diff 0 | 0.05 | "
          + " | ".join(f"{power_one_sided(40, 0.05, s, 0.025):.3f}" for s in sigmas))
    print("equivalence (TOST), alpha 0.05, true diff 0 | 0.05 | "
          + " | ".join(f"{power_tost(40, 0.05, s, 0.05):.3f}" for s in sigmas))
    print("equivalence (TOST), alpha 0.05, true diff 0 | 0.10 | "
          + " | ".join(f"{power_tost(40, 0.10, s, 0.05):.3f}" for s in sigmas))
    for label, n in (("2f", 52), ("2g", 60)):
        print()
        print(f"== {label}. Power at {n} tasks (added by session 6 after the fresh check's P8) ==")
        print("test | delta or margin | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
        print("superiority, alpha 0.025 | 0.10 | "
              + " | ".join(f"{power_one_sided(n, 0.10, s, 0.025):.3f}" for s in sigmas))
        print("non-inferiority, alpha 0.025, true diff 0 | 0.05 | "
              + " | ".join(f"{power_one_sided(n, 0.05, s, 0.025):.3f}" for s in sigmas))
        print("equivalence (TOST), alpha 0.05, true diff 0 | 0.10 | "
              + " | ".join(f"{power_tost(n, 0.10, s, 0.05):.3f}" for s in sigmas))
        if n == 60:
            print("equivalence (TOST), alpha 0.05, true diff 0 | 0.05 | "
                  + " | ".join(f"{power_tost(n, 0.05, s, 0.05):.3f}" for s in sigmas))
    print()
    print("== 2h. H3 at 54 tasks (60 less the 10% without a valid SFS; added after the second "
          "check's R12) ==")
    print("test | margin | " + " | ".join(f"sigma {s:.2f}" for s in sigmas))
    print("equivalence (TOST), alpha 0.05, true diff 0 | 0.10 | "
          + " | ".join(f"{power_tost(54, 0.10, s, 0.05):.3f}" for s in sigmas))


def calls() -> None:
    print()
    print("== 3. Call counts of the proposed design (arithmetic) ==")
    tasks, arms, repeats, receivers = 40, 4, 3, 2
    one_shot = tasks * arms * repeats * receivers
    print(f"one-shot receiver calls: {tasks} tasks x {arms} arms x {repeats} repeats x "
          f"{receivers} receivers = {one_shot}")
    interactive = tasks * arms * repeats
    print(f"interactive condition (deciding receiver only): {tasks} x {arms} x {repeats} = "
          f"{interactive} first turns, each with at most 1 answer call and 1 second turn, so at "
          f"most {interactive * 3} calls")
    senders = tasks * 2
    print(f"sender calls: {tasks} tasks x 2 (selector for C and D, summarizer for B) = {senders}, "
          f"plus at most {tasks} selector repairs")
    print(f"Williams design rows for 4 arms: 4; for 5 arms: 10; 40 tasks is a multiple of both: "
          f"{40 % 4 == 0 and 40 % 10 == 0}")
    # Added by session 6 after the fresh check (P2, P8): 60 tasks with the gold-facts arm C*.
    tasks, arms = 60, 5
    print(f"(revised design) one-shot receiver calls: {tasks} tasks x {arms} arms (A, B, C, C*, D) "
          f"x {repeats} repeats x {receivers} receivers = {tasks * arms * repeats * receivers}")
    print(f"(revised design) interactive condition, deciding receiver, arms A to D: {tasks} x 4 x "
          f"{repeats} = {tasks * 4 * repeats} first turns, so at most {tasks * 4 * repeats * 3} calls")
    print(f"(revised design) sender calls: {tasks} x 2 = {tasks * 2}, plus at most {tasks} selector "
          f"repairs and up to 2 retries per sender call; 60 tasks is a multiple of 4 and of 10: "
          f"{60 % 4 == 0 and 60 % 10 == 0}")


if __name__ == "__main__":
    history()
    tables()
    calls()
