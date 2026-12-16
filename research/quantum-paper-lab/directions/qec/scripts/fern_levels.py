"""Fern & Whaley Table II, fixed levels 0..7 including the 5 in 64 code."""

import argparse
import csv
import json
from pathlib import Path

import fern_bounds as bounds
import fern_depolarizing as depol
import fern_independent as independent
import fern_two_pauli as two
import fern_whaley as fw


PAPER_PERCENT = (
    (6.30965616, 11.00278644, 11.35460976),
    (6.34520294, 11.21042175, 11.33392680),
    (6.34750308, 11.21331544, 11.33595709),
    (6.35074316, 11.21812585, 11.33994152),
    (6.35541320, 11.22592213, 11.34718019),
    (6.36255660, 11.23929192, 11.36035645),
    (6.37084591, 11.25886132, 11.37968385),
    (6.37272029, 11.27375652, 11.39372640),
)


def archived():
    """Key by level and noise, never by closeness to the printed threshold."""
    roots = {}
    for r in bounds.read_comparison("fern-whaley"):
        if r["n"] in ("1", "5"):
            col = next(i for i, (name, _) in enumerate(fw.COLUMNS) if name == r["column"])
            roots[int(r["n"] == "5"), col] = float(r["calculated"]), "fern-whaley"
    for col, run, lengths in ((0, "fern-depolarizing", {16: 5, 32: 6, 64: 7}),
                              (2, "fern-two-pauli", {64: 7})):
        for r in bounds.read_comparison(run):
            if r["inner" if col == 0 else "n1"] != "5":
                continue
            m = int(r["outer" if col == 0 else "n2"])
            if m in lengths:
                roots[lengths[m], col] = 100 * float(r["calculated_p"]), run
    if len(roots) != 10:
        raise ValueError("incomplete archived thresholds")
    return roots


def calculate():
    old = archived()
    rows = []
    for level, targets in enumerate(PAPER_PERCENT):
        inner = 5 if level else 1
        outer = 2 ** max(level - 1, 0)
        for col, paper in enumerate(targets):
            if (level, col) in old:
                value, origin = old[level, col]
            else:
                solve = (depol.threshold, independent.threshold, two.threshold)[col]
                root = solve(outer) if col == 2 else solve(inner, outer)
                value, origin = 100 * root, "new"
            p = value / 100
            if level <= 1:
                residual = fw.average_conditional_entropy(inner, col, p) - 1
            elif col == 0:
                residual = depol.logical_conditional_entropy(inner, outer, p) - 1
            elif col == 1:
                residual = independent.logical_residual(inner, outer, p)
            else:
                residual = two.logical_residual(outer, p)
            delta = value - paper
            rows.append(dict(level=level, channel=bounds.CHANNELS[col],
                             n1=inner, n2=outer, paper_percent=paper,
                             local_percent=value, delta_pp=delta, origin=origin,
                             entropy_minus_one_bits=residual,
                             passed=abs(delta) <= bounds.THRESHOLD_TOLERANCE
                             and abs(residual) <= 2e-12))
    return dict(source="https://arxiv.org/pdf/0708.1597v3#page=4",
                scope="Table II, levels 0 to 7", tolerance_pp=bounds.THRESHOLD_TOLERANCE,
                residual_tolerance_bits=2e-12, reused=len(old), new_roots=len(rows)-len(old),
                cells_passed=sum(r["passed"] for r in rows), comparisons=rows,
                paper_reproduced=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    result = calculate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with path.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=result["comparisons"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])
    print(result["cells_passed"], "of 24")
