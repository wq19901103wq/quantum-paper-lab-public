"""Compare full first-quadrant disk-cap boundaries for Fern's CSS map."""

import argparse
import csv
import json
import math
from decimal import Decimal, localcontext
from pathlib import Path

if __package__:
    from .fern_css import PAPER_URL
    from .fern_interval import ROOT_LO, ROOT_HI
else:
    from fern_css import PAPER_URL
    from fern_interval import ROOT_LO, ROOT_HI

XC = float((ROOT_LO + ROOT_HI) / 2)
with localcontext() as _ctx:
    _ctx.prec = 70
    XCD = ((Decimal(57).sqrt() - 3) / 6).sqrt()
DEPTHS = (1, 2, 3, 4, 120)
GRID_SEGMENTS = 1000
BISECTION_STEPS = 60
A_TOL = 2e-14
PRINT_TOL = 5e-7


def closed_form_a(b):
    """Largest a from the paper's n=1 inequality, clipped to the disk."""
    disk = math.sqrt(max(0.0, 1.0 - b * b))
    if b == 0:
        return disk
    rhs = 1.0 / 3.0 - b**4 / 7.0 - 4.0 * XC / (21.0 * b**3)
    return min(disk, rhs**0.25) if rhs >= 0 else 0.0


def _iter_b_decimal(a, b, depth):
    def dg(x, y):
        return x**3 * (7 - 3 * x**4 - 21 * y**4) / 4

    for _ in range(depth):
        a, b = dg(a, b), dg(b, a)
    return b


def iter_b(a, b, depth):
    with localcontext() as ctx:
        ctx.prec = 70
        return float(_iter_b_decimal(Decimal(str(a)), Decimal(str(b)), depth))


def critical_circle_b(depth=120):
    """High-precision b on the unit circle where b_depth equals x_c."""
    with localcontext() as ctx:
        ctx.prec = 70
        lo, hi = Decimal("0.9"), Decimal("0.95")
        for _ in range(220):
            b = (lo + hi) / 2
            a = (1 - b * b).sqrt()
            if _iter_b_decimal(a, b, depth) >= XCD:
                hi = b
            else:
                lo = b
        return (lo + hi) / 2


def boundary_a(b, depth):
    with localcontext() as ctx:
        ctx.prec = 70
        bd = Decimal(str(b))
        disk_d = max(Decimal(0), 1 - bd * bd).sqrt()
        disk = float(disk_d)
    # The analytic axis root is the exact endpoint; floating iteration can
    # drift by a few ulps around its unstable fixed point.
    if bd == XCD or abs(float(bd) - XC) < 2e-16:
        return 0.0
    xc_d = XCD
    with localcontext() as ctx:
        ctx.prec = 70
        if _iter_b_decimal(Decimal(0), bd, depth) < xc_d:
            return None
        if _iter_b_decimal(disk_d, bd, depth) >= xc_d:
            return disk
        lo, hi = Decimal(0), disk_d
        for _ in range(BISECTION_STEPS):
            mid = (lo + hi) / 2
            if _iter_b_decimal(mid, bd, depth) >= xc_d:
                lo = mid
            else:
                hi = mid
            if hi - lo <= Decimal(str(A_TOL)) * Decimal("1e-5"):
                break
        return float((lo + hi) / 2)


def trapz(xs, ys):
    return sum(
        (xs[i + 1] - xs[i]) * (ys[i] + ys[i + 1]) / 2 for i in range(len(xs) - 1)
    )


def solve():
    bc_decimal = critical_circle_b(120)
    BC = float(bc_decimal)
    with localcontext() as ctx:
        ctx.prec = 70
        bds = [
            XCD + (bc_decimal - XCD) * i / GRID_SEGMENTS
            for i in range(GRID_SEGMENTS + 1)
        ]
    xs = [float(b) for b in bds]
    boundaries = {n: [boundary_a(b, n) for b in bds] for n in DEPTHS}
    missing = [
        (n, i, xs[i])
        for n, values in boundaries.items()
        for i, value in enumerate(values)
        if value is None
    ]
    if missing:
        raise ArithmeticError(f"grid contains b with no feasible a=0: {missing[:3]}")
    closed = [closed_form_a(b) for b in xs]
    residuals = [abs(closed[i] - boundaries[1][i]) for i in range(len(xs))]
    deep = boundaries[120]
    comparisons = {}
    for n in (1, 2, 3, 4):
        widths = [boundaries[n][i] - deep[i] for i in range(len(xs))]
        comparisons[str(n)] = {
            "max_abs_width_difference": max(map(abs, widths)),
            "max_width_difference_at_b": xs[
                max(range(len(xs)), key=lambda i: abs(widths[i]))
            ],
            "quadrant_area_difference": trapz(xs, widths),
            "absolute_quadrant_area_difference": abs(trapz(xs, widths)),
            "all_grid_widths_at_least_deep": all(w >= -1e-12 for w in widths),
        }
    side_delta = 1e-7
    sides = []
    for n in DEPTHS:
        for b in (XCD, bc_decimal):
            b_float = float(b)
            at = boundary_a(b, n)
            disk = math.sqrt(max(0.0, 1 - b_float * b_float))
            with localcontext() as ctx:
                ctx.prec = 70
                disk_d = (1 - b * b).sqrt()
                ad = disk_d if abs(at - disk) <= 1e-14 else Decimal(str(at))
                boundary_residual = (
                    0.0
                    if b == XCD and at == 0.0
                    else float(_iter_b_decimal(ad, b, n) - XCD)
                )
                probes = []
                for sign in (-1, 1):
                    probe_a = min(
                        disk_d,
                        max(Decimal(0), ad + Decimal(sign) * Decimal(str(side_delta))),
                    )
                    delta_b = _iter_b_decimal(probe_a, b, n) - XCD
                    probes.append(
                        {
                            "a": float(probe_a),
                            "b_n_minus_xc": float(delta_b),
                            "inside_threshold": delta_b >= 0,
                        }
                    )
            disk_limited = abs(at - disk) <= 1e-14
            sides.append(
                {
                    "n": n,
                    "b": b_float,
                    "disk_a_max": disk,
                    "a_boundary": at,
                    "boundary_residual": boundary_residual,
                    "boundary_kind": "unit_disk_edge"
                    if disk_limited
                    else "threshold_b_n_equals_xc",
                    "threshold_residual_applicable": not disk_limited,
                    "probes": probes,
                }
            )
    # On-grid monotonicity is a numerical diagnostic for the a-threshold structure.
    monotone = True
    probe_count = 65
    with localcontext() as ctx:
        ctx.prec = 70
        for b in bds[::10]:
            disk = (1 - b * b).sqrt()
            for n in DEPTHS:
                flags = [
                    _iter_b_decimal(disk * j / (probe_count - 1), b, n) >= XCD
                    for j in range(probe_count)
                ]
                monotone = monotone and all(
                    not flags[j] or flags[j - 1] for j in range(1, probe_count)
                )
    return (
        {
            "paper": {
                "citation": "Fern et al., Generalized Performance of Concatenated Quantum Codes: A Dynamical Systems Approach",
                "version": "arXiv:quant-ph/0409084v2",
                "url": PAPER_URL + "#page=10",
                "locator": "p. 10, Sec. VI.A.1, right column",
                "printed_xc": 0.870807,
                "printed_bc": 0.927334,
                "printed_theta_rad": 0.383572,
                "printed_region": "b_n >= x_c; n=1: a^4 <= 1/3-b^4/7-4*x_c/(21*b^3)",
            },
            "model": {
                "map": "h(a,b)=(g(a,b),g(b,a))",
                "g": "a^3*(7-3*a^4-21*b^4)/4",
                "domain": "a^2+b^2<=1, a>=0, b>=0",
                "xc": XC,
                "bc": BC,
                "bc_source": "high-precision bisection of b_120=x_c on the unit circle",
                "parameter_meaning": "two coordinates of one row in the Pauli transfer representation; disk is mathematical domain only",
            },
            "protocol": {
                "grid_segments": GRID_SEGMENTS,
                "grid_points": len(xs),
                "b_range": [XC, BC],
                "levels": list(DEPTHS),
                "deep_reference_level": 120,
                "bisection_steps_max": BISECTION_STEPS,
                "a_tolerance": A_TOL,
                "paper_print_tolerance": PRINT_TOL,
                "training": False,
                "sampling": False,
                "selection": "all fixed grid points; no result-based filtering",
            },
            "metrics": {
                "meaning": "maximum absolute boundary-width difference and trapezoidal quadrant-area difference from n=120; supplemental, not paper-printed metrics",
                "by_level": comparisons,
                "n1_closed_form_max_abs_residual": max(residuals),
                "n1_closed_form_tolerance": 1e-12,
                "n1_closed_form_passed": max(residuals) <= 1e-12,
                "quadrant_area_unit": "coordinate area in (a,b); no factor of two for negative a",
            },
            "endpoint_and_boundary_checks": {
                "threshold_side_delta_a": side_delta,
                "rows": sides,
                "all_unsaturated_threshold_residuals_within_2e-9": all(
                    not r["threshold_residual_applicable"]
                    or abs(r["boundary_residual"]) < 2e-9
                    for r in sides
                ),
            },
            "connectedness_diagnostic": {
                "a_threshold_monotone_on_65_point_spot_grids": monotone,
                "interpretation": "numerical grid observation, not a continuous-domain proof",
            },
            "original_printed_values": {
                "xc": {
                    "paper": 0.870807,
                    "actual": XC,
                    "difference": XC - 0.870807,
                    "tolerance": PRINT_TOL,
                },
                "bc": {
                    "paper": 0.927334,
                    "actual": BC,
                    "difference": BC - 0.927334,
                    "tolerance": PRINT_TOL,
                },
                "theta_rad": {
                    "paper": 0.383572,
                    "actual": math.acos(BC),
                    "difference": math.acos(BC) - 0.383572,
                    "tolerance": PRINT_TOL,
                },
            },
            "limitations": [
                "Finite grid and finite-depth comparison do not prove exact region convergence or connectedness.",
                "120 levels are a local numerical reference, not an infinite-depth analytic solution.",
                "The mathematical disk is not by itself the physical channel-realizability set.",
                "No whole-paper reproduction claim is made.",
            ],
        },
        xs,
        boundaries,
    )


def run(output):
    result, xs, boundaries = solve()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "b",
                "disk_a_max",
                "a_max_n1",
                "a_max_n2",
                "a_max_n3",
                "a_max_n4",
                "a_max_n120",
            ]
        )
        for i, b in enumerate(xs):
            disk = math.sqrt(max(0.0, 1 - b * b))
            writer.writerow(
                [format(b, ".17g"), format(disk, ".17g")]
                + [format(boundaries[n][i], ".17g") for n in DEPTHS]
            )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
