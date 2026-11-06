"""Exact check of every n quoted in the preregistration's §5.2 table (reviewer script).

For each cell (delta, power, sigma) with quoted n: exact power at n-1 and n, so that n is the
smallest exact n iff power(n-1) < target <= power(n). Reuses exact_power.py's integrals, with the
t quantile memoised.
"""
import functools
import sys

sys.path.insert(0, "/tmp/claude-501/s08rev-proposals/scratch")
import exact_power as ep  # noqa: E402

ep.t_q = functools.lru_cache(maxsize=None)(ep.t_q)

QUOTED = {  # (delta, power): n for sigma 0.10, 0.15, 0.20, 0.25, 0.30 (preregistration §5.2)
    (0.10, 0.80): (10, 20, 34, 51, 73),
    (0.10, 0.90): (13, 26, 44, 68, 97),
    (0.05, 0.80): (34, 73, 128, 198, 285),
}
SIGMAS = (0.10, 0.15, 0.20, 0.25, 0.30)
for (delta, target), ns in QUOTED.items():
    for s, n in zip(SIGMAS, ns):
        lo = ep.power_one_sided_exact(n - 1, delta, s, 0.025)
        hi = ep.power_one_sided_exact(n, delta, s, 0.025)
        verdict = "smallest exact n" if lo < target <= hi else (
            "exact n is larger" if hi < target else "exact n is smaller")
        print(f"delta {delta:.2f} power {target:.2f} sigma {s:.2f} quoted n {n}: "
              f"exact power(n-1)={lo:.4f} power(n)={hi:.4f} -> {verdict}")
