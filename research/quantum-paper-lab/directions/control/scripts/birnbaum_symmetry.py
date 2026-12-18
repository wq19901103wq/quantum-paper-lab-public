"""Test reflection symmetry and a common zero-centered detuning grid."""

import argparse
import csv
import json
import math
from pathlib import Path

import birnbaum_quantization as q

BASE = Path(__file__).resolve().parents[1]
REF = BASE / "results/birnbaum-zz-20261215/reference.csv"
PEAKS = BASE / "results/birnbaum-grid-20261217/peaks.csv"
STATES = BASE / "results/birnbaum-zz-20261215/states.csv"


def clipped_abs(intervals):
    out = []
    for a, b in intervals:
        lo, hi = (
            (abs(b), abs(a))
            if b < 0
            else ((0.0 if a <= 0 <= b else min(abs(a), abs(b))), max(abs(a), abs(b)))
        )
        if hi >= 0:
            out.append([lo, hi])
    return merge(out)


def merge(pieces):
    out = []
    for a, b in sorted(pieces):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def edges_for(left, right):
    edges = []
    for i, a in enumerate(left):
        for j in reversed(range(len(right))):
            b = right[j]
            common = q.intersect_unions(a["abs_intervals"], b["abs_intervals"])
            if common:
                edges.append(
                    (
                        i,
                        j,
                        min(a["abs_x"], b["abs_x"]),
                        max(a["abs_x"], b["abs_x"]),
                        common,
                    )
                )
    return edges


def match_edges(edges, width, radius, strict=True):
    """Minimal last node for each cardinality and right prefix, with back pointers."""
    # Descending j within one left row prevents reusing a left vertex.
    best = [[(0.0, None)] for _ in range(width + 1)]
    for i, j, x, y, common in edges:
        choices = [
            (max(a, y - radius), min(b, x + radius))
            for a, b in common
            if max(a, y - radius) <= min(b, x + radius)
        ]
        if not choices:
            continue
        for k, (last, prev) in enumerate(best[j], 1):
            lower = math.nextafter(last, math.inf) if strict else 0.0
            for a, b in choices:
                if lower <= b:
                    node = max(a, lower)
                    break
            else:
                break
            # Prefixes already attaining a smaller endpoint dominate this chain.
            entry = (node, (i, j, node, prev))
            for h in range(j + 1, width + 1):
                col = best[h]
                if len(col) == k:
                    col.append(entry)
                elif col[k][0] > node:
                    col[k] = entry
                else:
                    break
    pairs = []
    cur = best[-1][-1][1]
    while cur:
        i, j, node, cur = cur
        pairs.append((i, j, node))
    return len(pairs), pairs[::-1]


def max_matching(left, right, radius=math.inf):
    return match_edges(edges_for(left, right), len(right), radius)


def optimize(left, right):
    edges = edges_for(left, right)
    width = len(right)
    count, pairs = match_edges(edges, width, math.inf)
    relaxed = match_edges(edges, width, math.inf, False)[0]
    low = 0.0
    high = max(
        (
            max(abs(left[i]["abs_x"] - u), abs(right[j]["abs_x"] - u))
            for i, j, u in pairs
        ),
        default=0.0,
    )
    while high - low > 1e-9:
        mid = (low + high) / 2
        n, trial = match_edges(edges, width, mid)
        if n == count:
            pairs = trial
            high = mid
        else:
            low = mid
    return count, pairs, low, high, relaxed


def analyze(series, curve, tol):
    sides = {"left": [], "right": []}
    rows = []
    for r in series:
        x = float(r["x"])
        iv = q.allowed(curve["left" if x < 0 else "right"], float(r["paper"]), tol)
        iv = (
            [[a, min(b, 0.0)] for a, b in iv if a <= 0]
            if x < 0
            else [[max(a, 0.0), b] for a, b in iv if b >= 0]
        )
        ai = clipped_abs(iv)
        item = {
            "index": int(r["index"]),
            "x": x,
            "abs_x": abs(x),
            "intervals": iv,
            "abs_intervals": ai,
            "paper": float(r["paper"]),
        }
        sides["left" if x < 0 else "right"].append(item)
        rows.append(item)
    for side in sides:
        sides[side].sort(key=lambda z: (z["abs_x"], z["index"]))
    # The per-point intervals are retained even when a point cannot be paired.
    count, pairs, low, radius, relaxed = optimize(sides["left"], sides["right"])
    for it in rows:
        it["interval_count"] = len(it["intervals"])
        it["abs_interval_count"] = len(it["abs_intervals"])
        it["intervals_json"] = json.dumps(it["intervals"], separators=(",", ":"))
        it["abs_intervals_json"] = json.dumps(
            it["abs_intervals"], separators=(",", ":")
        )
    assignment = []
    used_l = set()
    used_r = set()
    for i, j, u in pairs:
        used_l.add(i)
        used_r.add(j)
        l, r = sides["left"][i], sides["right"][j]
        common = q.intersect_unions(l["abs_intervals"], r["abs_intervals"])
        node = u
        assignment.append(
            {
                "left_index": l["index"],
                "right_index": r["index"],
                "left_x": l["x"],
                "right_x": r["x"],
                "common_abs_intervals": common,
                "assigned_abs_node": node,
                "max_abs_displacement": max(
                    abs(node - l["abs_x"]), abs(node - r["abs_x"])
                ),
            }
        )
    return (
        sides,
        rows,
        {
            "left_points": len(sides["left"]),
            "right_points": len(sides["right"]),
            "paired_points": count,
            "unpaired_left": len(sides["left"]) - count,
            "unpaired_right": len(sides["right"]) - count,
            "minimum_max_displacement_bracket": [low, radius],
            "index_only_upper_bound": relaxed,
            "assignment": assignment,
            "unpaired_left_indices": [
                a["index"] for i, a in enumerate(sides["left"]) if i not in used_l
            ],
            "unpaired_right_indices": [
                a["index"] for i, a in enumerate(sides["right"]) if i not in used_r
            ],
        },
    )


def calculate():
    ref = q.read(REF)
    peaks = q.read(PEAKS)
    states = q.read(STATES)
    peakrows = [
        r for r in ref if r["quantity"] == "T" and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    values = {float(r["x"]): float(r["n4_transmission"]) for r in peaks}
    curve = {
        side: sorted(
            (x, y)
            for x, y in values.items()
            if 0.97 <= abs(x) <= 1.03 and (x < 0 if side == "left" else x > 0)
        )
        for side in ("left", "right")
    }
    sides, rows, summary = analyze(peakrows, curve, q.TOL)
    # Raw plotted reflection diagnostic, independent of model admissible intervals.
    left = sorted(
        (abs(float(r["x"])), float(r["paper"])) for r in peakrows if float(r["x"]) < 0
    )
    right = sorted(
        (abs(float(r["x"])), float(r["paper"])) for r in peakrows if float(r["x"]) > 0
    )
    same_positions = []
    for x, y in left:
        j = min(range(len(right)), key=lambda k: abs(right[k][0] - x))
        same_positions.append(
            {
                "left_abs_x": x,
                "right_abs_x": right[j][0],
                "abs_x_gap": abs(right[j][0] - x),
                "left_T": y,
                "right_T": right[j][1],
                "abs_T_difference": abs(y - right[j][1]),
            }
        )
    # Reuse the same mirror constraint for association vertices in their native domain.
    gcurve = sorted((float(r["x"]), math.log10(float(r["n4_g2"]))) for r in states)
    assoc = [r for r in ref if r["quantity"] == "log10_g2"]
    gs, gr, gm = analyze(assoc, {"left": gcurve, "right": gcurve}, q.GTOL)
    archived = {float(r["x"]): float(r["n4_transmission"]) for r in states}
    for row in rows:
        row["transmission_at_original_x"] = archived.get(float(row["x"]))
    deltas = [p["abs_T_difference"] for p in same_positions]
    original_bad = sum(
        abs(archived[float(r["x"])] - float(r["paper"])) > q.TOL for r in peakrows
    )
    return {
        "figure": "Birnbaum et al. (2005) Supplement Fig. 1 black dashed zz",
        "source_and_model": {
            "doi": "10.1038/nature03804",
            "parameters_MHz": [50, 1, 1],
            "empty_cavity_photons": 0.05,
            "cutoff": 4,
            "baseline": "published black dashed zz curve",
            "budget": "archived cutoff-3/4 steady states; no new solves or training",
            "selection": "all 72 peak vertices and all 386 association vertices",
        },
        "tolerances": {"T_half_linewidth": q.TOL, "log10_g2_half_linewidth": q.GTOL},
        "original_coordinate_judgment": {
            "peak_points": len(peakrows),
            "out_of_half_linewidth": original_bad,
            "unchanged": True,
        },
        "raw_reflection": {
            "left_count": len(left),
            "right_count": len(right),
            "nearest_abs_x_comparisons": same_positions,
            "nearest_coordinate_gap_max": max(p["abs_x_gap"] for p in same_positions),
            "nearest_T_difference_median": sorted(deltas)[len(deltas) // 2],
            "nearest_T_difference_max": max(deltas),
            "note": "Nearest plotted coordinates are descriptive only; no author sampling locations inferred.",
        },
        "transmission_common_mirror_grid": summary,
        "association_same_constraint": gm,
        "association_note": "All association vertices independently constrained by the same reflection-and-ordered-node rule; this checks whether association data admit a symmetric node set under the same half-linewidth condition, but does not establish that the nodes equal the transmission nodes because published samples are not one-to-one paired.",
        "input_counts": {
            "peak_vertices": len(peakrows),
            "association_vertices": len(assoc),
        },
        "scope": "Piecewise-linear interpolation over archived cutoff-4 states, with no extrapolation. Symmetric-node feasibility is conditional on those intervals and is not evidence of author sampling choices.",
    }, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    metrics, rows = calculate()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = [
        "index",
        "x",
        "paper",
        "transmission_at_original_x",
        "interval_count",
        "intervals_json",
        "abs_interval_count",
        "abs_intervals_json",
    ]
    with a.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in rows)


if __name__ == "__main__":
    main()
