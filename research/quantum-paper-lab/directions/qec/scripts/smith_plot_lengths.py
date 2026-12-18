"""Infer repetition lengths compatible with Smith--Smolin Fig. 1 vertices."""

import argparse
import csv
import json
from pathlib import Path

import smith_rates as rates


RATIOS = ("qx_over_qz_9", "qz_over_qx_9")


def interval_cover(allowed, max_m=rates.MAX_M):
    """Return an exact minimum hitting set for point-wise length sets."""
    if not allowed:
        return {"minimum_count": 0, "lengths": [], "method": "empty"}
    intervals = []
    for choices in allowed:
        if not choices:
            raise ValueError("empty length set cannot be covered")
        if choices != list(range(choices[0], choices[-1] + 1)):
            intervals = None
            break
        intervals.append((choices[0], choices[-1]))
    if intervals is not None:
        ordered = sorted(intervals, key=lambda pair: (pair[1], pair[0]))
        selected = []
        for lo, hi in ordered:
            if not selected or not lo <= selected[-1] <= hi:
                selected.append(hi)
        # Pairwise disjoint intervals form a lower bound matching the greedy witness.
        disjoint = []
        for lo, hi in ordered:
            if not disjoint or lo > disjoint[-1][1]:
                disjoint.append((lo, hi))
        return {
            "minimum_count": len(selected),
            "lengths": selected,
            "lower_bound": len(disjoint),
            "disjoint_intervals": disjoint,
            "method": "interval_right_endpoint_greedy",
            "witness_covers_all": all(any(m in s for m in selected) for s in allowed),
        }

    # Exact branch and bound on the remaining point bitset, branching on the
    # least flexible uncovered point. The chosen set itself is the witness.
    point_sets = [set(s) for s in allowed]
    coverage = {m: 0 for m in range(1, max_m + 1)}
    for i, choices in enumerate(point_sets):
        for m in choices:
            coverage[m] |= 1 << i
    full = (1 << len(point_sets)) - 1
    best = list(range(1, max_m + 1))

    def search(covered, chosen):
        nonlocal best
        if covered == full:
            if len(chosen) < len(best):
                best = chosen[:]
            return
        if len(chosen) >= len(best):
            return
        missing = [i for i, choices in enumerate(point_sets) if not (covered >> i) & 1]
        pivot = min(missing, key=lambda i: len(point_sets[i]))
        for m in sorted(
            point_sets[pivot], key=lambda v: -(coverage[v] & ~covered).bit_count()
        ):
            search(covered | coverage[m], chosen + [m])

    search(0, [])
    return {
        "minimum_count": len(best),
        "lengths": sorted(best),
        "method": "exact_branch_and_bound",
        "witness_covers_all": all(any(m in s for m in best) for s in allowed),
    }


def calculate():
    points = [p for p in rates.paper_coordinates() if p["best_y"].strip()]
    threshold = max(
        rates.bisect_zero(lambda p, m=m: rates.repetition_rate(m, p, RATIOS[0]))
        for m in range(1, rates.MAX_M + 1)
    )
    intercept, slope = rates.fit_x_ticks()
    half_width = rates.STROKE_HALF_WIDTH * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
    output = {
        "paper": "Smith & Smolin, arXiv:quant-ph/0604107v2, Fig. 1, p. 3",
        "source": "https://arxiv.org/pdf/quant-ph/0604107v2#page=3",
        "range": "single repetition lengths m=1..33, at actual best-curve vertices",
        "tolerance_rate_half_width": half_width,
        "paper_best_threshold": 0.295,
        "calculated_best_threshold_body_direction": threshold,
        "threshold_delta": threshold - 0.295,
        "figure_threshold_tolerance": 0.0005,
        "interpretations": {},
    }
    rows = []
    for ratio in RATIOS:
        permitted = []
        empty = []
        multi = 0
        unique = []
        for point in points:
            x, y = int(point["x"]), int(point["best_y"])
            p = intercept + slope * x
            observed = max(
                0.0, (rates.Y_ZERO - y) * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
            )
            matches = []
            residuals = {}
            for m in range(1, rates.MAX_M + 1):
                value = max(0.0, rates.repetition_rate(m, p, ratio))
                residual = value - observed
                residuals[m] = residual
                if abs(residual) <= half_width:
                    matches.append(m)
            permitted.append(matches)
            if not matches:
                empty.append(x)
            if len(matches) > 1:
                multi += 1
            if len(matches) == 1:
                unique.append((x, matches[0]))
            rows.append(
                {
                    "ratio_interpretation": ratio,
                    "x": x,
                    "best_y": y,
                    "p_fit": p,
                    "paper_best_rate": observed,
                    "matching_lengths": ";".join(map(str, matches)),
                    "allowed_length_count": len(matches),
                    "unique_length": matches[0] if len(matches) == 1 else "",
                    "matching_length_min": min(matches) if matches else "",
                    "matching_length_max": max(matches) if matches else "",
                    "closest_length": min(residuals, key=lambda m: abs(residuals[m])),
                    "closest_residual": residuals[
                        min(residuals, key=lambda m: abs(residuals[m]))
                    ],
                    "stroke_half_width_rate": half_width,
                }
            )
        explained = [s for s in permitted if s]
        cover = interval_cover(explained)
        output["interpretations"][ratio] = {
            "vertex_count": len(points),
            "explained_vertex_count": len(explained),
            "no_allowed_length_vertex_count": len(empty),
            "no_allowed_length_x": empty,
            "multiple_allowed_vertex_count": multi,
            "uniquely_identifiable_vertex_count": len(unique),
            "unique_lengths": [{"x": x, "m": m} for x, m in unique],
            "allowed_range_over_explained_points": [
                min(min(s) for s in explained),
                max(max(s) for s in explained),
            ],
            "length_union_over_explained_points": sorted(
                set().union(*map(set, explained))
            ),
            "minimum_length_cover": cover,
            "explainability_note": "Readability under line-width tolerance does not assert the authors' optimization rule.",
        }
    output["comparison_rows"] = rows
    return output


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    compact = dict(result)
    rows = compact.pop("comparison_rows")
    output.write_text(
        json.dumps(compact, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = [
        "ratio_interpretation",
        "x",
        "best_y",
        "p_fit",
        "paper_best_rate",
        "matching_lengths",
        "allowed_length_count",
        "unique_length",
        "matching_length_min",
        "matching_length_max",
        "closest_length",
        "closest_residual",
        "stroke_half_width_rate",
    ]
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    write_results(parser.parse_args().output, calculate())


if __name__ == "__main__":
    main()
