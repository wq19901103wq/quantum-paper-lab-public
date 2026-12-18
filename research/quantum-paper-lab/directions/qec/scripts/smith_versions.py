"""Compare Smith and Smolin's rate and threshold figures across three editions."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import linear_regression

from smith_asymptotic import hx
import smith_rates as rates
import smith_smolin as cats

DATA = Path(__file__).resolve().parents[1] / "results/smith-versions-20261218"
BODY = "qx_over_qz_9"
CAPTION = "qz_over_qx_9"
HALF = rates.STROKE_HALF_WIDTH * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
BASES = ("hashing", "single_5", "5_in_5_baseline")


def record(rows, group, x, source, value, limit, m=None):
    delta = value - source
    rows.append(dict(group=group, x=x, m=m, paper=source, calculated=value, delta=delta,
                     tolerance=limit, passed=abs(delta) <= limit))


def scale(ticks, start, step):
    slope, offset = linear_regression(ticks, [start + i * step for i in range(len(ticks))])
    return lambda x: offset + slope * x


def rate(m, p, direction):
    if direction == CAPTION and p > 0:
        qx, qz = rates.probabilities(p, direction)
        z = (1 - 2 * qz) ** m
        if z < .5:
            # 1 - h2((1-z)/2) can be far below machine epsilon.
            phase = (z * math.atanh(z) + .5 * math.log1p(-z*z)) / math.log(2)
            return (phase - hx(m, qx)) / m
    return rates.repetition_rate(m, p, direction)


def envelope(p, direction, maximum):
    values = [rate(m, p, direction) for m in range(1, maximum + 1)]
    m = 1 + values.index(max(values))
    return m, max(0., values[m-1]), max(0., *values[1:])


def crossings(direction, maximum):
    roots = [rates.bisect_zero(lambda p: rate(m, p, direction))
             for m in range(1, maximum + 1)]
    peak = max(roots)
    return dict(m=roots.index(peak)+1, p=peak, roots=roots,
                hashing=rates.bisect_zero(lambda p: rates.hashing_rate(p, direction)))


def first_figure(ref, rows):
    old, prl = ref["v1"], ref["prl"]
    # v1 draws two different coloured lines. The caption describes the top curve.
    to_p = scale(old["xticks"], .20, .02)
    for (x, blue), (xr, red) in zip(old["blue"], old["red"], strict=True):
        if x != xr:
            raise ValueError("unpaired v1 points")
        p = to_p(x)
        a, b = (.2 * (3439-y)/2728 for y in (blue, red))
        m, best, nontrivial = envelope(p, BODY, 40)
        record(rows, "v1_hash", p, a, max(0., rates.hashing_rate(p, BODY)), .6/2728)
        record(rows, "v1_top", p, max(a, b), best, .6/2728, m)
        record(rows, "v1_red_m2_40", p, b, nontrivial, .6/2728)
    offset, slope = rates.fit_x_ticks()
    for point in rates.paper_coordinates():
        p = offset + slope * int(point["x"])
        a, b = [(rates.Y_ZERO-int(point[key]))*.1/(rates.Y_ZERO-rates.Y_POINT_ONE)
                for key in ("hash_y", "best_y")]
        record(rows, "v2_hash", p, a, max(0., rates.hashing_rate(p, BODY)), HALF)
        for direction in (BODY, CAPTION):
            m, best, _ = envelope(p, direction, 33)
            record(rows, "v2_"+direction, p, b, best, HALF, m)
    to_p = scale(prl["xticks"], .24, .01)
    bottom, top = prl["yticks"][0], prl["yticks"][-1]
    width = .05 * prl["width"] / (top-bottom)
    for style in ("solid", "dashed"):
        for x, y in prl[style]:
            p, value = to_p(x), .1*(y-bottom)/(top-bottom)
            if style == "solid":
                record(rows, "prl_hash", p, value, max(0., rates.hashing_rate(p, BODY)), width)
            else:
                for direction in (BODY, CAPTION):
                    m, best, _ = envelope(p, direction, 33)
                    record(rows, "prl_"+direction, p, value, best, width, m)
    return dict(v1=crossings(BODY, 40), body=crossings(BODY, 33),
                caption=crossings(CAPTION, 33), prl_halfwidth=width)


def second_figure(ref, rows):
    # Compute all physical roots before consulting the earlier text or drawn lines.
    fresh = cats.calculate()
    roots = {r["method"]: r["calculated"] for r in fresh["comparisons"]}
    labels = ref["v1"]["text"]
    for key, number in zip((*BASES, "3_in_19", "5_in_16"), labels, strict=True):
        record(rows, "text", key, number, roots[key], cats.TEXT_TOLERANCE)
    prl = ref["prl"]
    x0, y0, x1, _, _, y1 = prl["frame"]
    def read_p(y):
        return .1892 + .0018 * (y-y0)/(y1-y0)
    for inner, values in ((3, cats.Y3), (5, cats.Y5)):
        for m, (y, (u, v)) in enumerate(zip(values, prl["curves"][str(inner)], strict=True), 1):
            if round(30*(u-x0)/(x1-x0)) != m:
                raise ValueError("PRL vertex out of order")
            value = roots[f"{inner}_in_{m}"]
            for version, target in [("arxiv", cats.paper_probability(y)), ("prl", read_p(v))]:
                record(rows, version+"_vertices", inner, target, value, cats.FIGURE_TOLERANCE, m)
    for key in BASES:
        (_, y), (_, end) = prl["curves"][key]
        if y != end:
            raise ValueError("expected a horizontal reference")
        for version, target in [("arxiv", cats.paper_probability(cats.BASELINE_Y[key])),
                                ("prl", read_p(y))]:
            record(rows, version+"_line_exact", key, target, roots[key], cats.FIGURE_TOLERANCE)
            record(rows, version+"_line_5dp", key, target, round(roots[key], 5),
                   cats.FIGURE_TOLERANCE)
    return fresh["families"]


def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    return {key: dict(total=len(g), passed=sum(r["passed"] for r in g),
                      max_abs=max(abs(r["delta"]) for r in g),
                      within_v2_half=sum(abs(r["delta"]) <= HALF for r in g)
                      if key.startswith("prl_") and key.split("_")[1] in ("hash", "qx", "qz")
                      else None) for key, g in groups.items()}


def calculate():
    src = json.loads((DATA / "reference.json").read_text())
    rows = []
    rates_result = first_figure(src, rows)
    families = second_figure(src, rows)
    return dict(figure1=rates_result, figure2=families, groups=summarize(rows)), rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    result, data = calculate()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
