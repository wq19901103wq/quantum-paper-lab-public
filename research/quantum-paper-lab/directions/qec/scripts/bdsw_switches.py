#!/usr/bin/env python3
"""Continuous-F optimal DR/DM hashing switch boundaries for BDSW Figs. 7–9."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/bdsw-hashing-20261214"
MAX_ROUNDS = 64
ROOT_TOL = 1e-10
CHECK_TOL = 2e-13


def entropy(p):
    return -sum(x * math.log2(x) for x in p if x > 0.0)


def werner(f):
    q = (1.0 - f) / 3.0
    return (f, q, q, q)


def step(p, method):
    a, b, c, d = p
    accepted = (a + d) ** 2 + (b + c) ** 2
    out = (
        (a * a + d * d) / accepted,
        2 * b * c / accepted,
        (b * b + c * c) / accepted,
        2 * a * d / accepted,
    )
    if method == "DR":
        q = (1.0 - out[0]) / 3.0
        out = (out[0], q, q, q)
    elif method == "DM":
        out = (out[0], out[3], out[2], out[1])
    else:
        raise ValueError(method)
    return accepted, out


def yields(f, method):
    p, survival, out = werner(f), 1.0, []
    for m in range(MAX_ROUNDS + 1):
        out.append(survival * max(0.0, 1.0 - entropy(p)))
        if m < MAX_ROUNDS:
            accepted, p = step(p, method)
            survival *= accepted / 2.0
    return out


def argmax_earliest(values):
    best = max(values)
    if best <= 2 ** (-MAX_ROUNDS - 1):
        raise ArithmeticError("remaining survival could exceed optimum")
    return values.index(best), best


def local_stop(values):
    for m in range(len(values) - 1):
        if values[m] > values[m + 1]:
            return m
    return len(values) - 1


def bisect_cross(method, left_round, right_round, lo, hi):
    def diff(x):
        y = yields(x, method)
        return y[left_round] - y[right_round]

    flo = diff(lo)
    if flo * diff(hi) > 0:
        raise ValueError("unbracketed crossing")
    for _ in range(100):
        mid = (lo + hi) / 2.0
        fm = diff(mid)
        if hi - lo <= ROOT_TOL:
            break
        if (flo <= 0) == (fm <= 0):
            lo, flo = mid, fm
        else:
            hi = mid
    root = (lo + hi) / 2.0
    return root, diff(root)


def boundaries(method, scan_points=30000):
    # Dense numerical scan finds changes in the upper-envelope round count;
    # each candidate boundary is then refined by bisection of those two rates.
    fs = [0.51 + 0.49 * i / scan_points for i in range(scan_points + 1)]
    winners = [argmax_earliest(yields(f, method))[0] for f in fs]
    out = []
    for i in range(1, len(fs)):
        if winners[i] == winners[i - 1]:
            continue
        left, right = winners[i - 1], winners[i]
        root, residual = bisect_cross(method, left, right, fs[i - 1], fs[i])
        y = yields(root, method)
        # Confirm the crossing changes the global winner immediately around it.
        eps = min(
            1e-7,
            (root - 0.51) / 2 if root > 0.51 else 1e-12,
            (1 - root) / 2 if root < 1 else 1e-12,
        )
        before = (
            argmax_earliest(yields(root - eps, method))[0]
            if root - eps >= 0.51
            else left
        )
        after = (
            argmax_earliest(yields(root + eps, method))[0] if root + eps <= 1 else right
        )
        if (left, right) != (before, after) or (left, right) != (
            local_stop(yields(root - eps, method)),
            local_stop(yields(root + eps, method)),
        ):
            raise ArithmeticError("boundary check failed")
        out.append(
            {
                "f_boundary": root,
                "rounds_left": left,
                "rounds_right": right,
                "net_rate": (y[left] + y[right]) / 2,
                "rate_crossing_residual": residual,
                "local_global_rounds_before": before,
                "local_global_rounds_after": after,
                "scan_bracket": [fs[i - 1], fs[i]],
            }
        )
    return out


def scan_diagnostics(method, scan_points=30000):
    winners, local = [], []
    for i in range(scan_points + 1):
        f = 0.51 + 0.49 * i / scan_points
        values = yields(f, method)
        winners.append(argmax_earliest(values)[0])
        local.append(local_stop(values))
    jumps = [abs(b - a) for a, b in zip(winners, winners[1:])]
    return {
        "points": scan_points + 1,
        "F_start_global_round": winners[0],
        "F_end_global_round": winners[-1],
        "local_global_round_mismatches": sum(a != b for a, b in zip(winners, local)),
        "largest_adjacent_round_change": max(jumps, default=0),
        "round_change_count": sum(a != b for a, b in zip(winners, winners[1:])),
    }


def old_grid():
    rows = []
    with (ARCHIVE / "comparison.csv").open(newline="") as stream:
        old = list(csv.DictReader(stream))
    if len(old) != 50:
        raise ValueError("old sample count")
    for i, row in enumerate(old):
        f = float(row["F"])
        if abs(f - (0.51 + 0.01 * i)) > 1e-13:
            raise ValueError("old F")
        for method in ("DR", "DM"):
            vals = yields(f, method)
            chosen, rate = argmax_earliest(vals)
            local = local_stop(vals)
            mode = "standard" if method == "DR" else "full"
            delta = rate - float(row[mode + "_yield"])
            if chosen != local or chosen != int(row[mode + "_rounds"]):
                raise ValueError("archived round or yield differs")
            rows.append(
                {
                    "archive_rate_difference": delta,
                    "within_archived_tolerance": abs(delta) <= CHECK_TOL,
                    "same_12_digits": format(rate, ".12g")
                    == format(float(row[mode + "_yield"]), ".12g"),
                    "f": f,
                    "method": method,
                    "rounds": chosen,
                    "net_rate": rate,
                    "local_rounds": local,
                    "local_minus_global_rate": vals[local] - rate,
                }
            )
    return rows


def figure_rows():
    # EPS coordinates and scales are those recorded in the archived protocol.
    maps = {
        7: (601, 1951, 0.0, 1.0, "linear"),
        8: (379, 2093, 0.5, 1.0, "linear"),
        9: (978, 2087, 0.60, 1.0, "log"),
    }
    ymaps = {
        7: (1843, 764, 0.0, 1.0, "linear"),
        8: (1910, 817, 0.0, 1.0, "linear"),
        9: (1721, 477, -5.0, 0.0, "log"),
    }
    rows = []
    with (ARCHIVE / "reference.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            fig, label = int(row["figure"]), row["curve"]
            if label not in ("DR", "DM"):
                continue
            x, yp = int(row["x"]), int(row["y"])
            if (fig == 9 and (x < 978 or yp > 1721)) or (fig == 8 and yp > 1910):
                continue
            x0, x1, f0, f1, kind = maps[fig]
            t = (x - x0) / (x1 - x0)
            fidelity = f0 + (f1 - f0) * t if kind == "linear" else 0.5 + 0.1 * 5**t
            y0, y1, v0, v1, _ = ymaps[fig]
            yval = v0 + (y0 - yp) / (y0 - y1) * (v1 - v0)
            fidelity = round(fidelity, 2)
            dx = (
                978 + 1109 * math.log(10 * (fidelity - 0.5), 5)
                if fig == 9
                else 379 + 3428 * (fidelity - 0.5)
            ) - x
            _, rate = argmax_earliest(yields(fidelity, label))
            computed = math.log10(rate) if fig == 9 and rate > 0 else rate
            dy = (computed - yval) * (248.8 if fig == 9 else 1093)
            tol = 6 if fig == 9 else 4
            rows.append(
                {
                    "dx": dx,
                    "dy": dy,
                    "within": max(abs(dx), abs(dy)) <= tol,
                    "figure": fig,
                    "curve": label,
                    "eps_x": x,
                    "eps_y": yp,
                    "inferred_f": fidelity,
                    "figure_rate_reading": yval,
                    "computed_net_rate": rate,
                    "computed_figure_coordinate": computed,
                    "figure_coordinate_delta": computed - yval,
                    "note": "inferred from archived EPS; switch F is not labeled in paper",
                }
            )
    return rows


def run(output):
    result = {
        "paper": "quant-ph/9604024v2",
        "scope": "Figs. 7-9 recurrence stopping only",
        "method": {
            m: "DR=twirl each round; DM=full Bell probabilities with fixed Bx swap"
            for m in ("DR", "DM")
        },
        "settings": {
            "F_interval": [0.51, 1.0],
            "max_rounds": MAX_ROUNDS,
            "root_bracket_width": ROOT_TOL,
            "scan_points_for_boundary_candidates": 30000,
            "scan_is_proof": False,
            "net_rate": "product_i(P_i/2) * max(0,1-H(p_m))",
        },
        "continuous_boundaries": {m: boundaries(m) for m in ("DR", "DM")},
        "dense_scan_diagnostics": {m: scan_diagnostics(m) for m in ("DR", "DM")},
        "old_50_point_grid": old_grid(),
        "archived_figure_vertices": figure_rows(),
        "scope_note": "Switch abscissae are inferred from recurrence yields, not explicitly reported by the paper.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "record",
                "figure",
                "method",
                "F",
                "rounds_left",
                "rounds_right",
                "rounds",
                "net_rate",
                "reference_rate",
                "delta",
                "note",
            ]
        )
        for method, items in result["continuous_boundaries"].items():
            for b in items:
                w.writerow(
                    [
                        "boundary",
                        "",
                        method,
                        f"{b['f_boundary']:.12f}",
                        b["rounds_left"],
                        b["rounds_right"],
                        "",
                        f"{b['net_rate']:.15g}",
                        "",
                        "",
                        "inferred numerical root",
                    ]
                )
        for row in result["old_50_point_grid"]:
            w.writerow(
                [
                    "old_grid",
                    "",
                    row["method"],
                    f"{row['f']:.2f}",
                    "",
                    "",
                    row["rounds"],
                    f"{row['net_rate']:.15g}",
                    "",
                    "",
                    f"local rounds {row['local_rounds']}; local-global rate delta {row['local_minus_global_rate']:.3g}",
                ]
            )
        for row in result["archived_figure_vertices"]:
            w.writerow(
                [
                    "figure_vertex",
                    row["figure"],
                    row["curve"],
                    f"{row['inferred_f']:.12f}",
                    "",
                    "",
                    "",
                    f"{row['computed_figure_coordinate']:.15g}",
                    f"{row['figure_rate_reading']:.15g}",
                    f"{row['figure_coordinate_delta']:.6g}",
                    row["note"],
                ]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
