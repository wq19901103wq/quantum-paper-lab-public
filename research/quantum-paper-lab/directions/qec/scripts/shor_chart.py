"""Shor & Smolin v2: test a shared rendering grid against Fig. 3 and Table II."""
import argparse
import csv
from fractions import Fraction as F
from itertools import groupby
import json
import math
from pathlib import Path
import re

import shor_dashes as strokes
import shor_display
import shor_grid_conflict as grids
import shor_smolin as model
import shor_smolin_figure as fig
import shor_tail as bounds
from shor_spline import HALF_WIDTH, knot, read_csv

ARCHIVE = fig.ARCHIVE.parents[1] / "shor-chart-20261219"
STEP = F(1, 10000)
SOLIDS = (1, 3, 5, 7)


def extract(eps):
    """Pick start and end of each actual stroked path, before frame clipping."""
    archive = [(int(r["k"]), float(r["x"]), float(r["y"])) for r in read_csv(fig.ARCHIVE)]
    if list(fig.points(eps)) != archive:  # checks the source SHA as well
        raise ValueError("unexpected Fig. 3 points")
    paths = re.findall(r"(\d+ \d+ M\n(?:\d+ \d+ L\n)+)(CM|cp)", eps.read_text("latin1"))
    joins = {}
    for k, (op, group) in enumerate(groupby(paths, key=lambda pair: pair[1]), 1):
        if op != "CM":
            continue
        nodes = []
        for path, _ in group:
            lines = path.splitlines()
            a, b = (tuple(map(int, line.split()[:2])) for line in (lines[0], lines[-1]))
            if not nodes:
                nodes.append(a)
            elif a != nodes[-1]:
                raise ValueError("broken path")
            nodes.append(b)
        joins[k] = nodes
    return joins


def step_interval(nodes):
    """Assume one segment per f interval and an exact right endpoint."""
    if nodes[-1][0] != 2033:
        raise ValueError("right anchor")
    pitch = F(55, 10000 * 1461)
    spans = [(2033 - x, i) for i, (x, _) in enumerate(reversed(nodes)) if i]
    return (max((d - F(1, 2))*pitch/i for d, i in spans),
            min((d + F(1, 2))*pitch/i for d, i in spans))


def evaluate_nodes(joins):
    rows, ranges = [], {}
    for k in SOLIDS:
        nodes = joins[k]
        ranges[k] = list(map(float, step_interval(nodes)))
        start = next(n for n in range(8095, 8151) if model.yield_rate(k, n/10000) > 0)
        for n, (x, y) in zip(range(start-1, 8151), nodes, strict=True):
            rate = model.yield_rate(k, n/10000)
            u = 572 + (n-8095)*1461/55
            v = 601 - 348.8*(1+math.log10(rate)) if rate > 0 else 19087
            observed = 10**(-1-(y-601)/348.8) if rate > 0 else None
            rows.append(dict(k=k, f=n/10000, paper_x=x, paper_y=y, dx=u-x, dy=v-y,
                             paper_rate=observed, model_rate=rate,
                             delta=rate-observed if observed is not None else None,
                             matched=abs(u-x) <= .5 and abs(v-y) <= .5))
    return rows, ranges


def ordered(k, targets, outside):
    line = strokes.polyline(k, outside=outside)
    previous = -1
    for point, result in zip(targets, strokes.analyze(line, targets), strict=True):
        distance, *_, pos = result
        if pos is not None:
            i = min(int(pos), len(line)-2)
            q = tuple(a+(pos-i)*(b-a) for a, b in zip(line[i], line[i+1]))
            if pos <= previous or math.dist(point, q) > HALF_WIDTH+1e-8:
                raise ArithmeticError("invalid ordered projection")
            previous = pos
        yield distance, pos


def compare_paths():
    rows, stats = [], {}
    points = read_csv(fig.ARCHIVE)
    for k in range(1, 8):
        targets = [(float(r["x"]), float(r["y"])) for r in points if int(r["k"]) == k]
        group = []
        for (x, y), (distance, pos), (_, alt) in zip(
                targets, ordered(k, targets, True), ordered(k, targets, False), strict=True):
            _, _, _, f, paper, value, delta, _, same = fig.compare(k, x, y)
            group.append(dict(k=k, x=x, y=y, f=f, paper_rate=paper, model_rate=value,
                              delta=delta, same_x=same, nearest=distance, position=pos,
                              ordered=pos is not None, no_outside=alt is not None))
        stats[k] = {key: sum(r[key] for r in group) for key in ("same_x", "ordered", "no_outside")}
        stats[k].update(count=len(group), max_nearest=max(r["nearest"] for r in group))
        rows.extend(group)
    return rows, stats


def thresholds():
    rows, diff = [], 0.
    for k, paper in model.TABLE_II:
        rates = {n: model.yield_rate(k, n/10000) for n in range(8095, 8151)}
        diff = max(diff, *(abs(r-knot(k, n)[3]) for n, r in rates.items()))
        n = next(n for n, rate in rates.items() if rate > 0)
        a, b = (n-1)*STEP, n*STEP
        root = model.threshold(k)
        if not (bounds._sign_interval(k, a)[0] > 0 and bounds._sign_interval(k, b)[1] < 0
                and float(a) < root < float(b)):
            raise ArithmeticError("unconfirmed bracket")
        left, right = rates[n-1], rates[n]
        secant = float(a) - left*float(STEP)/(right-left)
        rows.append(dict(k=k, paper=paper, root=root, delta=root-paper,
                         passed=abs(root-paper) <= model.TOLERANCE, lower=float(a), upper=float(b),
                         lower_rate=left, upper_rate=right, secant=secant, secant_delta=secant-paper,
                         printed_in_bracket=float(a) <= paper <= float(b)))
    if diff > 1e-12:
        raise ArithmeticError("independent yield calculations disagree")
    return rows, diff


def fixed_fraction():
    """Exact exclusion for G (first strictly positive sample), Q=G-lambda*h."""
    data = grids.read()  # f in units of 1e-6 relative to .81
    err = grids.EPS
    a, ra = data[5]
    b, rb = data[14]
    min_h = data[6][0] - 50 - data[6][1] - err
    cap = (b-a+100) / min_h
    failures = {}
    for n in range(1, math.ceil(cap)):
        options = {}
        for k, (p, x) in data.items():
            if not a <= p <= b:
                continue
            # Q_j must round to p. Also G_(j-1) must not exceed row k's root.
            options[k] = [j for j in range(n+1)
                          if abs(a+(b-a)*F(j, n)-p) < 100
                          and (j == 0 or ra+(rb-ra)*F(j-1, n)-err <= x+err)]
        missing = [k for k, js in options.items() if not js]
        if missing:
            failures[n] = dict(no_index=missing)
        else:
            # Two different printed values cannot both occupy one index.
            pair = next(((i, j) for i, u in options.items() for j, v in options.items()
                         if data[i][0] < data[j][0] and min(u) >= max(v)), None)
            if not pair:
                raise ArithmeticError(f"unresolved N={n}")
            failures[n] = dict(conflict={k: options[k] for k in pair})
    hits = grids.check_grid(data, grids.GRIDS[0])
    if len(hits) != len(data)-1:
        raise ArithmeticError("missing lower bound")
    return dict(root_error_f=1e-12, step_lower_bound_f=float(min_h/10**6),
                strict_cap=float(cap), excluded=failures, witness_hits=hits, maximum=len(hits))


def save_csv(path, rows):
    with path.open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eps", type=Path, help="sschart.eps from quant-ph/9604006v2")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(parents=True, exist_ok=True)
    if args.eps:
        joins = extract(args.eps)
    else:
        source = read_csv(ARCHIVE/"junctions.csv")
        joins = {k: [(int(r["x"]), int(r["y"])) for r in source if int(r["k"]) == k]
                 for k in SOLIDS}
    nodes, ranges = evaluate_nodes(joins)
    table, diff = thresholds()
    paths, curves = compare_paths()
    printed, inference = shor_display.analyze()
    metrics = dict(paper="quant-ph/9604006v2", eps_sha256=fig.EPS,
                   inferred="Fig. 3: 1e-4 and limited spline. Table II: 6e-5, phase 1e-5 and ties to even. Not author confirmed.",
                   table_display=inference, step_intervals=ranges, max_rate_difference=diff,
                   positive_nodes=sum(r["matched"] and r["model_rate"] > 0 for r in nodes),
                   predecessors=sum(r["matched"] and r["model_rate"] <= 0 for r in nodes),
                   figure=curves, table_matches={col: sum(abs(r[col]-r["paper"]) <= model.TOLERANCE
                                                        for r in table)
                                               for col in ("root", "lower", "upper", "secant")},
                   in_bracket=sum(r["printed_in_bracket"] for r in table),
                   max_secant_error=max(abs(r["root"]-r["secant"]) for r in table),
                   half_up_fixed_fraction=fixed_fraction())
    metrics["paper_reproduced"] = (inference["matched"] == len(table) == 14
        and len(paths) == sum(g["ordered"] for g in curves.values()) == 832
        and len(nodes) == 206 and all(r["matched"] for r in nodes))
    save_csv(out/"display.csv", printed)
    save_csv(out/"junctions.csv", [dict(k=k, x=x, y=y) for k in SOLIDS for x, y in joins[k]])
    save_csv(out/"nodes.csv", nodes)
    save_csv(out/"figure.csv", paths)
    save_csv(out/"comparison.csv", table)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False, default=str)+"\n")


if __name__ == "__main__":
    main()
