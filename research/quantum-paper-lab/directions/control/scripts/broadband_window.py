"""Rectangular projection of stationary spectra; Python 3.11 standard library."""

import argparse
import cmath
import csv
import json
import math
from pathlib import Path

EPS = (0.1, 0.2, 0.4, 0.6, 1.0)
PAPER = {5: (5.8, 8.6, 12.4, 15.2, 19.6), 6: (1.2, 2.6, 4.2, 5.2, 6.8)}
H = 0.1
T = 2 * math.pi / H
THRESHOLD = 0.51


def terms(e, figure):
    """N=V/2=1+sum C/(omega**2+a**2), simplified before e=1."""
    if not 0 < e <= 1 or figure not in (5, 6):
        raise ValueError("require 0<epsilon<=1 and figure 5 or 6")
    if figure == 5:
        return ((-4 * e, complex(1 + e)),)
    a = cmath.sqrt(1 + e * e - 2j * e)
    return ((2j * e, a), (-2j * e, a.conjugate()))


def noise(e, w, figure):
    return 1 + sum(c / (w * w + a * a) for c, a in terms(e, figure)).real


def triangle(z, duration):
    return 1 / z - (1 - cmath.exp(-z * duration)) / (duration * z * z)


def projected_noise(e, w, figure, duration=T):
    return (
        1
        + sum(
            c
            * (triangle(a - 1j * w, duration) + triangle(a + 1j * w, duration))
            / (2 * a)
            for c, a in terms(e, figure)
        ).real
    )


def fidelity(e, w, figure, duration=None):
    n = (
        noise(e, w, figure)
        if duration is None
        else projected_noise(e, w, figure, duration)
    )
    return 1 / (1 + n)


def covariance(e, m, n, figure, h=H):
    """Hermitian excess-noise covariance in [0,T] complex Fourier modes."""
    duration = 2 * math.pi / h
    if m == n:
        return projected_noise(e, m * h, figure, duration)
    wm, wn = m * h, n * h
    delta = wm - wn

    def integral(z):
        return (1 - cmath.exp(-z * duration)) / z

    return sum(
        c
        / (2 * a * duration * 1j * delta)
        * (
            integral(a - 1j * wn)
            - integral(a - 1j * wm)
            + integral(a + 1j * wm)
            - integral(a + 1j * wn)
        )
        for c, a in terms(e, figure)
    )


def numerical_covariance(e, wm, wn, figure, duration=T, limit=160, step=0.0025):
    """Independent frequency-domain Simpson integral of N-1 times window kernels.

    Vacuum overlap is analytic, so omitted tails decay as omega^-4.
    """

    def kernel(x):
        z = x * duration / 2
        return cmath.exp(1j * z) * (1 if abs(z) < 1e-14 else math.sin(z) / z)

    count = 2 * math.ceil(limit / step)
    dx = 2 * limit / count
    total = 0j
    for i in range(count + 1):
        w = -limit + i * dx
        value = (noise(e, w, figure) - 1) * kernel(w - wm) * kernel(w - wn).conjugate()
        total += (1 if i in (0, count) else 4 if i % 2 else 2) * value
    d = (wm - wn) * duration / 2
    vacuum = cmath.exp(-1j * d) * (1 if abs(d) < 1e-14 else math.sin(d) / d)
    return vacuum + duration / (2 * math.pi) * dx * total / 3


def cutoff(e, figure, duration=None):
    if fidelity(e, 0, figure, duration) < THRESHOLD:
        return None
    lo, hi = 0.0, 16.0
    while fidelity(e, hi, figure, duration) >= THRESHOLD:
        hi *= 2
    for _ in range(80):
        mid = (lo + hi) / 2
        if fidelity(e, mid, figure, duration) >= THRESHOLD:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def span(e, figure, offset=0.0, duration=T):
    r = cutoff(e, figure, duration)
    if r is None or r / H < offset:
        return {"span": 0.0, "count": 0}
    last = math.floor(r / H - offset)
    edge = (last + offset) * H
    count = 2 * last + 1 if offset == 0 else 2 * last + 2
    return {
        "span": 2 * edge,
        "count": count,
        "last_f": fidelity(e, edge, figure, duration),
        "next_f": fidelity(e, edge + H, figure, duration),
    }


def build():
    rows = []
    correlations = []
    checks = []
    for figure in (5, 6):
        for e, p in zip(EPS, PAPER[figure]):
            r = cutoff(e, figure, T)
            integer = span(e, figure)
            half = span(e, figure, 0.5)
            infinite = 2 * cutoff(e, figure)
            row = {
                "figure": figure,
                "epsilon": e,
                "paper": p,
                "window_continuous": 2 * r,
                "integer_span": integer["span"],
                "half_integer_span": half["span"],
                "infinite_continuous": infinite,
                "infinite_integer_span": span(e, figure, duration=None)["span"],
                "integer_count": integer["count"],
                "integer_last_f": integer["last_f"],
                "integer_next_f": integer["next_f"],
            }
            for key in (
                "window_continuous",
                "integer_span",
                "half_integer_span",
                "infinite_continuous",
                "infinite_integer_span",
            ):
                row[key + "_delta"] = row[key] - p
                row[key + "_pass"] = abs(row[key] - p) <= 0.05 + 1e-12
            rows.append(row)
            # Full retained integer block: keep summaries, not a dense matrix.
            n = (integer["count"] - 1) // 2
            diag = {m: covariance(e, m, m, figure) for m in range(-n, n + 1)}
            maximum = 0.0
            for m in diag:
                for k in range(m + 1, n + 1):
                    maximum = max(
                        maximum,
                        abs(covariance(e, m, k, figure)) / math.sqrt(diag[m] * diag[k]),
                    )
            correlations.append(
                {
                    "figure": figure,
                    "epsilon": e,
                    "modes": len(diag),
                    "max_abs_noise_correlation": maximum,
                    "cov_0_1_real": covariance(e, 0, 1, figure).real,
                }
            )
            for wm, wn in ((0.0, 0.0), (0.0, H), (r, r)):
                exact = (
                    projected_noise(e, wm, figure)
                    if wm == wn
                    else covariance(e, 0, 1, figure)
                )
                coarse = numerical_covariance(e, wm, wn, figure, limit=40, step=0.005)
                fine = numerical_covariance(e, wm, wn, figure)
                checks.append(
                    {
                        "figure": figure,
                        "epsilon": e,
                        "wm": wm,
                        "wn": wn,
                        "abs_error": abs(fine - exact),
                        "refinement_change": abs(fine - coarse),
                    }
                )
    keys = (
        "window_continuous",
        "integer_span",
        "half_integer_span",
        "infinite_continuous",
        "infinite_integer_span",
    )
    return {
        "schema": 1,
        "h": H,
        "dimensionless_duration": T,
        "physical_duration_us": 2 * 180 / (H * 790e6) * 1e6,
        "threshold": THRESHOLD,
        "bandwidth_tolerance": 0.05,
        "gain_scope": "stationary frequency-wise optimum before projection",
        "rows": rows,
        "pass_counts": {k: sum(r[k + "_pass"] for r in rows) for k in keys},
        "correlations": correlations,
        "numerical_checks": checks,
        "max_quadrature_error": max(c["abs_error"] for c in checks),
        "paper_reproduced": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, default=Path("replay/broadband-window/metrics.json")
    )
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["rows"])
    print(
        json.dumps(
            {
                "pass_counts": result["pass_counts"],
                "max_quadrature_error": result["max_quadrature_error"],
            }
        )
    )


if __name__ == "__main__":
    main()
