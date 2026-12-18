"""Directional fourth-order boundary coefficients for Fern's CSS row map."""

import argparse
import csv
from decimal import Decimal as D, localcontext
import itertools
import json
from pathlib import Path

EPS = tuple(map(D, ("0.08", "0.04", "0.02", "0.01", "0.005")))
DIRECTIONS = {
    "100": (D(1), D(0), D(0)),
    "110": (D(1), D(1), D(0)),
    "111": (D(1), D(1), D(1)),
    "1half1quarter": (D(1), D(".5"), D(".25")),
}
PRINTED = D("6.14726")


def g(a, b, c, d):
    return (
        D(7) * a**3 / D(4)
        - D(3) * a**7 / D(4)
        - D(21) * a**3 * (b**4 + c**4 + d**4) / D(4)
        + D(63) * a * b**2 * c**2 * d**2 / D(2)
    )


def step(v):
    a, b, c, d = v
    return g(a, b, c, d), g(b, c, d, a), -g(c, d, a, b), g(d, a, b, c)


def constants():
    xc = ((D(57).sqrt() - 3) / 6).sqrt()
    k = 7 * (1 - xc**2)
    return xc, k, 63 * xc**3 / (4 * k), -63 * xc / (2 * k)


def patterns(direction):
    # Signed permutations of the three bounded components, deduplicated.
    out = set()
    for p in set(itertools.permutations(direction)):
        for signs in itertools.product((-1, 1), repeat=3):
            out.add(tuple(x * s for x, s in zip(p, signs)))
    return sorted(out)


def boundary(xc, e, direction, depth=5):
    def margin(C):
        row = (xc + C * e**4, *[e * x for x in direction])
        for _ in range(depth):
            row = step(row)
        return row[0] - xc

    lo, hi = D(-20), D(20)
    if margin(lo) * margin(hi) >= 0:
        raise ArithmeticError("boundary not bracketed")
    for _ in range(180):
        mid = (lo + hi) / 2
        if margin(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def coefficient_formula(xc, k, v):
    b, c, d = v
    return D(21) * xc**3 * (b**4 + c**4 + d**4) / (4 * k)


def calculate():
    with localcontext() as ctx:
        ctx.prec = 90
        xc, k, base, c6 = constants()
        rows = []
        for name, direction in DIRECTIONS.items():
            unique = patterns(direction)
            for v in unique:
                f = coefficient_formula(xc, k, v)
                for e in EPS:
                    value = boundary(xc, e, v)
                    # Sign/permutation symmetry must preserve the boundary.
                    rows.append(
                        dict(
                            direction=name,
                            components=";".join(map(str, v)),
                            epsilon=str(e),
                            coefficient=str(value),
                            analytic_fourth=str(f),
                            difference=str(value - f),
                            printed_symmetric=str(PRINTED) if name == "111" else "",
                            printed_difference=str(value - PRINTED)
                            if name == "111"
                            else "",
                            analytic_sixth=str(c6 * (v[0] * v[1] * v[2]) ** 2),
                            sixth_order_diagnostic=str((value - f) / e**2),
                            sixth_residual=str(
                                (value - f) / e**2 - c6 * (v[0] * v[1] * v[2]) ** 2
                            ),
                        )
                    )
        grouped = {n: [r for r in rows if r["direction"] == n] for n in DIRECTIONS}
        symmetry = True
        for rs in grouped.values():
            for e in EPS:
                vals = [D(r["coefficient"]) for r in rs if D(r["epsilon"]) == e]
                symmetry &= max(vals) - min(vals) < D("1e-65")
        if not symmetry:
            raise ArithmeticError("sign/permutation symmetry failed")
        return dict(
            paper_reproduced=False,
            model="mathematical four-component row map; not a physical channel",
            xc=str(xc),
            k=str(k),
            printed_coefficient=str(PRINTED),
            analytic_equal_component=str(base),
            analytic_sixth_equal_component=str(c6),
            sixth_order_note="direction-dependent diagnostic; product term first contributes at order epsilon^6 in g",
            directions={
                n: {
                    "direction": list(map(str, v)),
                    "signed_permutation_count": len(patterns(v)),
                    "analytic_coefficient": str(coefficient_formula(xc, k, v)),
                    "rows": [
                        r
                        for r in grouped[n]
                        if tuple(map(D, r["components"].split(";"))) == v
                    ],
                }
                for n, v in DIRECTIONS.items()
            },
            comparisons=rows,
            symmetry_pass=bool(symmetry),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    dest = p.parse_args().output
    result = calculate()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2) + "\n")
    with dest.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=result["comparisons"][0], lineterminator="\n")
        w.writeheader()
        w.writerows(result["comparisons"])
