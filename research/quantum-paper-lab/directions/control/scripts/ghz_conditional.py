"""Fixed-action GHZ4 control under the finite-time Born measurement law."""

import argparse
import csv
import json
import math
from pathlib import Path


def calc(alpha, theta=0.2, n=9, N=4096):
    """Integrate over the sufficient statistic (mean readout) by Simpson's rule."""
    if n < 0 or N < 2 or N % 2:
        raise ValueError("need nonnegative count and positive even quadrature size")
    if len(alpha) != 4 or max(map(abs, alpha)) > 5 or abs(theta / 0.4) > 5:
        raise ValueError("action outside [-5,5]")
    a = [
        math.cos(theta / 2) ** (4 - j.bit_count())
        * math.sin(theta / 2) ** j.bit_count()
        for j in range(16)
    ]
    c = [
        sum(x * (1 if not j & (1 << i) else -1) for i, x in enumerate(alpha))
        for j in range(16)
    ]
    p = [x * x for x in a]
    k = 0.3 * 0.2 * n
    coh = a[0] * a[15] * math.exp(-k * (c[0] - c[15]) ** 2)
    exact = (p[0] + p[15]) / 2 + coh
    energy = -3 * math.cos(theta) ** 2 - sum(
        a[j] * a[15 - j] * math.exp(-k * (c[j] - c[15 - j]) ** 2) for j in range(16)
    )
    mass, mean, second, numcoh = 1.0, exact, exact**2, coh
    if k and max(c) != min(c):
        s = 1 / math.sqrt(8 * k)
        lo = min(c) - 12 * s
        h = (max(c) + 12 * s - lo) / N
        out = [0.0] * 4
        for i in range(N + 1):
            r = lo + i * h
            L = [
                math.exp(-4 * k * (v - r) ** 2) / (s * math.sqrt(2 * math.pi))
                for v in c
            ]
            d = sum(x * y for x, y in zip(p, L))
            z = a[0] * a[15] * math.sqrt(L[0] * L[15])
            f = ((p[0] * L[0] + p[15] * L[15]) / 2 + z) / d if d else 0
            w = (1 if i in (0, N) else 4 if i % 2 else 2) * h / 3
            for j, v in enumerate((d, d * f, d * f * f, z)):
                out[j] += w * v
        mass, mean, second, numcoh = out
    return dict(
        fidelity=mean,
        analytic=exact,
        sd=math.sqrt(max(0, second - mean**2)) if theta else 0.0,
        mass=mass,
        coherence=numcoh,
        analytic_coherence=coh,
        energy=energy,
        paper=0.9979,
        delta_pp=100 * (mean - 0.9979),
    )


def run():
    rows = {}
    for name, alpha, t in (
        ("equal", (1, 1, 1, 1), 0.2),
        ("balanced", (1, 1, -1, -1), 0.2),
        ("no_rotation", (1, 1, 1, 1), 0),
        ("no_measurement", (0, 0, 0, 0), 0.2),
    ):
        row = calc(alpha, t)
        fine = calc(alpha, t, N=8192)
        row["refinement"] = max(abs(row[k] - fine[k]) for k in row)
        assert (
            max(
                row["refinement"],
                abs(row["mass"] - 1),
                abs(row["fidelity"] - row["analytic"]),
                abs(row["coherence"] - row["analytic_coherence"]),
            )
            < 1e-9
        )
        rows[name] = dict(row, alpha=list(alpha), theta=t, beta_first=t / 0.4)
    return dict(
        paper_reproduced=False,
        gamma=0.3,
        dt=0.2,
        gamma_T=0.6,
        steps=10,
        measurements=9,
        training_updates=0,
        rule="S3 exact Born",
        cases=rows,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    dest = ap.parse_args().output
    data = run()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    keys = [
        "paper",
        "fidelity",
        "delta_pp",
        "sd",
        "coherence",
        "analytic_coherence",
        "energy",
    ]
    with dest.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["case"] + keys)
        for name, row in data["cases"].items():
            w.writerow([name] + [row[k] for k in keys])


if __name__ == "__main__":
    main()
