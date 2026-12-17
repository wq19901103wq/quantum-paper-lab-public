"""Replay shared Catmull–Rom grids for the later Shor–Smolin Fig. 3 vertices."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from cat_capacity import single_rate

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/shor-smolin-20261217"
STARTS = {1: 8108, 3: 8099, 5: 8097, 7: 8098}
FIRST_COUNTS = {1: 16, 3: 10, 5: 10, 7: 6}
F_STEP = 0.0001
SAMPLES = 256
HALF_WIDTH = 2
RULES = ("ordinary_python_round", "limited_python_round",
         "limited_half_down", "limited_1_32_half_down")


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def knot(k, n):
    """One shared-grid control point; all y values come from the yield model."""
    f = n / 10000
    rate = single_rate(k, f)
    x = math.floor(572 + (n - 8095) * 1461 / 55 + 0.5)
    if rate <= 0:
        y = 19087
    else:
        y = math.floor(601 - 348.8 * (1 + math.log10(rate)) + 0.5)
    return (x, y, f, rate)


def limited_scale(a, b, c, d):
    a, b, c, d = (p[:2] for p in (a, b, c, d))
    chord = math.dist(b, c)
    long_tangent = max(math.dist(a, c), math.dist(b, d))
    return min(0.5, 1.5 * chord / long_tangent) if long_tangent else 0.5


def catmull(a, b, c, d, t, scale=0.5):
    # Equivalent Hermite form; scale shortens both endpoint tangents equally.
    out = []
    for u, v, w, z in zip(a[:2], b[:2], c[:2], d[:2]):
        value = (v + (w-v)*t*t*(3-2*t)
                 + scale*t*(1-t)*((1-t)*(w-u)-t*(z-v)))
        out.append(value)
    return tuple(out)


def half_down(value):
    return math.ceil(value - 0.5)


def quantize(value, rule):
    if rule == "limited_1_32_half_down":
        value = half_down(value * 32) / 32
        return half_down(value)
    if rule in ("limited_half_down",):
        return half_down(value)
    return int(round(value))


def sample_segment(a, b, c, d, rule):
    scale = limited_scale(a, b, c, d) if rule.startswith("limited") else 0.5
    return [(j, tuple(quantize(v, rule) for v in catmull(a, b, c, d, j/SAMPLES, scale)))
            for j in range(1, SAMPLES + 1)]


def match(targets, candidates, radius):
    """Longest strictly increasing sequence of matches, one per target at most."""
    index = defaultdict(list)
    for j, (_, point) in enumerate(candidates):
        index[point].append(j)
    paths = [(-1, {})]
    for ordinal, (x, y) in enumerate(targets):
        options = [j for dx in range(-radius, radius+1)
                   for dy in range(-radius, radius+1) if dx*dx+dy*dy <= radius**2
                   for j in index.get((x+dx, y+dy), ())]
        if not options:
            continue
        options.sort()
        for count in range(len(paths)-1, -1, -1):
            last, path = paths[count]
            j = next((i for i in options if i > last), None)
            if j is not None:
                if count+1 == len(paths):
                    paths.append((j, {**path, ordinal:j}))
                elif j < paths[count+1][0]:
                    paths[count+1] = (j, {**path, ordinal:j})
    return paths[-1][1]


def analyze():
    original = read_csv(ARCHIVE / "figure.csv")
    baseline = dict(passed=sum(r["within"] == "True" for r in original),
                    total=len(original), changed=False)
    points = read_csv(ARCHIVE / "figure-points.csv")
    observed = {k: [(int(float(r["x"])), int(float(r["y"]))) for r in points
                    if int(r["k"]) == k] for k in STARTS}
    first = {k: observed[k][:FIRST_COUNTS[k]] for k in STARTS}
    later = {k: observed[k][FIRST_COUNTS[k]:] for k in STARTS}
    curves = {k:[knot(k, n) for n in range(start-1, 8151)] for k,start in STARTS.items()}
    scales, all_counts, point_records = {}, {}, []
    for rule in RULES:
        counts = {}
        for k, controls in curves.items():
            if controls[1][:2] != first[k][-1]:
                raise ValueError("start knot mismatch")
            candidates = []
            scales[k] = limited_scale(*controls[:4])
            for i in range(1, len(controls)-1):
                a, b, c = controls[i-1:i+2]
                d = controls[min(i+2, len(controls)-1)]
                candidates.extend(sample_segment(a, b, c, d, rule))
            targets = later[k]
            exact = match(targets, candidates, 0)
            close = match(targets, candidates, HALF_WIDTH)
            counts[k] = dict(exact=len(exact), within_half_width=len(close), total=len(targets))
            old = [r for r in original if int(r["k"]) == k][FIRST_COUNTS[k]:]
            for j, (x,y) in enumerate(targets):
                row = old[j]
                if (float(row["x"]),float(row["y"])) != (x,y):
                    raise ValueError("different point order")
                pos = exact.get(j)
                near = close.get(j)
                point_records.append(dict(rule=rule, k=k, index_in_curve=j+FIRST_COUNTS[k],
                    x=x, y=y, paper_rate=row["paper"], model_rate=row["local"],
                    rate_delta=row["delta"], within_original=row["within"],
                    exact_index=pos, half_width_index=near,
                    distance_at_half_width_match=math.dist((x,y), candidates[near][1])
                        if near is not None else None))
        all_counts[rule] = counts
    return {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Fig. 3, PDF p.13",
        "scope": "later vertices on odd-k solid curves only; diagnostic, not paper pass",
        "model": "D=(1-S)/k from scripts/cat_capacity.py single_rate; modeled rate generates all knot y values",
        "control_grid": {"f_start_index": STARTS, "step_f": F_STEP,
                         "x_rule": "round half up: 572 + (n-8095)*1461/55",
                         "y_rule": "round half up: 601 - 348.8*(1+log10(rate)); nonpositive rate maps outside plot",
                         "samples_per_segment": SAMPLES,
                         "limiter": "s=min(1/2, 1.5*|C-B|/max(|C-A|,|D-B|)); multiply both tangents by s"},
        "observed_counts": {k: len(observed[k]) for k in STARTS},
        "first_segment_counts": {k: len(first[k]) for k in STARTS},
        "later_targets": {k: len(later[k]) for k in STARTS},
        "rules": all_counts,
        "first_later_segment_scales": scales,
        "baseline_prior_figure_tally": baseline,
        "match_records": point_records,
        "limitations": ["The limiter, common grid origin and 1/32 intermediate quantization are geometric hypotheses; original author plotting implementation is unknown.",
                        "Half-width matches are coordinate tolerance diagnostics, not exact vertex recovery.",
                        "The 609/832 prior criterion is unchanged; diagnostic counts are not added to it."]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows = result.pop("match_records")
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                           encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        fields = list(rows[0])
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
