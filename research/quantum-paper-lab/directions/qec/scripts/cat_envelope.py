#!/usr/bin/env python3
"""Read the fixed CAT figure-8 archive and compare its positive-rate envelope."""

import argparse
import csv
import importlib.util
from itertools import combinations, pairwise, groupby
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ARCHIVE = HERE / "results/cat-capacity-20261214"
METHODS = tuple(f"cat_{n}" for n in range(1, 8))
HALF_WIDTH = 2.0


def load_model():
    spec = importlib.util.spec_from_file_location(
        "cat_capacity", HERE / "scripts/cat_capacity.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_csv(name):
    with (ARCHIVE / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def ps_coordinates(fidelity, rate):
    return (
        572 + (fidelity - 0.8095) * 1461 / 0.0055,
        601 + (-1 - math.log10(rate)) * 1744 / 5,
    )


def model_rate(model, method, fidelity):
    return model.single_rate(int(method.split("_")[1]), fidelity)


def winner(model, fidelity):
    rate, method = max(
        (model_rate(model, method, fidelity), method) for method in METHODS
    )
    return (rate, method) if rate > 0 else (0.0, None)


def refine_switch(model, left, right, method_left, method_right):
    def difference(f):
        return model_rate(model, method_left, f) - model_rate(model, method_right, f)

    a, b = left, right
    fa, fb = difference(a), difference(b)
    if fa == 0:
        return a
    if fb == 0:
        return b
    if fa * fb > 0:
        raise ValueError("switch bracket does not straddle an intersection")
    for _ in range(48):
        mid = (a + b) / 2
        fm = difference(mid)
        if fa * fm <= 0:
            b, fb = mid, fm
        else:
            a, fa = mid, fm
    return (a + b) / 2


def extract_switches(model, figures):
    fidelities = sorted({float(row["paper_f"]) for row in figures})
    lo, hi = fidelities[0], fidelities[-1]
    samples = [lo + (hi - lo) * i / 1200 for i in range(1201)]
    labels = [winner(model, f)[1] for f in samples]
    transitions = []
    for i in range(1, len(samples)):
        before, after = labels[i - 1], labels[i]
        if before is None or after is None or before == after:
            continue
        root = refine_switch(model, samples[i - 1], samples[i], before, after)
        transitions.append(
            {
                "from": before,
                "to": after,
                "model_fidelity": root,
                "model_rate": model_rate(model, before, root),
            }
        )
    return transitions


def point_distance(point, path):
    """Shortest Euclidean distance to the whole printed line, including verticals."""
    x, y = point
    best = math.inf
    for (a, b), (c, d) in pairwise(path):
        dx, dy = c - a, d - b
        norm = dx * dx + dy * dy
        t = min(1, max(0, ((x - a) * dx + (y - b) * dy) / norm)) if norm else 0
        best = min(best, math.hypot(x - a - t * dx, y - b - t * dy))
    return best


def observed_envelope(paths):
    """Find changes of the top solid path using PS coordinates alone."""
    grid = sorted({x for path in paths.values() for x, y in path})
    changes = []
    winner_name = None
    for lo, hi in pairwise(grid):
        # No vertex inside the slab. Each active curve is a single line.
        lines = {}
        for name, path in paths.items():
            for (a, b), (c, d) in pairwise(path):
                if c < a:
                    raise ValueError("nonmonotone printed path")
                if a <= lo < hi <= c:
                    slope = (d - b) / (c - a)
                    lines[name] = (b + (lo - a) * slope, slope)
        cuts = {lo, hi}
        for (u, m), (v, n) in combinations(lines.values(), 2):
            if m != n:
                x = lo + (v - u) / (m - n)
                if lo < x < hi:
                    cuts.add(x)
        for a, b in pairwise(sorted(cuts)):
            if not lines:
                winner_name = None
                continue
            mid = (a + b) / 2
            top = min(lines, key=lambda k: lines[k][0] + lines[k][1] * (mid - lo))
            if winner_name and winner_name != top:
                if (
                    winner_name not in lines
                    or abs(
                        lines[winner_name][0]
                        - lines[top][0]
                        + (lines[winner_name][1] - lines[top][1]) * (a - lo)
                    )
                    > 1e-8
                ):
                    raise ValueError(
                        "path boundary cannot be interpreted as a crossing"
                    )
                changes.append((winner_name, top, a))
            winner_name = top
    return changes


def dash_margin(vertices, paths, switches):
    """Min vertical separation from the top solid; never join different dashes."""

    def gap(x, y):
        heights = []
        for path in paths.values():
            for (a, b), (c, d) in pairwise(path):
                if a <= x <= c:
                    heights.append(
                        min(b, d) if a == c else b + (d - b) * (x - a) / (c - a)
                    )
        return y - min(heights)

    cuts = {x for path in paths.values() for x, y in path} | {x for a, b, x in switches}
    margins = []
    singletons = 0
    for k in METHODS[1::2]:
        sub = [r for r in vertices if r["method"] == k]
        for line, group in groupby(sub, key=lambda r: r["line"]):
            points = sorted((float(r["x"]), float(r["y"])) for r in group)
            margins.extend(gap(x, y) for x, y in points)
            if len(points) == 1:
                singletons += 1
                continue
            (a, b), (c, d) = points
            margins.extend(
                gap(x, b + (d - b) * (x - a) / (c - a))
                for x in sorted(cuts)
                if a < x < c
            )
    return {"min_vertical_gap_ps": min(margins), "unpaired_endpoints": singletons}


def compare_switches(model, figures, vertices):
    paths = {
        k: [(float(r["x"]), float(r["y"])) for r in vertices if r["method"] == k]
        for k in METHODS[::2]
    }
    observed = observed_envelope(paths)
    switches = extract_switches(model, figures)
    if [(a, b) for a, b, x in observed] != [(s["from"], s["to"]) for s in switches]:
        raise ValueError("model and solid paths have different sequences")
    for switch, (a, b, x) in zip(switches, observed, strict=True):
        f = 0.8095 + (x - 572) * 0.0055 / 1461
        point = ps_coordinates(switch["model_fidelity"], switch["model_rate"])
        distances = [point_distance(point, paths[k]) for k in (a, b)]
        switch.update(
            printed_x_ps=x,
            printed_fidelity=f,
            delta_fidelity=switch["model_fidelity"] - f,
            distance_from_ps=distances[0],
            distance_to_ps=distances[1],
            within_both_strokes=max(distances) <= HALF_WIDTH,
        )
    return switches, dash_margin(vertices, paths, observed)


def run(output):
    model = load_model()
    figures = [
        r
        for r in read_csv("figures.csv")
        if r["figure"] == "8" and r["method"] in METHODS
    ]
    vertices = [
        r
        for r in read_csv("vertices.csv")
        if r["figure"] == "8" and r["method"] in METHODS
    ]
    if len(figures) != 1259 or [(r["method"], r["line"]) for r in figures] != [
        (r["method"], r["line"]) for r in vertices
    ]:
        raise ValueError("incomplete or reordered figure-8 archive")
    for r in figures:
        if float(r["tolerance_ps"]) != HALF_WIDTH or (
            float(r["distance_ps"]) <= HALF_WIDTH
        ) != (r["passed"] == "True"):
            raise ValueError("inconsistent archived projection")
    (note,) = [
        r
        for r in read_csv("comparison.csv")
        if r["method"] == "cat_3x5" and r["metric"] == "critical_fidelity"
    ]
    (reference,) = [r for r in read_csv("reference.csv") if r["method"] == "cat_3x5"]
    if note["paper"] != reference["paper"]:
        raise ValueError("note 36 reference changed")
    direct_pass = sum(r["passed"] == "True" for r in figures)
    switches, dashes = compare_switches(model, figures, vertices)
    metrics = {
        "paper": "DiVincenzo, Shor, Smolin, quant-ph/9706061v3, Fig. 8",
        "model": "independent depolarizing Pauli channel; cat_1..cat_7; all syndromes retained",
        "metric": "positive coherent-information rate lower bound per physical channel use",
        "selection": "pointwise maximum positive rate among the seven plotted finite cat-code curves",
        "figure_8_direct_decision_preserved": {
            "passed": direct_pass,
            "total": 1259,
            "half_width_ps": HALF_WIDTH,
        },
        "paper_readable_points_total": len(figures),
        "switches": switches,
        "dashed_paths": dashes,
        "note_36_disagreement": {
            "method": "cat_3x5",
            "paper": float(note["paper"]),
            "calculated": float(note["calculated"]),
            "delta": float(note["calculated"]) - float(note["paper"]),
            "source": note["source"],
            "status": "separate unresolved discrepancy",
        },
        "plot_calibration": "F=0.8095+(x-572)*0.0055/1461; log10(R)=-1-(y-601)*5/1744",
        "uncertainty": "The printed centerline crossings depend on quantized PS vertices and finite widths. They are not tabulated roots.",
        "vertices_count": len(vertices),
        "printed_envelope": "Piecewise-linear paths for 1,3,5,7 only. No interpolation across gaps in 2,4,6.",
        "training_steps": 0,
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    csv_path = output.with_name("comparison.csv")
    summary_rows = []
    for method in METHODS:
        points = [r for r in figures if r["method"] == method]
        summary_rows.append(
            {
                "row_type": "curve_summary",
                "method": method,
                "readable_points": len(points),
                "within_half_width": sum(r["passed"] == "True" for r in points),
                "fidelity_min": min(float(r["paper_f"]) for r in points),
                "fidelity_max": max(float(r["paper_f"]) for r in points),
            }
        )
    summary_rows.extend({"row_type": "switch", **switch} for switch in switches)
    fields = list(dict.fromkeys(k for row in summary_rows for k in row))
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary_rows)
    return metrics, csv_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    metrics, csv_path = run(args.output)
    print(
        json.dumps(
            {
                "switches": metrics["switches"],
                "figure_8_direct_decision_preserved": metrics[
                    "figure_8_direct_decision_preserved"
                ],
                "comparison_csv": str(csv_path),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
