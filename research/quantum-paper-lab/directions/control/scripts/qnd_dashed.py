"""Kimble Fig. 4. Physical spectra and a separate check of log plot scales."""
import argparse
import csv
import json
from math import exp, log, sqrt, sinh
from pathlib import Path

from qnd_optics import fig4_curve
from qnd_source import OLD, SOURCE, k

TOL = 0.03
ONE = exp(-2)
CASES = ("printed", "R1", "axes", "R1_axes")
LINES = (4757, 4746, 4766, 4740, 4770, 4861, 4744, 4768, 4745, 4767, 4780)
LAYER = SOURCE.parents[1] / "qnd-layer-20261216/metrics.json"


def amplitude(x, curve, s):
    if curve == "SQL":
        return 1/x
    if curve != "fixed":
        return fig4_curve(x, curve, s=s)
    coupling = k(x)
    return sqrt(s*(1+coupling)**2 + (1-coupling)**2/s)/(2*sqrt(coupling)*x)


def compare(path, axes):
    a, b, c, d = axes
    rows = []
    with path.open() as stream:
        for i, point in enumerate(csv.DictReader(stream), 2):
            if point.get("figure", "4") != "4":
                continue
            mode = point["curve"]
            x, y = float(point["x"]), float(point["paper"])
            u = exp((log(x)-a)/b)
            row = dict(line=int(point.get("eps_line", i)), curve=mode, x=x, paper=y)
            for name, s, warp in zip(CASES, (.1, ONE, .1, ONE), (False, False, True, True)):
                value = amplitude(u if warp else x, mode, s)
                if warp:
                    value = exp(c)*value**d
                row[name] = value
                row[name+"_delta"] = value-y
                row[name+"_relative"] = value/y-1
            rows.append(row)
    return rows


def summary(rows, name):
    key = name+"_relative"
    worst = max(rows, key=lambda r: abs(r[key]))
    return dict(total=len(rows), passed=sum(abs(r[key]) <= TOL for r in rows),
                max_relative=abs(worst[key]), line=worst["line"], x=worst["x"],
                paper=worst["paper"], value=worst[name], delta=worst[name+"_delta"])


def paired(rows, base, squeezed):
    # At equal EPS abscissas the squared ratio cancels K and SQL.
    by_x = {r["x"]: r["paper"] for r in rows if r["curve"] == base}
    ratios = [(r["paper"]/by_x[r["x"]])**2 for r in rows
              if r["curve"] == squeezed and r["x"] in by_x]
    f = ((1+TOL)/(1-TOL))**2
    return dict(count=len(ratios), minimum=min(ratios), maximum=max(ratios),
                allowed=[max(ratios)/f, min(ratios)*f])


def envelope(lo, hi, s, S):
    # log A = log(s + (s+1/s)*sinh(log(K)/2)^2)/2 - log x
    def term(u):
        return sinh(log(k(exp(u)))/2)**2
    left, right = term(lo), term(hi)
    low = 0 if lo <= 0 <= hi else min(left, right)
    return (.5*log(s+(S+1/S)*low)-hi-1e-10,
            .5*log(S+(s+1/s)*max(left, right))-lo+1e-10)


def exclude(points, s_range, tolerance=TOL, dx=0., dy=0.):
    """Bound vertical slope from ratios to the valley. No optimization."""
    center = points[0]
    margin = log((1+tolerance)/(1-tolerance)) + 2*dy
    offsets = [(log(r["x"]/center["x"]), log(r["paper"]/center["paper"]))
               for r in points[1:]]
    left = max(h for h, v in offsets if h < 0 and v > margin)
    right = min(h for h, v in offsets if h > 0 and v > margin)
    # For 0.08 <= s <= 0.16, log x_min lies between 0 and 0.05.
    # log x_true = u + t log(x_plot/x_center).
    if not .08 <= s_range[0] <= s_range[1] <= .16:
        raise ValueError("outside minimum bracket")
    stack = [((-10*(right+2*dx), .05-10*(left-2*dx)), (.1, 10.), tuple(s_range))]
    checked = 0
    while stack:
        box = stack.pop()
        checked += 1
        (u, U), (t, T), (s, S) = box
        low, high = envelope(u, U, s, S)
        lower, upper = 0., float("inf")
        for h, v in offsets:
            if v <= margin:
                continue
            # Each relative log-frequency has uncertainty at most 2*dx.
            l, m = envelope(u+min(h*t, h*T)-2*T*dx, U+max(h*t, h*T)+2*T*dx, s, S)
            if m <= low:
                break
            lower = max(lower, (v-margin)/(m-low))
            if l > high:
                upper = min(upper, (v+margin)/(l-high))
            if lower > upper:
                break
        else:
            widths = [scale*(b-a) for (a,b), scale in zip(box, (5, 1, 8))]
            if max(widths) < 1e-7 or checked >= 300000:
                return dict(excluded=False, boxes=checked, unresolved=box)
            j = widths.index(max(widths))
            a, b = box[j]
            mid = (a+b)/2
            for half in ((a, mid), (mid, b)):
                stack.append(box[:j]+(half,)+box[j+1:])
    return dict(excluded=True, boxes=checked)


def run(output):
    params = json.loads(LAYER.read_text())["comparisons"]["R1_xy"]["parameters"]
    result = dict(tolerance=TOL, layer=params, status_scope="execution", paper_reproduced=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        for dataset, path in (("eps", SOURCE), ("pdf", OLD)):
            rows = compare(path, params[:4])
            if dataset == "eps":
                writer = csv.DictWriter(stream, ["dataset", *rows[0]], lineterminator="\n")
                writer.writeheader()
            writer.writerows(dict(dataset=dataset, **row) for row in rows)
            result[dataset] = {}
            for curve in ("fixed", "others", "SQL", "conv", "si", "vo", "sv"):
                selected = [r for r in rows if (r["curve"] != "fixed" if curve == "others"
                                                else r["curve"] == curve)]
                result[dataset][curve] = {n: summary(selected, n) for n in CASES}
            if dataset == "eps":
                pairs = [paired(rows, "conv", "si"), paired(rows, "vo", "sv")]
                bounds = [max(p["allowed"][0] for p in pairs), min(p["allowed"][1] for p in pairs)]
                source = {r["line"]: r for r in rows}
                points = [source[i] for i in LINES]
                result.update(pairs=pairs, allowed=bounds, lines=LINES,
                              printed_check=exclude(points, [.1, .1]),
                              paired_check=exclude(points, bounds))
                # Both axes span two decades. Vary EPS vertices, not axis anchors.
                radius = .0005
                dx = 2*log(10)*radius/(455.624-216.8252)
                dy = 2*log(10)*radius/(487.9536-363.9834)
                # |d log A / d log x| <= 3 for the four reference curves.
                # Each log squared ratio contains two independent amplitudes.
                slack = exp(4*(3*dx+dy))
                wide = [bounds[0]/slack, bounds[1]*slack]
                result["coordinate_check"] = dict(
                    eps_radius=radius, log_x_radius=dx, log_y_radius=dy, allowed=wide,
                    **exclude(points, wide, dx=dx, dy=dy))
                # Post hoc resolution of the archived layer fit, not the paper tolerance.
                result["shape_checks"] = [
                    dict(tolerance=.00032, s_range=interval, **exclude(points, interval, .00032))
                    for interval in ((.08, .135), (.1357, .16))]
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    run(cli.parse_args().output)
