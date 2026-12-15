"""Offline common-cutoff sensitivity of fixed Sivak v4 figure data (stdlib only)."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/rl-qec-scaling-20261213"
LOCAL = ROOT / "results/rl-qec-size-20261214/slopes.csv"
PS = (1, 10, 30)
DS = tuple(range(3, 16, 2))
TOLS = (0.10, 0.01, 0.001)


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return [
            {
                k: (v if k in ("method", "d") and not v.isdigit() else float(v))
                for k, v in r.items()
            }
            for r in csv.DictReader(f)
        ]


def fit(rows, x="x", y="y"):
    den = math.fsum(r[x] ** 2 for r in rows)
    return math.fsum(r[x] * r[y] for r in rows) / den if den else None


def span(values):
    a = [v for v in values if v is not None]
    return [min(a), max(a)] if a else None


def change(a, b):
    return b / a - 1 if a and b is not None else None


def states(rows):
    """All nonempty prefix states, including ties atomically and final +infinity.

    State after value v represents v < c <= next distinct ORIGINAL x.
    This exactly represents strict x<c, with no positive-x or y filtering.
    """
    grid = sorted({r["x"] for r in rows})
    for i, lo in enumerate(grid):
        yield lo, grid[i + 1] if i + 1 < len(grid) else None


def evaluate(rows, lo):
    selected = [r for r in rows if r["x"] <= lo]
    pooled = {}
    distances = {}
    counts = {}
    for p in PS:
        beam = [r for r in selected if r["P"] == p]
        pooled[p] = fit(beam)
        distances[p] = {d: fit([r for r in beam if r["d"] == d]) for d in DS}
        counts[p] = [sum(r["d"] == d for r in beam) for d in DS]
    return dict(pooled=pooled, distances=distances, counts=counts)


def merge_intervals(items):
    merged = []
    for lo, hi, _ in items:
        if merged and merged[-1][1] == lo:
            merged[-1][1] = hi
        else:
            merged.append([lo, hi])
    return merged


def paired(b, c):
    """Reuse scaling's inferred object-order pairing, never nearest-neighbour."""
    out = []
    starts = (10, 20, 30, 40, 40, 50, 50)
    for d, first in zip(DS, starts):
        q = {
            int(r["epoch"]): (r["floor"] / r["ler"]) ** (2 / (d + 1))
            for r in b
            if r["d"] == d
        }
        for r in c:
            if r["P"] != 30:
                continue
            t = first + 10 * int(r["index"])
            if r["d"] != d or not all(k in q for k in (t - 10, t, t + 10)):
                continue
            out.append(
                dict(
                    r,
                    caption_x=1 - q[t],
                    caption_y=5 * (q[t + 10] - q[t - 10]),
                    reciprocal_x=1 / q[t] - 1,
                    reciprocal_y=5 * (1 / q[t - 10] - 1 / q[t + 10]),
                )
            )
    return out


def cross_summary(items, pairs, red):
    result = {}
    for method in ("caption", "reciprocal"):
        slopes, diffs, ns, observed, slope_errors = [], [], [], [], []
        for lo, _, _ in items:
            # Same observed scatter points for both formulas, not refiltered x.
            a = [r for r in pairs if r["x"] <= lo]
            s = fit(a, method + "_x", method + "_y")
            if s is None:
                continue
            slopes.append(s)
            observed.append(fit(a))
            slope_errors.append(s - fit(a))
            ns.append(len(a))
            ends = [
                fit([r for r in a if r["d"] == d], method + "_x", method + "_y")
                for d in (13, 15)
            ]
            diffs.append(change(*ends))
        result[method] = dict(
            n=span(ns),
            slope=span(slopes),
            relative_to_red=span(s / red - 1 for s in slopes),
            d15_over_d13_minus1=span(diffs),
            paired_observed_slope=span(observed),
            slope_minus_paired_observed=span(slope_errors),
        )
    return result


def scan(c, b):
    red = {p: next(r["red_slope"] for r in c if r["P"] == p) for p in PS}
    grid = list(states(c))
    pairs = paired(b, c)
    scenarios, comparison = [], []
    for mode in ("all", "visible"):
        rows = [r for r in c if mode == "all" or r["visible"] == 1]
        pp = [r for r in pairs if mode == "all" or r["visible"] == 1]
        evaluated = [(lo, hi, evaluate(rows, lo)) for lo, hi in grid]
        for five in (False, True):
            valid = [
                (lo, hi, e)
                for lo, hi, e in evaluated
                if all(e["pooled"][p] is not None for p in PS)
                and (not five or min(n for p in PS for n in e["counts"][p]) >= 5)
            ]
            minimax = min(
                (
                    max(abs(e["pooled"][p] / red[p] - 1) for p in PS)
                    for _, _, e in valid
                ),
                default=None,
            )
            for tol in TOLS:
                good = [
                    (lo, hi, e)
                    for lo, hi, e in valid
                    if all(abs(e["pooled"][p] / red[p] - 1) <= tol for p in PS)
                ]
                beams = []
                for p in PS:
                    slopes = [e["pooled"][p] for _, _, e in good]
                    rel = [s / red[p] - 1 for s in slopes]
                    dc = [
                        change(e["distances"][p][13], e["distances"][p][15])
                        for _, _, e in good
                    ]
                    deltas = [
                        e["distances"][p][15] - e["distances"][p][13]
                        for _, _, e in good
                        if all(e["distances"][p][d] is not None for d in (13, 15))
                    ]
                    v = dict(
                        P=p,
                        red=red[p],
                        slope=span(slopes),
                        signed_relative=span(rel),
                        absolute_relative=span(abs(x) for x in rel),
                        d15_minus_d13=span(deltas),
                        d15_over_d13_minus1=span(dc),
                        min_points_per_distance=span(
                            min(e["counts"][p]) for _, _, e in good
                        ),
                    )
                    beams.append(v)
                    comparison.append(
                        dict(
                            mode=mode,
                            five_each=five,
                            tolerance=tol,
                            compatible_states=len(good),
                            P=p,
                            red=red[p],
                            **{
                                k + "_" + s: (v[k][i] if v[k] else "")
                                for k in (
                                    "slope",
                                    "signed_relative",
                                    "absolute_relative",
                                    "d15_minus_d13",
                                    "d15_over_d13_minus1",
                                )
                                for i, s in enumerate(("min", "max"))
                            },
                        )
                    )
                scenarios.append(
                    dict(
                        mode=mode,
                        five_each=five,
                        tolerance=tol,
                        valid_states=len(valid),
                        compatible_states=len(good),
                        minimax_absolute_relative=minimax,
                        intervals_open_left_closed_right=merge_intervals(good),
                        beams=beams,
                        cross_panel=(
                            cross_summary(good, pp, red[30]) if good else None
                        ),
                    )
                )
    errors = {}
    for method in ("caption", "reciprocal"):
        errors[method] = {
            axis: span(abs(r[method + "_" + axis] - r[axis]) for r in pairs)
            for axis in ("x", "y")
        }
        errors[method]["mae"] = [
            math.fsum(abs(r[method + "_" + a] - r[a]) for r in pairs) / len(pairs)
            for a in ("x", "y")
        ]
    full = []
    for mode in ("all", "visible"):
        e = evaluate(
            [r for r in c if mode == "all" or r["visible"]], max(r["x"] for r in c)
        )
        full.extend(
            dict(
                mode=mode,
                P=p,
                red=red[p],
                slope=e["pooled"][p],
                relative=e["pooled"][p] / red[p] - 1,
                d15_over_d13_minus1=change(
                    e["distances"][p][13], e["distances"][p][15]
                ),
            )
            for p in PS
        )
    return dict(
        kind="fixed_simulation_figure_recalculation",
        paper_reproduced=False,
        training_runs=0,
        original_grid_states=len(grid),
        empty_prefix_excluded=True,
        full=full,
        counts={
            str(p): dict(
                all=sum(r["P"] == p for r in c),
                visible=sum(r["P"] == p and r["visible"] == 1 for r in c),
                negative_x=sum(r["P"] == p and r["x"] < 0 for r in c),
                negative_y=sum(r["P"] == p and r["y"] < 0 for r in c),
            )
            for p in PS
        },
        pairing=dict(
            all=len(pairs), visible=sum(r["visible"] == 1 for r in pairs), errors=errors
        ),
        scenarios=scenarios,
    ), comparison


def local_summary():
    rows = read(LOCAL)
    out = {}
    for method in ("caption", "reciprocal"):
        a = {int(r["d"]): r for r in rows if r["method"] == method and r["d"] != "all"}
        paper, local = [change(a[13][key], a[15][key]) for key in ("paper", "mean")]
        out[method] = dict(
            window_epochs=[220, 330],
            paper_d13=a[13]["paper"],
            paper_d15=a[15]["paper"],
            local_d13=a[13]["mean"],
            local_d15=a[15]["mean"],
            paper_change=paper,
            local_change=local,
            difference=local - paper,
        )
    return out


def analyze():
    paths = [DATA / "fig5c.csv", DATA / "fig5b.csv", LOCAL]
    result, comparison = scan(read(paths[0]), read(paths[1]))
    # Identical summaries are referenced rather than repeated in the artifact.
    for i, scenario in enumerate(result["scenarios"]):
        for j in range(i):
            prior = result["scenarios"][j]
            if "beams" in prior and all(
                scenario[k] == prior[k]
                for k in ("beams", "intervals_open_left_closed_right", "cross_panel")
            ):
                for k in ("beams", "intervals_open_left_closed_right", "cross_panel"):
                    del scenario[k]
                scenario["same_summary_as"] = j
                break
    result["local_fixed_window"] = local_summary()
    result["inputs"] = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }
    return result, comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
