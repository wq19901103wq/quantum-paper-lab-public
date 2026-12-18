"""Local piecewise-linear geometry of Birnbaum Supplementary Fig. 1."""

import argparse, csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/birnbaum-zz-20261215/comparison.csv"
HALF_WIDTH = 4.17899 / (2 * 5302.13)


def collapse(points):
    b = {}
    for x, y in points:
        b.setdefault(float(x), []).append(float(y))
    return [(x, sum(v) / len(v), min(v), max(v), len(v)) for x, v in sorted(b.items())]


def crossings(points, level, peak_x):
    hits = []
    for p, q in zip(points, points[1:]):
        x, y = p[:2]
        X, Y = q[:2]
        if (y - level) * (Y - level) < 0:
            hits.append(x + (level - y) * (X - x) / (Y - y))
        elif y == level:
            hits.append(x)
    if points[-1][1] == level:
        hits.append(points[-1][0])
    l = [x for x in hits if x < peak_x]
    r = [x for x in hits if x > peak_x]
    if not l or not r:
        raise ValueError("half-height crossings do not bracket peak")
    return max(l), min(r)


def envelope(points):
    h = HALF_WIDTH
    peaklo = max(p[1] - h for p in points)
    peakhi = max(p[1] + h for p in points)
    poss = [i for i, p in enumerate(points) if p[1] + h >= peaklo]
    levels = (peaklo / 2, peakhi / 2)
    seg = []
    for i, (p, q) in enumerate(zip(points, points[1:])):
        if min(p[1], q[1]) - h <= levels[1] and max(p[1], q[1]) + h >= levels[0]:
            seg.append((i, p[0], q[0]))
    left = [s for s in seg if s[0] < max(poss)]
    right = [s for s in seg if s[0] >= min(poss)]
    lc = [
        min((s[1] for s in left), default=None),
        max((s[2] for s in left), default=None),
    ]
    rc = [
        min((s[1] for s in right), default=None),
        max((s[2] for s in right), default=None),
    ]
    width = [rc[0] - lc[1], rc[1] - lc[0]] if None not in lc + rc else None
    return {
        "peak_x_all_domain_node_range": [points[min(poss)][0], points[max(poss)][0]],
        "peak_height_bound": [peaklo, peakhi],
        "half_level_bound": list(levels),
        "left_crossing_segment_union_bound": lc,
        "right_crossing_segment_union_bound": rc,
        "fwhm_necessary_bound": width,
        "interpretation": "necessary conservative bound only",
    }


def width_witness(points, target):
    """Move the top up and the shoulders down, or vice versa.
    Only certify the width if replaying an explicit perturbation succeeds.
    """
    height = max(p[1] for p in points)

    def evaluate(shift):
        curve = [
            (
                x,
                y
                + shift * (1 if y > 0.75 * height else -1 if y > 0.25 * height else 0),
            )
            for x, y, *_ in points
        ]
        x, h = max(curve, key=lambda p: p[1])
        l, r = crossings(curve, h / 2, x)
        return dict(
            shift=shift,
            peak_height=h,
            peak_x=x,
            left=l,
            right=r,
            width=r - l,
            residual=r - l - target,
        )

    a, b = evaluate(-HALF_WIDTH), evaluate(HALF_WIDTH)
    if a["residual"] * b["residual"] > 0:
        return None
    for _ in range(55):
        m = evaluate((a["shift"] + b["shift"]) / 2)
        if abs(m["residual"]) <= 1e-14:
            return m
        if a["residual"] * m["residual"] <= 0:
            b = m
        else:
            a = m
    return None


def peak_metrics(rows):
    src = collapse([(r["x"], r["paper"]) for r in rows])
    mod = collapse([(r["x"], r["computed"]) for r in rows])
    maxima = [
        i
        for i in range(1, len(src) - 1)
        if src[i][1] >= src[i - 1][1] and src[i][1] >= src[i + 1][1]
    ]
    if len(maxima) < 2:
        raise ValueError("expected two interior maxima")
    a, b = sorted(sorted(maxima, key=lambda i: src[i][1], reverse=True)[:2])
    valley = min(range(a, b + 1), key=lambda i: src[i][1])
    out = []
    for side, (lo, hi) in zip(("left", "right"), ((0, valley + 1), (valley, len(src)))):
        s, m = src[lo:hi], mod[lo:hi]
        sp = max(s, key=lambda p: p[1])
        mp = max(m, key=lambda p: p[1])
        sl, sr = crossings(s, sp[1] / 2, sp[0])
        ml, mr = crossings(m, mp[1] / 2, mp[0])
        paper = dict(
            height=sp[1], peak_x=sp[0], half_left=sl, half_right=sr, fwhm=sr - sl
        )
        model = dict(
            height=mp[1], peak_x=mp[0], half_left=ml, half_right=mr, fwhm=mr - ml
        )
        out.append(
            dict(
                side=side,
                paper_local_reading=paper,
                model_fixed_reference=model,
                model_minus_reading={k: model[k] - v for k, v in paper.items()},
                width_only_witness=width_witness(s, mr - ml),
                vertical_error_necessary_bound=envelope(s),
            )
        )
    return dict(
        half_line_width_transmission_units=HALF_WIDTH,
        input_T_rows=len(rows),
        unique_x=len(src),
        duplicate_x=[
            dict(x=x, count=n, min=mn, max=mx, mean=y)
            for x, y, mn, mx, n in src
            if n > 1
        ],
        peaks=out,
        paper_peak_spacing=out[1]["paper_local_reading"]["peak_x"]
        - out[0]["paper_local_reading"]["peak_x"],
        model_peak_spacing=out[1]["model_fixed_reference"]["peak_x"]
        - out[0]["model_fixed_reference"]["peak_x"],
        interpolation="adjacent unique-x points only; local comparison, dash gaps not distinguished",
        units="x: original dimensionless detuning; T and peak height: dimensionless",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    with SOURCE.open(encoding="utf-8", newline="") as f:
        rows = [
            dict(
                x=float(r["x"]), paper=float(r["paper"]), computed=float(r["computed"])
            )
            for r in csv.DictReader(f)
            if r["quantity"] == "T"
        ]
    if len(rows) != 344:
        raise ValueError(f"expected 344 T rows, got {len(rows)}")
    result = peak_metrics(rows)
    if result != peak_metrics(rows[::-1]):
        raise ValueError("row reversal changed result")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "side",
                "metric",
                "paper_local_reading",
                "model_fixed_reference",
                "model_minus_reading",
            ]
        )
        for p in result["peaks"]:
            for k, v in p["paper_local_reading"].items():
                w.writerow(
                    [
                        p["side"],
                        k,
                        v,
                        p["model_fixed_reference"][k],
                        p["model_minus_reading"][k],
                    ]
                )


if __name__ == "__main__":
    main()
