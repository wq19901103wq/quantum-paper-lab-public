#!/usr/bin/env python3
"""Takeno Fig.3: gain constraints and three fixed threshold estimators."""

import argparse
import csv
import json
import math
from pathlib import Path
import takeno_gain as gain
import takeno_squares as sq

K = 2 * math.pi
MEASURED_X = 1 - 1 / math.sqrt(18.7)
BISECTIONS = 100
GRID = 41
SWEEPS = 40


def estimate(xs):
    ps = sq.P
    gs = [1 / (1 - x) ** 2 for x in xs]
    a = [math.sqrt(p) for p in ps]
    thresholds = [p / x**2 for p, x in zip(ps, xs)]
    lo, hi = 1 / math.sqrt(max(thresholds)), 1 / math.sqrt(min(thresholds))

    def score(z):
        return sum(
            v * ((1 - v * z) ** -5 - g * (1 - v * z) ** -3) for v, g in zip(a, gs)
        )

    for _ in range(BISECTIONS):
        mid = (lo + hi) / 2
        if score(mid) > 0:
            hi = mid
        else:
            lo = mid
    return [
        (sum(ps) / sum(v * x for v, x in zip(a, xs))) ** 2,
        sum(thresholds) / len(ps),
        ((lo + hi) / 2) ** -2,
    ]


def certify(xs, threshold, budget=100000):
    """Prove one global minimum in z=1/sqrt(t), 0<z<1/sqrt(150).

    Outside individual zero crossings every score term has the same sign.
    Inside: interval score excludes zeros, or positive interval curvature
    makes the score strictly increasing. The retained intervals must form
    one connected region containing the reported stationary point.
    """
    a = [math.sqrt(p) for p in sq.P]
    gs = [1 / (1 - x) ** 2 for x in xs]
    zeros = [x / v for x, v in zip(xs, a)]
    stack = [(math.nextafter(min(zeros), 0.0), math.nextafter(max(zeros), math.inf))]
    retained, count = [], 0
    while stack and count < budget:
        lo, hi = stack.pop()
        count += 1
        ul = [1 - v * hi for v in a]
        uh = [1 - v * lo for v in a]
        lower = sum(v * (h**-5 - g * l**-3) for v, g, l, h in zip(a, gs, ul, uh))
        upper = sum(v * (l**-5 - g * h**-3) for v, g, l, h in zip(a, gs, ul, uh))
        padding = 2e-13 * sum(v * (l**-5 + g * l**-3) for v, g, l in zip(a, gs, ul))
        if lower > padding or upper < -padding:
            continue
        curvature = sum(
            v * v * (5 * h**-6 - 3 * g * l**-4) for v, g, l, h in zip(a, gs, ul, uh)
        )
        cp = 2e-13 * sum(
            v * v * (5 * l**-6 + 3 * g * l**-4) for v, g, l in zip(a, gs, ul)
        )
        if curvature > cp:
            slo = sum(v * (h**-5 - g * h**-3) for v, g, h in zip(a, gs, uh))
            shi = sum(v * (l**-5 - g * l**-3) for v, g, l in zip(a, gs, ul))
            pad = 2e-13 * sum(v * (l**-5 + g * l**-3) for v, g, l in zip(a, gs, ul))
            if slo - pad <= 0 <= shi + pad:
                retained.append((lo, hi))
        else:
            mid = (lo + hi) / 2
            stack.extend(((lo, mid), (mid, hi)))
    merged = sq.merge(retained)
    z = 1 / math.sqrt(threshold)
    return dict(
        global_unique=not stack
        and len(merged) == 1
        and merged[0][0] <= z <= merged[0][1],
        boxes=count,
        unresolved_boxes=len(stack),
        increasing_score_regions=merged,
    )


def select(bounds):
    def candidate(v):
        xs = [lo + (hi - lo) * q for (lo, hi), q in zip(bounds, v)]
        ts = estimate(xs)
        return sum((t - 180) ** 2 for t in ts), xs, ts

    v = [0.5] * 9
    best, xs, ts = candidate(v)
    for sweep in range(SWEEPS):
        changed = False
        for i in range(9):
            if i == 5:
                continue
            for j in range(GRID):
                trial = v.copy()
                trial[i] = j / (GRID - 1)
                score, xx, tt = candidate(trial)
                if score < best:
                    best, xs, ts, v = score, xx, tt, trial
                    changed = True
        if not changed:
            break
    return xs, ts, dict(objective=best, sweeps=sweep + 1, grid=GRID)


def loss_fit(points, xs, use_gain):
    """OLS normal equations with box constraints on nine intracavity losses."""
    axis = xs if use_gain else [math.sqrt(p / 180) for p in sq.P]
    line = [0.00249 + 0.00222 * u for u in axis]
    boxes = []
    for point, x in zip(points, xs):
        intervals = sq.allowed(x, 0, K, point["paper_db"], upper=0.01)["common"]
        if len(intervals) != 1:
            return None
        boxes.append(intervals[0] if point["power_mw"] != 100 else [0.0038, 0.0038])

    # At fixed sum, allocating slack to the smallest x first minimizes
    # sum(x L). Reverse order maximizes it. Interpolation fills the interval.
    def extreme(reverse):
        ls = [b[0] for b in boxes]
        extra = sum(line) - sum(ls)
        for i in sorted(range(9), key=axis.__getitem__, reverse=reverse):
            d = min(max(0.0, extra), boxes[i][1] - ls[i])
            ls[i] += d
            extra -= d
        return ls, extra

    low, extra = extreme(False)
    high, _ = extreme(True)
    moment = lambda values: sum(x * y for x, y in zip(axis, values))
    a, b = moment(low), moment(high)
    result = dict(
        feasible=False,
        remaining_mass=extra,
        target_moment=moment(line),
        moment_bounds=[a, b] if abs(extra) < 1e-12 else None,
    )
    if abs(extra) > 1e-12 or not a <= moment(line) <= b:
        return result
    weight = (moment(line) - a) / (b - a) if a < b else 0.0
    losses = [l + weight * (h - l) for l, h in zip(low, high)]
    mean = sum(axis) / 9
    slope = (moment(losses) - mean * sum(losses)) / sum((u - mean) ** 2 for u in axis)
    offset = sum(losses) / 9 - slope * mean
    residuals = [
        [v - y for v, y in zip(sq.spectrum(x, l, K), pt["paper_db"])]
        for pt, x, l in zip(points, xs, losses)
    ]
    worst = max(abs(v) for pair in residuals for v in pair)
    good = (
        abs(offset - 0.00249) < 1e-10
        and abs(slope - 0.00222) < 1e-10
        and worst <= sq.TOL + 1e-10
    )
    result.update(
        feasible=good,
        intercept=offset,
        slope=slope,
        losses=losses,
        residuals_db=residuals,
        max_abs_db=worst,
    )
    return result


def loss_diagnostic(points):
    start = [pt["x"] for pt in points]
    mid = [
        sum(pt["projection"]["x_inner_extrema"]) / 2
        if pt["power_mw"] != 100
        else MEASURED_X
        for pt in points
    ]
    results = {}
    for name, use_gain in [("caption", False), ("gain", True)]:
        row = results[name] = dict(
            fixed=loss_fit(points, start, use_gain), compatible=False
        )
        for j in range(101):
            xs = [x + (m - x) * j / 100 for x, m in zip(start, mid)]
            ts = estimate(xs)
            if not all(178 <= v <= 182 for v in ts):
                continue
            fit = loss_fit(points, xs, use_gain)
            if fit and fit["feasible"] and certify(xs, ts[2])["global_unique"]:
                row.update(compatible=True, percent=j, thresholds_mw=ts, x=xs, fit=fit)
                break
    return results


def run():
    points, bounds = [], []
    for p, sy, ay in zip(sq.P, sq.YS, sq.YA):
        paper = [-10 + (1968 - y - 14) * 32 / 1693 for y in (sy, ay)]
        projection = gain.project(paper, K, 0.01)
        if not projection["converged"]:
            raise RuntimeError("gain projection budget exhausted")
        lo, hi = projection["x_inner_extrema"]
        if p == 100:
            lo = hi = MEASURED_X
        bounds.append((lo, hi))
        points.append(dict(power_mw=p, paper_db=paper, projection=projection))
    xs, ts, search = select(bounds)
    rows = []
    feasible = True
    for pt, x in zip(points, xs):
        p, paper = pt["power_mw"], pt["paper_db"]
        parts = sq.allowed(x, 0, K, paper, upper=0.01)["common"]
        loss = 0.0038 if p == 100 else (sum(parts[0]) / 2 if parts else None)
        if loss is None:
            raise RuntimeError("candidate has no common loss")
        db = sq.spectrum(x, loss, K)
        residual = [v - w for v, w in zip(db, paper)]
        ok = all(abs(v) <= sq.TOL + 1e-10 for v in residual)
        feasible &= ok
        pt.update(
            x=x,
            gain=1 / (1 - x) ** 2,
            loss=loss,
            db=list(db),
            residual_db=residual,
            within=ok,
            equivalent_threshold_mw=p / x**2,
        )
        for branch, ref, value in zip(("s", "a"), paper, db):
            rows.append(
                dict(
                    power_mw=p,
                    branch=branch,
                    gain=pt["gain"],
                    loss=loss,
                    paper_db=ref,
                    calculated_db=value,
                    delta_db=value - ref,
                    tolerance_db=sq.TOL,
                    within=abs(value - ref) <= sq.TOL + 1e-10,
                )
            )
    fit = []
    for name, t in zip(
        ("x_origin_ls", "mean_individual_threshold", "direct_gain_ls"), ts
    ):
        if name == "x_origin_ls":
            residual = [x - math.sqrt(p / t) for x, p in zip(xs, sq.P)]
            unit = "x"
        elif name == "mean_individual_threshold":
            residual = [p / x**2 - t for p, x in zip(sq.P, xs)]
            unit = "mW"
        else:
            residual = [
                1 / (1 - x) ** 2 - (1 - math.sqrt(p / t)) ** -2
                for p, x in zip(sq.P, xs)
            ]
            unit = "gain"
        fit.append(
            dict(
                estimator=name,
                threshold_mw=t,
                paper_mw=180,
                delta_mw=t - 180,
                within_178_182=178 <= t <= 182,
                residual_unit=unit,
                residuals=residual,
                sum_squared_residuals=sum(r * r for r in residual),
            )
        )
    outer = [pt["projection"]["x_outer_hull"] for pt in points]
    outer[5] = [MEASURED_X] * 2
    ranges = [estimate([b[i] for b in outer])[:2] for i in (1, 0)]
    certificate = certify(xs, ts[2])
    accepted = (
        feasible
        and all(f["within_178_182"] for f in fit)
        and certificate["global_unique"]
    )
    return dict(
        source="quant-ph/0702139v1 Fig.3; OptExp_9dB_rev.tex 238–243",
        source_sha256=sq.SHA,
        diagnostic_only=True,
        training_steps=0,
        tolerance_db=sq.TOL,
        frequency_coefficient=K,
        phase_degrees=1.5,
        loss_domain=[0, 0.01],
        measured_100mw=dict(gain=18.7, loss=0.0038),
        baseline=dict(angular_fixed_180_pairs_pass=6, total_pairs=9),
        budget=dict(
            endpoint_boxes=gain.BUDGET,
            endpoint_xtol=gain.XTOL,
            bisections=BISECTIONS,
            sweeps=SWEEPS,
            grid=GRID,
        ),
        monotone_outer_ranges_mw=dict(
            x_origin_ls=[r[0] for r in ranges],
            mean_individual_threshold=[r[1] for r in ranges],
        ),
        search=search,
        direct_gain_certificate=certificate,
        loss_consistency=loss_diagnostic(points),
        points=points,
        estimators=fit,
        same_nine_point_witness_accepted=accepted,
        limitation="Eight inferred gains are feasibility witnesses, not measured data.",
    ), rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if not metrics["same_nine_point_witness_accepted"]:
        raise SystemExit("No accepted joint witness; see metrics.")


if __name__ == "__main__":
    main()
