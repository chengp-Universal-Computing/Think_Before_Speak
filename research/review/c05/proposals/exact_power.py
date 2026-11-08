"""Independent exact power for the vNext preregistration's paired t decisions (reviewer script).

Stdlib only. No code is shared with sample_size.py.

Model: per-task paired differences d_t ~ N(delta, sigma^2), i.i.d., n tasks.
dbar ~ N(delta, sigma^2/n); s^2 = sigma^2 * V / nu with V ~ chi^2_nu, nu = n - 1, independent.

Exact probabilities are integrals over V of normal probabilities given V, computed by
composite Simpson integration of the chi-square density over [lo, hi] covering all mass.
The t quantile is computed independently by integrating the t density with a fine Simpson rule
and bisection, and is cross-checked against published table values.

1. One-sided superiority / non-inferiority power: P(T' > t_{1-a, nu}), T' noncentral t with
   ncp = delta*sqrt(n)/sigma (delta = true difference + margin for non-inferiority).
2. H1's full "supported" rule (accuracy part): lower 95% bound > 0 AND dbar >= 0.05.
3. TOST power at true difference 0, exact: P(|dbar| < margin - t_{1-a,nu} * s/sqrt(n)).
"""
from __future__ import annotations

import math
import sys
from statistics import NormalDist

Z = NormalDist()


def t_pdf(x, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + x * x / nu) ** (-(nu + 1) / 2)


def t_cdf_pos(x, nu, steps=4000):
    h = x / steps
    s = t_pdf(0, nu) + t_pdf(x, nu)
    for i in range(1, steps):
        s += (4 if i % 2 else 2) * t_pdf(i * h, nu)
    return 0.5 + s * h / 3


def t_q(p, nu):
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_cdf_pos(mid, nu) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def chi2_logpdf(v, nu):
    return (nu / 2 - 1) * math.log(v) - v / 2 - (nu / 2) * math.log(2) - math.lgamma(nu / 2)


def integrate_over_v(f, nu, steps=6000):
    """E[f(V)] for V ~ chi^2_nu by Simpson over [lo, hi] covering essentially all mass."""
    sd = math.sqrt(2 * nu)
    lo = max(1e-9, nu - 12 * sd)
    hi = nu + 14 * sd
    h = (hi - lo) / steps
    tot = 0.0
    for i in range(steps + 1):
        v = lo + i * h
        w = 1 if i in (0, steps) else (4 if i % 2 else 2)
        tot += w * math.exp(chi2_logpdf(v, nu)) * f(v)
    return tot * h / 3


def power_one_sided_exact(n, delta, sigma, alpha):
    nu = n - 1
    tc = t_q(1 - alpha, nu)
    se = sigma / math.sqrt(n)
    # reject if dbar > tc * s/sqrt(n) = tc * se * sqrt(V/nu)
    return integrate_over_v(lambda v: 1 - Z.cdf((tc * se * math.sqrt(v / nu) - delta) / se), nu)


def power_h1_full(n, delta, sigma, alpha=0.025, floor=0.05):
    nu = n - 1
    tc = t_q(1 - alpha, nu)
    se = sigma / math.sqrt(n)
    return integrate_over_v(
        lambda v: 1 - Z.cdf((max(floor, tc * se * math.sqrt(v / nu)) - delta) / se), nu)


def power_tost_exact(n, margin, sigma, alpha=0.05):
    nu = n - 1
    tc = t_q(1 - alpha, nu)
    se = sigma / math.sqrt(n)

    def f(v):
        half = margin - tc * se * math.sqrt(v / nu)
        if half <= 0:
            return 0.0
        return 2 * Z.cdf(half / se) - 1

    return integrate_over_v(f, nu)


def main():
    # Quantile cross-checks against standard table values.
    print("== t quantile cross-checks (standard tables) ==")
    for p, nu, table in ((0.975, 59, 2.0010), (0.975, 50, 2.0086), (0.95, 59, 1.6711),
                         (0.95, 53, 1.6741), (0.975, 39, 2.0227), (0.9875, 61, 2.2958)):
        print(f"t_{p},{nu} = {t_q(p, nu):.4f} (table {table})")
    # Sanity: total probability of chi-square integration.
    print("chi2 mass check nu=59:", f"{integrate_over_v(lambda v: 1.0, 59):.6f}")
    sigmas = (0.10, 0.15, 0.20, 0.25, 0.30)
    print()
    print("== exact one-sided power, superiority delta 0.10, alpha 0.025 ==")
    for n in (40, 51, 52, 60):
        print(n, " | ".join(f"s{s:.2f}={power_one_sided_exact(n, 0.10, s, 0.025):.4f}"
                            for s in sigmas))
    print()
    print("== exact non-inferiority (margin 0.05, true diff 0), alpha 0.025 ==")
    for n in (40, 52, 60):
        print(n, " | ".join(f"s{s:.2f}={power_one_sided_exact(n, 0.05, s, 0.025):.4f}"
                            for s in sigmas))
    print()
    print("== exact TOST, true diff 0, alpha 0.05 each side ==")
    for n, margin in ((40, 0.10), (52, 0.10), (54, 0.10), (60, 0.10), (60, 0.05), (40, 0.05)):
        print(n, margin, " | ".join(f"s{s:.2f}={power_tost_exact(n, margin, s):.4f}"
                                    for s in sigmas))
    print()
    print("== smallest n with exact power >= 0.80 / 0.90, superiority delta 0.10, alpha 0.025 ==")
    for target in (0.80, 0.90):
        row = []
        for s in sigmas:
            n = 3
            while power_one_sided_exact(n, 0.10, s, 0.025) < target:
                n += 1
            row.append(f"s{s:.2f}={n}")
        print(target, " | ".join(row))
    print()
    print("== smallest n, Bonferroni alpha 0.0125, delta 0.10, power 0.80 ==")
    row = []
    for s in sigmas:
        n = 3
        while power_one_sided_exact(n, 0.10, s, 0.0125) < 0.80:
            n += 1
        row.append(f"s{s:.2f}={n}")
    print(" | ".join(row))
    print()
    print("== smallest n exact TOST margin 0.10, power 0.80 ==")
    row = []
    for s in sigmas:
        n = 3
        while power_tost_exact(n, 0.10, s) < 0.80:
            n += 1
        row.append(f"s{s:.2f}={n}")
    print(" | ".join(row))
    print()
    print("== H1's full accuracy rule (lower bound > 0 AND dbar >= 0.05), true delta 0.10 ==")
    for n in (52, 60):
        print(n, " | ".join(f"s{s:.2f}={power_h1_full(n, 0.10, s):.4f}" for s in sigmas))
    print("== H1's full rule at true delta 0.05 and 0.07 (n 60) ==")
    for d in (0.05, 0.07):
        print(d, " | ".join(f"s{s:.2f}={power_h1_full(60, d, s):.4f}" for s in sigmas))
    print("== P(dbar >= 0.05 alone), n 60, true delta 0.10 ==")
    print(" | ".join(f"s{s:.2f}={1 - Z.cdf((0.05 - 0.10) / (s / math.sqrt(60))):.4f}"
                     for s in sigmas))


if __name__ == "__main__":
    sys.exit(main())
