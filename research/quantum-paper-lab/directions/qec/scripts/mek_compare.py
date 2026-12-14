"""Meier–Eastin–Knill, arXiv:1204.4221v1, Table I and Figs. 5–7."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np

from bravyi_haah import fifteen_to_one, from_projection, mek_projection

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
# Rows of Table I, also the increasing cost ordering used in Fig. 6.
TABLE = {"A": (5.5, 9e-4, 3.2), "B": (17.4, 4e-5, 1), "AA": (27.9, 7e-6, 9.4),
         "BA": (87.2, 1e-8, 3.0), "AAA": (139.3, 5e-10, 1.9), "BB": (261.7, 2e-12, 1),
         "BAA": (436.2, 1e-15, 9), "AAAA": (696.6, 2e-18, 5.6),
         "BBA": (1308.7, 2e-23, 3), "BAAA": (2180.8, 1e-29, 1.8)}
PAPER = {"accept": [1,-10,58,-192,400,-544,480,-256,64,0,0],
         "single": [0,0,9,-56,160,-256,240,-128,32,0,0],
         "either": [0,0,13,-80,228,-368,352,-192,48,0,0]}
WIDTH = {5: .9325, 6: .2, 7: 2.6705}


def extract(source):
    """Read only numerical path vertices from the standalone v1 plots."""
    from PyPDF2 import PdfReader
    out = {"source_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    with tarfile.open(source) as archive:
        for name, labels in (("BothThresholds", ["", "A", "B"]), ("regionplot", ["", *TABLE]),
                             ("DistPlot", ["mixed", "pure_B"])):
            pdf = PdfReader(io.BytesIO(archive.extractfile(name + ".pdf").read()))
            stream = pdf.pages[0].get_contents().get_data().decode("latin-1")
            chunks = re.split(r" RG .*?\n", stream)[2:2+len(labels)]
            out[name] = {}
            for label, chunk in zip(labels, chunks, strict=True):
                groups = []
                for x, y, op in re.findall(r"^([0-9.]+) ([0-9.]+) ([ml])$", chunk.split("0 G")[0], re.M):
                    if op == "m":
                        groups.append([])
                    groups[-1].append([float(x), float(y)])
                if name == "DistPlot":
                    assert all(len(set(y for x, y in group)) == 1 for group in groups)
                    points = [[g[0][0], g[-1][0], g[0][1]] for g in groups]
                else:
                    points, = groups
                out[name][label] = points
    return out


def powers(counts):
    n = len(counts) - 1
    return [sum(c * math.comb(n-w, j-w) * (-1)**(j-w)
                for w, c in enumerate(counts[:j+1])) for j in range(n+1)]


def channels():
    m = mek_projection()
    first = from_projection(2, [m[0]+m[2], m[1]+m[3]])
    second = from_projection(2, [m[0]+m[1], m[2]+m[3]])
    assert first == second
    either = from_projection(2, [m[0], m[1:].sum(axis=0)])
    return {"A": first, "B": from_projection(1, fifteen_to_one())}, either


def schedules(ch, p, rounds=5):
    paths = {"": (p, np.ones_like(p))}
    for depth in range(rounds):
        for label, (q, cost) in list(paths.items()):
            if len(label) != depth:
                continue
            for letter, channel in ch.items():
                accept, error = channel.step(q)
                paths[label + letter] = (error, cost * (channel.n/channel.k) / accept)
    return paths


def frontier(paths, pure=False):
    best = math.inf
    for label in sorted(paths, key=lambda s: paths[s][1]):
        q, cost = paths[label]
        if q < best and not (pure and "A" in label):
            yield label, q, cost
            if q <= 1e-25:
                return
            best = q


def table_rows(paths):
    for label, (cost0, q0, factor0) in TABLE.items():
        q, cost = paths[label]
        b = min((s for s in paths if "A" not in s and paths[s][0] <= q), key=len)
        factor = paths[b][1] / cost
        hit = abs(cost-cost0) <= .05 and float(f"{q:.0e}") == q0 and abs(factor-factor0) <= .05
        yield dict(sequence=label, paper_cost=cost0, cost=cost, cost_delta=cost-cost0,
                   paper_error=q0, error=q, error_delta=q-q0, baseline=b, paper_factor=factor0,
                   factor=factor, factor_delta=factor-factor0, passed=bool(hit))


def vertices(ch, reference, fig):
    for label, points in reference["BothThresholds" if fig == 5 else "regionplot"].items():
        x, y = np.array(points).T
        if fig == 5:
            p = (x-86.708)*.5/(444.7-86.708)
            paper = (233.451-y)/442.502
            paths = schedules(ch, p, 1)
            delta = (paths[label][0]-paper)*442.502
        else:
            p = 10**(-1.5-4*(x-94.65)/(856.72-94.65))
            paper = 10**(-(483.185-y)/15.6995)
            paths = schedules(ch, p)
            delta = np.log10(paths[label][0]/paper)*15.6995
        errors, costs = paths[label]
        for i, q in enumerate(errors):
            chosen = ""
            if fig == 6:
                chosen = min((s for s in paths if paths[s][0][i] <= q), key=lambda s: paths[s][1][i])
            yield dict(sequence=label or "none", p=p[i], paper=paper[i], error=q, delta=q-paper[i],
                       delta_pt=delta[i], passed=bool(abs(delta[i]) <= WIDTH[fig]), cost=costs[i],
                       cheapest=(chosen or "none") if fig == 6 else "")


def steps(paths, reference):
    for mode, segments in reference["DistPlot"].items():
        # Match the actual plotted sequences first. Optimize separately over all permutations.
        labels = ["", "B", "BB", "BBB"] if mode == "pure_B" else ["", *TABLE]
        front = [(s, *paths[s]) for s in labels]
        for i, ((start, end, y), (label, q, cost)) in enumerate(zip(segments, front, strict=True)):
            cost0 = 10**((329.814-y)*3/264.527)
            dy = math.log10(cost/cost0)*264.527/3
            row = dict(mode=mode, sequence=label or "none", paper_cost=cost0, cost=float(cost),
                       cost_delta=cost-cost0, dy_pt=dy, passed_y=abs(dy) <= WIDTH[7])
            if i+1 < len(front):
                x = (end+segments[i+1][0])/2
                goal = 10**(-2-(x-98.647)*22/470.026)
                dx = -math.log10(q/goal)*470.026/22
                row.update(paper_switch=goal, switch=q, switch_delta=q-goal, dx_pt=dx,
                           passed_x=abs(dx) <= WIDTH[7])
            yield row


def optimal_steps(paths):
    """Compare the global lower envelope with the menu used for the mixed curve."""
    menu = {s: paths[s] for s in ["", *TABLE]}
    for label, q, cost in frontier(paths):
        goal = max(1e-25, q)
        shown = min((s for s in menu if menu[s][0] <= goal), key=lambda s: menu[s][1])
        yield dict(sequence=label or "none", error=q, cost=float(cost), goal=goal,
                   figure_menu=shown or "none", figure_menu_cost=float(paths[shown][1]),
                   saving_percent=100*(1-float(cost)/paths[shown][1]))


def plot(output, curves, levels, optimal):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), layout="constrained")
    for ax, rows, title in zip(axes, curves, ("5   One round", "6   Sequences")):
        for label in dict.fromkeys(r["sequence"] for r in rows):
            group = [r for r in rows if r["sequence"] == label]
            x = [r["p"] for r in group]
            line, = ax.plot(x, [r["error"] for r in group], label=label, lw=1.3)
            ax.scatter(x, [r["paper"] for r in group], s=7, edgecolors=line.get_color(),
                       linewidths=.5, facecolors="none")
        ax.set(title=title, xlabel="Input error", ylabel="Output error")
        ax.legend(fontsize=7, ncol=2)
    axes[1].set(xscale="log", yscale="log", xlim=(.032, 3e-6), ylim=(1, 1e-31))
    ax = axes[2]
    for mode in ("pure_B", "mixed"):
        rows = [r for r in levels if r["mode"] == mode]
        for prefix, style in (("", "-"), ("paper_", ":")):
            x = [.1] + [r[prefix+"switch"] for r in rows[:-1]] + [1e-25]
            y = [r[prefix+"cost"] for r in rows]
            ax.step(x, y+[y[-1]], where="post", ls=style, lw=1 if not prefix else 2.5,
                    label=("Paper " if prefix else "Sim. ")+mode)
    x = [.1]+[r["error"] for r in optimal[:-1]]+[1e-25]
    y = [r["cost"] for r in optimal]
    ax.step(x, y+[y[-1]], where="post", color="black", ls="--", lw=1.1, label="All orders")
    ax.set(xscale="log", yscale="log", xlim=(.1, 1e-25), xlabel="Target error",
           ylabel="Inputs per output", title="7   Minimum cost at p = 0.01")
    ax.legend(fontsize=8)
    fig.suptitle("Meier, Eastin & Knill   |   lines: simulation, circles or dotted lines: original plots")
    fig.savefig(output / "comparison.png", dpi=160)
    plt.close(fig)


def compare(reference, output):
    ch, both = channels()
    coeff = {"accept": powers(ch["A"].accepted), "single": powers(ch["A"].wrong),
             "either": powers(both.wrong)}
    grid = np.linspace(0, .5, 501)
    e = ch["A"].step(grid)[1]
    residual = both.step(grid)[1] - (2*e-e**2)
    thresholds = {k: v.threshold() for k, v in ch.items()}
    paths = schedules(ch, .01)
    table = list(table_rows(paths))
    curves = [list(vertices(ch, reference, f)) for f in [5, 6]]
    levels = list(steps(paths, reference))
    optimal = list(optimal_steps(paths))
    for name, rows in zip(("table1", "figure5", "figure6", "figure7", "optimal"),
                          (table, *curves, levels, optimal)):
        with (output / (name+".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot(output, curves, levels, optimal)
    def stats(values, limit):
        return dict(n=len(values), passed=sum(int(abs(v) <= limit) for v in values),
                    max_abs_pt=max(map(abs, values)), tolerance_pt=limit)
    summary = {f"figure{f}": stats([r["delta_pt"] for r in rows], WIDTH[f])
               for f, rows in enumerate(curves, 5)}
    for axis in "xy":
        key = "d"+axis+"_pt"
        summary["figure7_"+axis] = stats([r[key] for r in levels if key in r], WIDTH[7])
    selected = sum(r["sequence"] == r["cheapest"] for r in curves[1])
    max_cost = max(r["cost"] for r in curves[1]+levels)
    goals = {k: next((s, float(c)) for s,q,c in frontier(paths, pure) if q <= 1e-5)
             for k,pure in (("mixed", False), ("pure_B", True))}
    return dict(coefficients=coeff, coefficients_match=coeff == PAPER, thresholds=thresholds,
                correlation_max_excess=float(max(residual)), table_passed=sum(r["passed"] for r in table),
                figure6_optimal=selected, maximum_compared_cost=max_cost, six_round_lower_bound=5**6,
                target_1e_5=goals, global_segments=len(optimal),
                cheaper_segments=sum(r["sequence"] != r["figure_menu"] for r in optimal), **summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="arXiv v1 source tarball (requires PyPDF2 3.0.1)")
    parser.add_argument("--output", type=Path, required=True, help="metrics.json")
    args = parser.parse_args()
    root = args.output.parent
    root.mkdir(exist_ok=True, parents=True)
    ref = extract(args.source) if args.source else json.loads((DATA/"reference.json").read_text())
    if args.source:
        (root/"reference.json").write_text(json.dumps(ref, separators=(",", ":"))+"\n")
    metrics = compare(ref, root)
    args.output.write_text(json.dumps(metrics, indent=2)+"\n")


if __name__ == "__main__":
    main()
