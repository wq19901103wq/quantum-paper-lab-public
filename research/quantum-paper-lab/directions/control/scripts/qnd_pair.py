"""Two lossless cavities and exact rational feasibility, standard library only."""

import argparse
import csv
import hashlib
import itertools
import json
import math
from fractions import Fraction as Q
from pathlib import Path
from qnd_optics import filters, sideband_phase
from qnd_rotation import ROOT, SHA, allowed, amplitude, cot_intervals, load_source


def rotation(x, pair):
    xi1, xi2, d1, d2 = pair
    return sum(sideband_phase(x, xi1, d1)) + sum(sideband_phase(x, xi2, d2))


def coefficients(pair):
    xi1, xi2, d1, d2 = pair
    u, w = d1 * d1 * (1 - xi1 * xi1), d2 * d2 * (1 - xi2 * xi2)
    v, z = 2 * xi1 * d1 * d1, 2 * xi2 * d2 * d2
    return u + w, u * w - v * z, v + z, v * w + z * u


def phase_one(A, b, exact=True):
    """Exact phase-I tableau (unrestricted 4 variables split into 8).
    Return max(-artificial variable); negative proves infeasibility.
    Bland index tie breaking; all pivots replayable using Fractions.
    """
    cast = Q if exact else float
    m, n = len(b), 8
    D = [[cast(x) for x in row] + [cast(-1), cast(rhs)] for row, rhs in zip(A, b)]
    D += [[cast(0)] * (n + 2), [cast(0)] * (n + 2)]
    D[m + 1][n] = cast(1)
    B, N = list(range(n, n + m)), list(range(n)) + [-1]
    pivots = 0
    T = [[cast(int(i == j)) for j in range(m)] for i in range(m)] + [
        [cast(0)] * m for _ in range(2)
    ]

    def pivot(r, s):
        nonlocal pivots
        inv = 1 / D[r][s]
        for i in range(m + 2):
            if i != r:
                T[i] = [a - D[i][s] * inv * v for a, v in zip(T[i], T[r])]
        T[r] = [v * inv for v in T[r]]
        for i in range(m + 2):
            if i == r:
                continue
            for j in range(n + 2):
                if j != s:
                    D[i][j] -= D[r][j] * D[i][s] * inv
        for j in range(n + 2):
            if j != s:
                D[r][j] *= inv
        for i in range(m + 2):
            if i != r:
                D[i][s] *= -inv
        D[r][s] = inv
        B[r], N[s] = N[s], B[r]
        pivots += 1

    r = min(range(m), key=lambda i: D[i][-1])
    if D[r][-1] >= 0:
        return cast(0), pivots
    pivot(r, n)
    eps = 0 if exact else 1e-9
    while True:
        choices = [j for j in range(n + 1) if D[m + 1][j] < -eps]
        if not choices:
            break
        s = min(choices, key=lambda j: N[j])
        choices = [i for i in range(m) if D[i][s] > eps]
        if not choices:
            raise ArithmeticError("unbounded phase I")
        r = min(choices, key=lambda i: (D[i][-1] / D[i][s], B[i]))
        pivot(r, s)
        if pivots > 10000:
            raise ArithmeticError("pivot budget")
    if exact and D[m + 1][-1] < 0:
        dual = T[m + 1]
        if not (
            all(v >= 0 for v in dual)
            and all(sum(dual[i] * A[i][j] for i in range(m)) == 0 for j in range(n))
            and sum(v * rhs for v, rhs in zip(dual, b)) == D[m + 1][-1] < 0
        ):
            raise ArithmeticError("invalid infeasibility certificate")
    return D[m + 1][-1], pivots


def rational_band(lo, hi):
    # Outward by at least 1e-7, much larger than transcendental roundoff.
    scale = 10**7
    return Q(math.floor(lo * scale) - 1, scale), Q(math.ceil(hi * scale) + 1, scale)


def constraints(ts, bands, signs):
    A, b = [], []

    def add(row, rhs):
        A.append(list(row) + [-v for v in row])
        b.append(rhs)

    for t, (lo, hi), s in zip(ts, bands, signs):
        # s*D >= 0; s*(N-lo*D)>=0; s*(hi*D-N)>=0
        add([0, 0, -s * t, -s], 0)
        add([-s * t, -s, s * lo * t, s * lo], s * t * t)
        add([s * t, s, -s * hi * t, -s * hi], -s * t * t)
    return A, b


def verify_enclosure(row, ranges):
    """Bracket the two roots of each quadratic using exact nominal x,y values."""
    x, y = Q(row["x"]), Q(row["paper"])
    k = 2 / (x * x * (1 + x * x))

    # u = cot(rho); cos(2*lambda+2*phi) = sin(2*rho+2*phi).
    def residual(a, b, ratio):
        cosine = (2 * a * b * (k * k - 1) + 2 * k * (a * a - b * b)) / (
            (a * a + b * b) * (1 + k * k)
        )
        return (1 + k * k) / (2 * k) * (Q(101, 20) - Q(99, 20) * cosine) - (
            x * y * ratio
        ) ** 2

    (a, b), (c, d) = sorted(ranges)
    if not a < b < c < d:
        raise ValueError("bands must be disjoint")
    for ratio in (Q(97, 100), Q(103, 100)):
        if not (
            residual(a, 1, ratio) * residual(b, 1, ratio) < 0
            and residual(c, 1, ratio) * residual(d, 1, ratio) < 0
        ):
            raise ValueError("not all crossings bracketed")
    # The two exterior tails and the gap have no threshold roots. Sample
    # one point per connected component to exclude the complement.
    for u, v in ((1, 0), (b + c, 2)):
        if residual(u, v, Q(97, 100)) * residual(u, v, Q(103, 100)) <= 0:
            raise ValueError("uncovered admissible angle")


def cases(rows, ids):
    ts = [Q(r["x"]) ** 2 for r in (rows[i] for i in ids)]
    bands = [
        [
            rational_band(lo, hi)
            for lo, hi in cot_intervals(allowed(rows[i]["x"], rows[i]["paper"]))
        ]
        for i in ids
    ]
    if not all(
        all(math.isfinite(float(v)) for band in bs for v in band) for bs in bands
    ):
        raise ValueError("finite bands required")
    for i, rs in zip(ids, bands):
        verify_enclosure(rows[i], rs)
    for choices in itertools.product(*bands):
        for orientation in (-1, 1):
            for cut in range(len(ids) + 1):
                signs = [
                    orientation if i < cut else -orientation for i in range(len(ids))
                ]
                yield constraints(ts, choices, signs)


def prove(rows, ids, exact=True):
    count = pivots = 0
    worst = None
    digest = hashlib.sha256()
    for A, b in cases(rows, ids):
        value, np = phase_one(A, b, exact)
        count += 1
        pivots += np
        if value >= (-1e-8 if not exact else 0):
            return dict(excluded=False, cases_checked=count)
        worst = value if worst is None else max(worst, value)
        digest.update((str(value) + "\n").encode())
    return dict(
        excluded=True,
        indices=ids,
        eps_lines=[rows[i]["eps_line"] for i in ids],
        cases=count,
        pivots=pivots,
        largest_phase_one_objective=str(worst),
        objective_sha256=digest.hexdigest(),
        outward_cot_padding=1e-7,
        arithmetic="Fraction exact" if exact else "float screening",
        rational_cot_bands=[
            [
                [str(v) for v in rational_band(lo, hi)]
                for lo, hi in cot_intervals(allowed(rows[i]["x"], rows[i]["paper"]))
            ]
            for i in ids
        ],
        x=[rows[i]["x"] for i in ids],
        dual_checked=exact,
    )


def summary(rows, angles):
    records = []
    for r, angle in zip(rows, angles):
        y = amplitude(r["x"], angle)
        records.append(
            [r["eps_line"], r["x"], r["paper"], y, y - r["paper"], y / r["paper"] - 1]
        )
    worst = max(records, key=lambda r: abs(r[-1]))
    return dict(
        points=len(records),
        pass_3pct=sum(abs(r[-1]) <= 0.03 for r in records),
        max_relative_amplitude_error=abs(worst[-1]),
        worst=dict(
            zip(
                ["eps_line", "x", "paper", "computed", "delta", "relative_delta"], worst
            )
        ),
    ), records


def build():
    rows = sorted(
        (
            r
            for r in load_source(ROOT / "results/qnd-source-20261216/source.csv")
            if r["curve"] == "fixed"
        ),
        key=lambda r: r["x"],
    )
    pair = filters(2)
    paper, records = summary(
        rows, [-math.pi / 2 + rotation(r["x"], pair) for r in rows]
    )
    fixed, extra = summary(rows, [-math.pi / 4 + rotation(r["x"], pair) for r in rows])
    # Fixed before exact arithmetic; small subset spans the dip and both shoulders.
    ids = [0, 2, 4, 23, 28, 35, 70]
    cert = prove(rows, ids)
    metrics = dict(
        status_scope="execution",
        paper_reproduced=False,
        source_sha256=SHA,
        protocol=dict(p=1, s=0.1, tolerance=0.03, training=0, fitting=0, points=117),
        paper_cavities=dict(
            z=2,
            xi1=pair[0],
            xi2=pair[1],
            d1=pair[2],
            d2=pair[3],
            coefficients=coefficients(pair),
        ),
        paper_frequency_dependent_input=paper,
        fixed_minus_pi_over_four_same_pair=fixed,
        arbitrary_pair=cert,
    )
    return metrics, [a + b[3:] for a, b in zip(records, extra)]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    args = p.parse_args(argv)
    metrics, records = build()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with (path.parent / "comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "eps_line",
                "x",
                "paper",
                "paper_pair_si",
                "delta_si",
                "relative_si",
                "fixed_same_pair",
                "delta_fixed_pair",
                "relative_fixed_pair",
            ]
        )
        w.writerows(
            [
                [format(v, ".10g") if isinstance(v, float) else v for v in r]
                for r in records
            ]
        )
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == "__main__":
    main()
