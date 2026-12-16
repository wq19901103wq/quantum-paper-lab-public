"""Recompute Fig. S1 comparisons from the archived TCd5 inference counts."""
import argparse
import csv
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import graphqec_d5_nn_grid as grid

HERE = grid.DEFAULT_OUTPUT


def markers(svg, output):
    """Adapt graphqec_color_s1's grid calibration to the d=5 crosses on the right."""
    xs, ys, crosses = set(), set(), []
    for path in ET.parse(svg).findall(".//{*}path"):
        stroke = path.get("stroke", "")
        if not stroke.startswith(("rgb(3.137207%, 26.", "rgb(69.018555%")):
            continue
        a, _, _, d, tx, ty = map(float, path.get("transform")[7:-1].split(","))
        data = path.get("d")
        if stroke.startswith("rgb(69."):
            x0, y0, x1, y1 = map(float, re.findall(r"[-+0-9.e]+", data))
            if x0 == x1 and min(ty+d*y0, ty+d*y1) > 320:
                xs.add(tx+a*x0)
            if y0 == y1 and ty+d*y0 > 320:
                ys.add(ty+d*y0)
        elif ty > 330 and tx > 100 and data.count("M") == 2 and "Z" not in data:
            crosses.append((tx, ty))
    if (len(xs), len(ys), len(crosses)) != (14, 6, 14):
        raise ValueError("expected two lower grids and 14 TCd5 network markers")
    xmin, ymin = sorted(xs)[7], min(ys)
    xscale, yscale = (max(xs)-xmin)/math.log10(4), (max(ys)-ymin)/5
    with output.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["distance", "method", "p", "per_round", "x_pt_per_decade", "y_pt_per_decade"])
        for x, y in sorted(crosses):
            writer.writerow([5, "GraphQEC", .002*10**((x-xmin)/xscale),
                             10**(-1-(y-ymin)/yscale), xscale, yscale])


def compare(sample, refs, figure):
    by_p = {r["p"]: r for r in sample}
    if len(sample) != 14 or sorted(by_p) != grid.GRID:
        raise ValueError("expected 14 different rates")
    for r in sample:
        if (r["shots"] != 10000 or r["errors"] != sum(r["block_errors"]) or
                r["histogram"] != [10000-r["errors"], r["errors"]] or
                r["weights_sha256"] != grid.MODEL_SHA or r["checked_direct"] != 1000):
            raise ValueError("inconsistent archived counts or checkpoint")
    initial, updated = [{float(k): v for k, v in refs[key].items()} for key in ("initial", "updated")]
    if sorted(initial) != grid.GRID or sorted(updated) != grid.GRID:
        raise ValueError("missing reference points")
    rows = grid.build_comparison(by_p, initial, {}, updated, figure)
    displacement = max(max(abs(r["figure_dx_pt"]), abs(math.log10(
        r["figure_per_round"]/r["initial_per_round"])*r["figure_y_pt_per_decade"])) for r in rows)
    if displacement > .02:
        raise ValueError("figure markers do not match the initial release")
    return rows, displacement


def plot(rows, path):
    import matplotlib.pyplot as plt
    fig, (ax, residual) = plt.subplots(2, 1, figsize=(8, 6), height_ratios=[2, 1],
                                      layout="constrained", sharex=True)
    p = [100*r["p"] for r in rows]
    ax.set_title("GraphQEC   |   distance 5 color code, 5 rounds", loc="left", weight="bold")
    ax.plot(p, [r["figure_per_round"] for r in rows], color="#162e50", label="Fig. S1", marker="x")
    ax.errorbar(p, [r["local_per_round"] for r in rows], [r["local_se"] for r in rows],
                label="10,000 shots per point (±1 SE)", color="#d45328", fmt="o", capsize=3, ms=4)
    ax.set(yscale="log", ylabel="Logical error per round")
    residual.axhspan(-3, 3, color="#edf6f3")
    residual.axhline(0, color="#555555", lw=.7)
    for key, label, color, marker in [("initial", "Initial counts", "#162e50", "o"),
                                      ("v2", "Later v2 counts", "#279380", "x")]:
        residual.plot(p, [r["z_vs_"+key] for r in rows], lw=1.1, color=color, marker=marker,
                      markersize=5, label=label)
    residual.set(xlabel="Physical error rate (%)", ylabel="Difference / SE", yticks=[-3,0,3],
                 ylim=(-3.5,3.5), xticks=p)
    for panel in (ax, residual):
        panel.grid(axis="y", color="#dedede", lw=.65)
        panel.spines[["right","top"]].set_visible(False)
        panel.legend(loc="upper left", ncol=2, frameon=False, fontsize=9)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE)
    parser.add_argument("--output", type=Path, required=True, help="metrics.json")
    parser.add_argument("--svg", type=Path, help="optional pdftocairo page 32 SVG")
    parser.add_argument("--initial", type=Path)
    parser.add_argument("--updated", type=Path)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(exist_ok=True, parents=True)
    if bool(args.initial) != bool(args.updated):
        parser.error("supply both releases together")
    if args.initial:
        refs = dict(initial=grid.parse_reference(args.initial),
                    updated=grid.parse_reference(args.updated, updated=True))
        grid.write_json(out/"counts.json", refs)
    else:
        refs = json.loads((args.data/"counts.json").read_text())
    if args.svg:
        markers(args.svg, out/"figure.csv")
    fig_path = (out if args.svg else args.data)/"figure.csv"
    model = json.loads((args.data/"inference.json").read_text())
    rows, deviation = compare(model["rows"], refs, grid.parse_figure(fig_path))
    model["comparison"] = rows
    model["summary"].update(v2_reference_points=14, figure_reference_points=14,
                            initial_marker_max_pt=deviation,
                            within_v2=sum(r["within_v2"] for r in rows))
    model["references"]["updated"] = dict(sha256=grid.UPDATED_SHA, points=14, present=True, complete=True)
    model["references"]["figure"] = dict(sha256=grid.digest(fig_path.read_bytes()), points=14, present=True)
    model["notes"].append("The v2 release and page 32 markers were joined after inference.")
    grid.write_json(args.output, model)
    with (out/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=grid.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if args.plot:
        plot(rows, out/"comparison.png")


if __name__ == "__main__":
    main()
