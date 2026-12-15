"""Rigorous fixed-ten-round DEJMPS/Bennett bound over Bell-diagonal A>=1/2."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG2 = ROOT / "results/dejmps-20261214/figure2.csv"
TOL = 1.0 / 147.0
MICRO = 10**6
GRID_M = 33
EDGE_M = 200
A_COUNT = 101


def dejmps(A, B, C, D, rounds=10):
    a, b, c, d = A, B, C, D
    yield_ = 1.0
    for _ in range(rounds):
        s = (a + b) ** 2 + (c + d) ** 2
        yield_ *= s / 2.0
        a, b, c, d = (
            (a * a + b * b) / s,
            2 * c * d / s,
            (c * c + d * d) / s,
            2 * a * b / s,
        )
    return yield_, (a, b, c, d)


def bennett(A, rounds=10):
    f = A
    yield_ = 1.0
    for _ in range(rounds):
        r = (1.0 - f) / 3.0
        p = (f + r) ** 2 + 4.0 * r * r
        yield_ *= p / 2.0
        f = (f * f + r * r) / p
    return yield_, f


def ratio(A, B, C, D):
    return dejmps(A, B, C, D)[0] / bennett(A)[0]


def ceil6(num, den):
    return ((num * MICRO + den - 1) // den) / MICRO


def global_bound():
    n = 9**10
    # First-round-only coarse bound (9/5)^10; two-round bound (1/2)(9/5)^10.
    return {
        "ratio": ceil6(n, 2 * 5**10),
        "exact": "9^10/(2*5^10)",
        "single_round_ratio": ceil6(n, 5**10),
        "strictly_below_1000": ceil6(n, 2 * 5**10) < 1000,
    }


def _point(p):
    return [round(v, 12) for v in p]


def _upd(hi, lo, value, point):
    if value > hi[0]:
        hi[:] = [value, list(point)]
    if value < lo[0]:
        lo[:] = [value, list(point)]


def scan_grid():
    hi = [-math.inf, None]
    lo = [math.inf, None]
    ihi = [-math.inf, None]
    blo = [math.inf, None]
    points = interior = boundary = werner = 0
    for ia in range(A_COUNT):
        A = (100 + ia) / 200.0
        r = 1.0 - A
        for i in range(GRID_M + 1):
            B = r * i / GRID_M
            for j in range(GRID_M + 1 - i):
                k = GRID_M - i - j
                C = r * j / GRID_M
                D = r * k / GRID_M
                val = ratio(A, B, C, D)
                p = (A, B, C, D)
                points += 1
                if A == 1 or i == j == k:
                    werner += 1
                _upd(hi, lo, val, p)
                if A < 1 and i and j and k:
                    interior += 1
                    if val > ihi[0]:
                        ihi = [val, list(p)]
                else:
                    boundary += 1
                    if val < blo[0]:
                        blo = [val, list(p)]
    return {
        "A_grid": {"min": 0.5, "max": 1.0, "step": 0.005, "count": A_COUNT},
        "simplex_resolution": GRID_M,
        "points": points,
        "werner_points": werner,
        # All allocations at A=1 collapse to the same pure state.
        "distinct_states": points - (GRID_M + 1) * (GRID_M + 2) // 2 + 1,
        "distinct_werner_states": A_COUNT,
        "non_werner_points": points - werner,
        "interior_points": interior,
        "boundary_points": boundary,
        "min_ratio": round(lo[0], 12),
        "min_at": _point(lo[1]),
        "max_ratio": round(hi[0], 12),
        "max_at": _point(hi[1]),
        "interior_max_ratio": round(ihi[0], 12),
        "interior_max_at": _point(ihi[1]),
        "boundary_min_ratio": round(blo[0], 12),
        "boundary_min_at": _point(blo[1]),
    }


def scan_edges():
    hi = [-math.inf, None]
    lo = [math.inf, None]
    count = 0
    for ia in range(A_COUNT):
        A = (100 + ia) / 200.0
        r = 1.0 - A
        for i in range(EDGE_M + 1):
            t = i / EDGE_M
            u, v = r * t, r * (1.0 - t)
            for p in ((A, 0.0, u, v), (A, u, 0.0, v), (A, u, v, 0.0)):
                val = ratio(*p)
                count += 1
                _upd(hi, lo, val, p)
    return {
        "points": count,
        "min_ratio": round(lo[0], 12),
        "min_at": _point(lo[1]),
        "max_ratio": round(hi[0], 12),
        "max_at": _point(hi[1]),
    }


def refine_edge():
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    f = lambda A: ratio(A, 0.0, 0.0, 1.0 - A)
    lo, hi = 0.5, 1.0
    c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
    fc, fd = f(c), f(d)
    for _ in range(100):
        if fc < fd:
            lo, c, fc = c, d, fd
            d = lo + gr * (hi - lo)
            fd = f(d)
        else:
            hi, d, fd = d, c, fc
            c = hi - gr * (hi - lo)
            fc = f(c)
    A = (lo + hi) / 2.0
    val = f(A)
    return {
        "A": round(A, 12),
        "ratio": round(val, 12),
        "allocation": _point((A, 0.0, 0.0, 1.0 - A)),
    }


def check_figure2():
    with FIG2.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 11:
        raise ValueError("expected 11 original figure 2 points")
    out = []
    max_diff = max_old = max_ben = 0.0
    for row in rows:
        A = float(row["initial"])
        r = (1.0 - A) / 3.0
        yd, state = dejmps(A, r, r, r)
        yb, bf = bennett(A)
        sim = 1024.0 * yd
        paper = float(row["paper"])
        diff = sim - paper
        max_diff = max(max_diff, abs(diff))
        max_old = max(max_old, abs(sim - float(row["simulation"])))
        max_ben = max(
            max_ben,
            abs(yb - float(row["bennett_fraction"])),
            abs(bf - float(row["bennett_fidelity"])),
        )
        out.append(
            [
                row["initial"],
                paper,
                sim,
                diff,
                TOL,
                abs(diff) <= TOL,
                state[0],
                bf,
            ]
        )
    summary = {
        "points": len(rows),
        "max_abs_diff": round(max_diff, 15),
        "tolerance": round(TOL, 15),
        "passed": max_diff <= TOL,
        "max_abs_diff_vs_archived_simulation": round(max_old, 22),
        "max_abs_diff_vs_archived_bennett": round(max_ben, 22),
    }
    if not summary["passed"] or max_old >= 1e-12 or max_ben >= 1e-12:
        raise ArithmeticError("figure 2 check failed")
    return summary, out


def run(output):
    fig_summary, fig_rows = check_figure2()
    grid = scan_grid()
    edges = scan_edges()
    refined = refine_edge()
    upper = global_bound()
    metrics = {
        "global_upper_bound": upper,
        "grid": grid,
        "boundary": {"fine_edges": edges, "refined_C_or_D_edge_max": refined},
        "figure2": fig_summary,
        "conclusions": [
            "任意 Bell 对角分配且 A>=1/2 时，两方固定十轮的 DEJMPS/Bennett 留存倍率严格低于 1000；全域上界为 178.523362。",
            "网格最大 10.475463，边界细化最大 10.488737；改误差分配不能产生正文所说的约千倍固定十轮优势。",
            "图 2 的 11 个 Werner 点仍通过原 1/147 判据，改用非 Werner 初态只是本地扩展，不是原图。",
        ],
        "limitations": [
            "理想独立 Bell 对，固定十轮；无噪声、有限池、繁殖、硬件或窃听。",
            "严格界不是精确最大值；原文“约千倍”的精确初值和比较条件仍未确定。",
        ],
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "initial",
                "paper",
                "simulation",
                "difference",
                "tolerance",
                "passed",
                "dejmps_fidelity",
                "bennett_fidelity",
            ]
        )
        writer.writerows(fig_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
