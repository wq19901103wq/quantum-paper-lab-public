"""Read Colmenarez Fig. 5 from two PDFs and compare with fresh Z-state samples."""
import argparse
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

PANELS = dict(a=("rotated", "UEA"), b=("unrotated", "UEA"),
              c=("rotated", "UE"), d=("unrotated", "UE"))
DISTANCES = range(3, 12, 2)
COLORS = dict(zip(("1f77b4", "ff7f0e", "2ca02c", "d62728", "9467bd"), DISTANCES))


def numbers(s):
    return [float(v) for v in re.findall(r"-?[\d.]+(?:e[-+]?\d+)?", s)]


def color(s):
    return "".join(f"{round(v*255/100):02x}" for v in numbers(s))


def paths(path):
    return [node.attrib for node in ET.parse(path).iter() if node.tag.endswith("}path")]


def axes(items, final):
    # Cairo retains the plot coordinates in the preprint and outlines strokes in the journal.
    grid = [numbers(i["d"]) for i in items if color(i.get("fill" if final else "stroke", "")) == "b0b0b0"]
    if len(grid) != 36:
        raise ValueError("Expected three x and six y ticks per panel")
    result = {}
    for k, panel in enumerate(PANELS):
        lines = grid[9*k:9*k+9]
        x = [(g[0]+g[2])/2 for g in lines[:3]]
        y = [(g[1]+g[5])/2 if final else g[1] for g in lines[3:]]
        xf = np.poly1d(np.polyfit(x, [0, 7, 14], 1))
        yf = np.poly1d(np.polyfit(y, np.arange(-6, 0), 1))
        if max(abs(xf(x)-[0, 7, 14])) > .001 or max(abs(yf(y)-np.arange(-6, 0))) > .0001:
            raise ValueError("Non-logarithmic axes")
        result[panel] = (xf, yf)
    return result


def locate(scales, x):
    for panel, (xf, yf) in scales.items():
        idx = round(xf(x))
        if 0 <= idx <= 14 and abs(xf(x)-idx) < .002:
            return panel, idx, yf
    raise ValueError(f"Off-grid x={x}")


def journal(path):
    items = paths(path)
    scales = axes(items, True)
    centers = {}
    for i in items:
        d = COLORS.get(color(i.get("fill", "")))
        commands = re.sub("[^A-Z]", "", i["d"])
        if not d or commands not in ("MLLL", "MCCCCCCCC"):
            continue
        coords = numbers(i["d"])
        x, y = coords[::2], coords[1::2]
        panel, j, yf = locate(scales, (min(x)+max(x))/2)
        triangle = commands == "MLLL"
        key = panel, "ME" if triangle else PANELS[panel][1], d, j
        if key in centers:
            raise ValueError(key)
        centers[key] = 10**yf(y[0] if triangle else (min(y)+max(y))/2)
    return centers


def preprint(path):
    items = paths(path)
    scales = axes(items, False)
    curves, bars = defaultdict(list), defaultdict(list)
    for i in items:
        d = COLORS.get(color(i.get("stroke", "")))
        if not d or i.get("stroke-width") != "1" or i.get("fill") != "none":
            continue
        xy = numbers(i["d"])
        if len(xy) == 4 and xy[0] == xy[2]:
            panel, j, yf = locate(scales, xy[0])
            bars[panel, d, j].append((10**yf(xy[1]), 10**yf(xy[3])))
        elif i["d"].count(" L ") >= 4:
            for x, y in zip(xy[::2], xy[1::2]):
                panel, j, yf = locate(scales, x)
                method = "ME" if "stroke-dasharray" in i else PANELS[panel][1]
                curves[panel, d, j].append((10**yf(y), method))
    if curves.keys() != bars.keys():
        raise ValueError("Missing curve or bar")
    points = {}
    for (panel, d, j), values in curves.items():
        # Both schemes have the same color. Match by midpoint in probability space.
        intervals = sorted(bars[panel, d, j], key=sum)
        for (q, method), (low, high) in zip(sorted(values), intervals, strict=True):
            key = panel, method, d, j
            if key in points or high < low or abs((low+high)/2-q) > .0003*q:
                raise ValueError((key, q, low, high))
            points[key] = (q, (high-low)/2)
    return points


def reference(zero, page7):
    fig, published = preprint(zero), journal(page7)
    if len(fig) != 496 or fig.keys() != published.keys():
        raise ValueError("The two figures do not have matching points")
    result = {}
    for (panel, scheme, d, j), (q, half) in sorted(fig.items()):
        check = published[panel, scheme, d, j]
        if abs(q-check) > .002*q:
            raise ValueError((panel, scheme, d, j, q, check))
        key = PANELS[panel][0], scheme, d, j
        if key in result:
            if scheme != "ME" or (q, half) != result[key][:2]:
                raise ValueError(f"Inconsistent duplicate {key}")
        else:
            result[key] = float(q), float(half), float(check)
    return result


def table1(layout, scheme, d):
    t = (d-1)//2
    coeff = ((5*t+3, 3*t+1, 2*d) if layout == "rotated" else (5*d-2, 3*d-2, 4*d-2))
    index = ("UEA", "UE", "ME").index(scheme)
    return coeff[index]*(d-1), (5*(d-1), 3*(d-1), 4)[index], scheme == "ME"


def compare(points, refs):
    output, circuits = [], {}
    for r in sorted(points, key=lambda r: (r["layout"], r["d"], r["index"], r["scheme"])):
        key = r["layout"], r["scheme"], r["d"], r["index"]
        design = key[:3]
        structure = r["cx"], r["depth"], bool(r["checks"])
        if structure != table1(*design):
            raise ValueError((design, structure, table1(*design)))
        circuits[design] = structure
        row = {k: r[k] for k in ("layout", "scheme", "d", "index", "p", "shots", "errors", "pL")}
        row.update(lower95=r["wilson95"][0], upper95=r["wilson95"][1])
        if key in refs:
            q, half, check = refs[key]
            delta = r["pL"]-q
            limit = 3*math.sqrt(half**2+q*(1-q)/r["shots"])+.002*q
            row.update(figure=q, half_bar=half, journal=check, delta=delta, limit=limit,
                       outside=int(abs(delta) > limit))
        output.append(row)
    designs = []
    for (l, s, d), (cx, depth, meas) in circuits.items():
        gates, layers, measured = table1(l, s, d)
        designs.append(dict(layout=l, scheme=s, d=d, paper_cx=gates, local_cx=cx, delta_cx=cx-gates,
                            paper_depth=layers, local_depth=depth, delta_depth=depth-layers,
                            paper_measurement=measured, local_measurement=meas))
    return output, designs


def write(path, rows):
    with path.open("w", newline="") as f:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def error_bars(refs):
    """Post hoc inference from legible bars only. Never used to set local shots or tolerances."""
    small = [(q, h) for q, h, _ in refs.values() if q < 1e-5]
    binomial = [q*(1-q)/h**2 for q, h in small]
    example = [(q*(1-q)/h)**2 for q, h in small]
    return dict(figure_below=1e-5, points=len(small),
                binomial_implied_shots_min_median_max=[min(binomial), float(np.median(binomial)), max(binomial)],
                example_implied_shots_min_max=[min(example), max(example)],
                max_distance_to_integer_at_10M=max(abs(q*1e7-round(q*1e7)) for q, _ in small))


def panels(rows):
    """Summarize paired directions and ME/UE improvements without treating zero counts as estimates."""
    result = {}
    for panel, (layout, scheme) in PANELS.items():
        points = {(r["d"], r["index"], r["scheme"]): r for r in rows
                  if r["layout"] == layout and r["scheme"] in ("ME", scheme)}
        matched = [r for r in points.values() if "figure" in r]
        pairs = [(points[d, i, "ME"], points[d, i, scheme]) for d in DISTANCES for i in range(15)]
        both = [(m, u) for m, u in pairs if "figure" in m and "figure" in u]
        entry = dict(readable=len(matched), outside=sum(r["outside"] for r in matched))
        for name, subset, field in (("figure", both, "figure"), ("local", pairs, "pL"),
                                    ("paired_local", both, "pL")):
            diffs = [(m[field]-u[field])*(1 if scheme == "UE" else -1) for m, u in subset]
            entry[name] = dict(expected=sum(x > 0 for x in diffs), ties=diffs.count(0),
                               opposite=sum(x < 0 for x in diffs))
        if scheme == "UE":
            for label, lo, hi in (("both_100", 100, math.inf), ("low_count", 1, 100)):
                ratios = [dict(d=m["d"], p=m["p"], me=m["errors"], ue=u["errors"],
                               figure=m["figure"]/u["figure"], local=m["pL"]/u["pL"])
                          for m, u in both if lo <= min(m["errors"], u["errors"]) < hi]
                entry[label] = dict(n=len(ratios))
                if ratios:
                    entry[label].update(median={k:float(np.median([r[k] for r in ratios]))
                                                for k in ("figure", "local")},
                                        max_local=max(ratios, key=lambda r:r["local"]))
        result[panel] = entry
    return result


def plot(rows, path):
    """Use the same limits for all schemes. Zero counts stay in the table only."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes_grid = plt.subplots(2, 3, figsize=(13.6, 8.6), sharex=True, sharey=True)
    palette = ["#125da7", "#b95612", "#088262", "#843ba6", "#c23254"]
    titles = ["UE   /   No ancillas", "ME   /   Measurement", "UEA   /   Bridge ancillas"]
    for i, layout in enumerate(("rotated", "unrotated")):
        for j, scheme in enumerate(("UE", "ME", "UEA")):
            ax = axes_grid[i, j]
            group = [r for r in rows if r["layout"] == layout and r["scheme"] == scheme]
            for d, color in zip(DISTANCES, palette):
                points = [r for r in group if r["d"] == d]
                x = [r["p"] for r in points]
                ax.loglog(x, [r.get("figure", np.nan) for r in points], color=color, lw=1.55)
                ax.loglog(x, [r["pL"] or np.nan for r in points], "o", mec=color,
                          ms=4.7, mew=1.15, mfc="white")
            n = sum(r.get("outside", 0) for r in group)
            total = sum("figure" in r for r in group)
            if not i:
                ax.set_title(titles[j], fontsize=12, pad=12, fontweight="bold")
            if not j:
                ax.set_ylabel(layout.capitalize()+"\nLogical error rate $p_L$", fontsize=11)
            if i:
                ax.set_xlabel("Physical error rate $p$", fontsize=11)
            ax.text(.04, .94, f"{n} / {total} outside tolerance", transform=ax.transAxes,
                    va="top", fontsize=10, color="#a72f26" if n else "#314356")
            ax.set(xlim=(8.9e-4, .115), ylim=(1e-7, 1))
            ax.grid(which="major", color="#dde4eb", lw=.7)
            ax.tick_params(which="both", colors="#364457")
            for spine in ax.spines.values():
                spine.set_color("#bccad6")
    handles = [Line2D([], [], color="#273849", label="Fig. 5"),
               Line2D([], [], color="#273849", marker="o", ls="", mfc="white", label="Zenodo v1 resampled")]
    handles += [Line2D([], [], color=c, lw=3, label=f"d = {d}") for d, c in zip(DISTANCES, palette)]
    fig.suptitle("Logical zero preparation in surface codes", fontsize=18, weight="bold", y=.975)
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, .932), ncol=7, frameon=False)
    fig.subplots_adjust(top=.82, bottom=.12, left=.085, right=.98, hspace=.13, wspace=.085)
    fig.text(.5, .025, "Colmenarez et al. (2026), Fig. 5a–d   /   Shared ME curves shown once. "
             "Zero counts omitted on log axes. No modified circuits included.", ha="center", color="#344558")
    fig.savefig(path, dpi=145)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder with metrics.json and optional diagnostic.json")
    parser.add_argument("--svg", type=Path, nargs=2, metavar=("ZERO", "PAGE7"),
                        help="Re-extract values from both SVGs. Default: reuse saved comparison.csv")
    args = parser.parse_args()
    out = args.directory
    if args.svg:
        refs = reference(*args.svg)
    else:
        saved = Path(__file__).resolve().parents[1] / "results/colmenarez-fig5-20261213/comparison.csv"
        with saved.open() as f:
            refs = {(r["layout"], r["scheme"], int(r["d"]), int(r["index"])):
                    tuple(float(r[k]) for k in ("figure", "half_bar", "journal"))
                    for r in csv.DictReader(f) if r["figure"]}
    raw = json.loads((out/"metrics.json").read_text())
    rows, designs = compare(raw["points"], refs)
    summary = panels(rows)
    if len(rows) != 450 or sum("figure" in r for r in rows) != len(refs) or len(refs) != 370:
        raise ValueError("Unexpected sample or reference grid")
    write(out/"comparison.csv", rows)
    write(out/"table1.csv", designs)
    (out/"bar_check.json").write_text(json.dumps(error_bars(refs), indent=2)+"\n")
    (out/"panels.json").write_text(json.dumps(summary, indent=2)+"\n")
    plot(rows, out/"fig5.png")
    if (out/"diagnostic.json").exists():
        diagnostic = json.loads((out/"diagnostic.json").read_text())
        rows2, _ = compare(diagnostic["extra_x"]+[diagnostic["pooled"]], refs)
        for r in rows2:
            r["variant"] = "extra_bridge_x" if r["layout"] == "rotated" else "unmodified_repeat"
        write(out/"diagnostic.csv", rows2)
        print("Diagnostic points outside tolerance:", sum(r.get("outside", 0) for r in rows2))
    print("Main run:", len(rows), "points,", len(refs), "readable,",
          sum(r.get("outside", 0) for r in rows), "outside tolerance")


if __name__ == "__main__":
    main()
