"""Rational certificates for a common strict-next grid, Shor & Smolin Table II."""

import argparse
import csv
from fractions import Fraction as F
from itertools import combinations
import json
from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[1] / "results/shor-smolin-20261217/comparison.csv"
)
# x = (Fidelity - 0.8100)*1e6. Each stored pair (spacing, phase) is in tenths of x.
GRIDS = (
    (496, 59),
    (600, 91),
    (506, 38),
    (1200, 91),
    (522, 139),
    (800, 491),
    (1091, 854),
    (857, 778),
    (632, 275),
)
EPS = F(1, 10**6)
BASE = F("0.81")
# Necessary inequalities on normalized position j/N, derived from the two anchors.
FORBIDDEN = {6: (F(9, 40), F(1, 4)), 9: (F(5, 16), F(1, 3)), 11: (F(14, 25), F(7, 12))}
REQUIRED = {4: (F(379, 1000), F(42, 100)), 10: (F(527, 1000), F(59, 100))}


def read():
    with SOURCE.open() as f:
        return {
            int(r["condition"][2:]): tuple(
                (F(r[k]) - BASE) * 10**6 for k in ("paper", "calculated")
            )
            for r in csv.DictReader(f)
        }


def next_point(root, h, a):
    return a + ((root - a) // h + 1) * h


def check_grid(data, grid):
    h, a = (F(v, 10) for v in grid)
    hits = []
    for k, (target, root) in data.items():
        low = next_point(root - EPS, h, a)
        high = next_point(root + EPS, h, a)
        if target - 50 <= low <= high < target + 50:
            hits.append(k)
    return hits


def exclude(data):
    # A and B must be within the windows of k=5 and k=14 and above their roots.
    a, b = F("-356.089"), F("849.018")
    A, B = data[5][0] + 50, data[14][0] + 50
    lower = lambda t: a + (b - a) * t
    upper = lambda t: A + (B - A) * t
    slack = {5: data[5][1] - EPS - a, 14: data[14][1] - EPS - b}
    hmin = data[6][0] - 50 - (data[6][1] + EPS)
    if hmin <= 0 or not a < A < b < B:
        raise ValueError("invalid anchors")
    cap = (B - a) / hmin
    for k, (l, r) in FORBIDDEN.items():
        p, x = data[k]
        # A grid point here would follow the root but precede the first allowed point.
        if upper(r) > p - 50:
            raise ValueError("forbidden edge")
        slack[k] = lower(l) - x - EPS
    for k, (l, r) in REQUIRED.items():
        p, x = data[k]
        slack[k] = min(x - EPS - upper(l), lower(r) - (p + 50))
    if min(slack.values()) <= 0:
        raise ValueError("endpoint slack")
    failures = {}
    for n in range(1, -(-cap // 1)):
        points = [F(j, n) for j in range(n + 1)]
        bad = [k for k, (l, r) in FORBIDDEN.items() if any(l <= t <= r for t in points)]
        bad += [
            k for k, (l, r) in REQUIRED.items() if not any(l < t < r for t in points)
        ]
        if not bad:
            raise ValueError(f"unresolved grid with {n} steps")
        failures[n] = bad
    return dict(
        step_min_x=str(hmin),
        strict_step_count_cap=str(cap),
        eliminated_by_row=failures,
        slack_x={k: str(v) for k, v in slack.items()},
    )


def prove(data):
    cert = exclude(data)
    grids = [
        dict(h_tenths=h, phase_tenths=a, hits=check_grid(data, (h, a)))
        for h, a in GRIDS
    ]
    groups = list(combinations(data, 6))
    missing = [t for t in groups if not any(set(t) <= set(g["hits"]) for g in grids)]
    best = max(grids, key=lambda g: len(g["hits"]))
    if missing or len(best["hits"]) != len(data) - 1:
        raise ValueError("incomplete witnesses")
    return dict(
        source="quant-ph/9604006v2 Table II",
        x="1e6*(F-0.81)",
        root_uncertainty_F="1e-12",
        certificate=cert,
        verified_six_row_subsets=len(groups),
        witnesses=grids,
        smallest_conflict=sorted(cert["slack_x"]),
        max_compatible_rows=len(best["hits"]),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    out = p.parse_args().output
    data = read()
    result = prove(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    h, a = (F(v, 10) for v in GRIDS[0])
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "k",
                "paper",
                "root",
                "root_minus_paper",
                "continuous_pass",
                "grid_F",
                "grid_minus_paper",
                "grid_pass",
            ]
        )
        for k, (p, x) in data.items():
            y = next_point(x, h, a)
            w.writerow(
                [
                    k,
                    float(p / 10**6 + BASE),
                    float(x / 10**6 + BASE),
                    float((x - p) / 10**6),
                    p - 50 <= x < p + 50,
                    float(y / 10**6 + BASE),
                    float((y - p) / 10**6),
                    p - 50 <= y < p + 50,
                ]
            )


if __name__ == "__main__":
    main()
