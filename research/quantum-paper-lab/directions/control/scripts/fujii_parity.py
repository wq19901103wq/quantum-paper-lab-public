"""Recompute Fig. 8 capacities from archived paired per-instance trials."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parents[1]
TRIALS = HERE / "results/fujii-size-20261215/trials.json"
REFERENCE = HERE / "results/fujii-size-20261215/reference.csv"
SIZES = range(2, 8)
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
VS = (1, 2, 5, 10, 25, 50)
ALLOWANCE = {"STM": 0.02, "PC": 0.005}
RMSE_LIMIT = {"STM": 1.25, "PC": 0.50}


def read_reference(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = {}
    for r in rows:
        k = (r["task"], int(float(r["tau"])), int(r["v"]), int(r["n"]))
        out[k] = (
            (None, None)
            if not r["paper"].strip()
            else (float(r["paper"]), float(r["sd"]))
        )
    if len(out) != 576:
        raise ValueError("expected 576 reference configurations")
    return out


def read_trials(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    p = data["protocol"]
    if p.get("instances") != 20 or p.get("capacity") != "sum d=0..500 of r2(d)-r2(500)":
        raise ValueError("unexpected trials protocol")
    trials = data["trials"]
    keys = {(t["n"], t["index"]) for t in trials}
    if keys != {(n, i) for n in SIZES for i in range(20)}:
        raise ValueError("need all 20 paired instances for N=2..7")
    if any(len(t["rows"]) != 8 for t in trials):
        raise ValueError("incomplete tau records")
    return trials


def summarize(trials, reference):
    groups = {}
    for t in trials:
        for row in t["rows"]:
            for v in VS:
                for task in ("STM", "PC"):
                    score = row["V%d" % v][task]
                    z = score["delay_zero"]
                    a = score["total"]
                    vals = {
                        "body": a,
                        "no_zero": a - z,
                        "double_zero": a - 2 * z,
                        "extra_background": a - z - score["raw_delay_500"],
                        "delay_zero": z,
                    }
                    groups.setdefault((task, row["tau"], v, t["n"]), []).append(vals)
    points = []
    for key, paired in sorted(groups.items()):
        task, tau, v, n = key
        paper, psd = reference[key]
        for variant in (
            ("body",)
            if task == "STM"
            else ("body", "no_zero", "double_zero", "extra_background")
        ):
            xs = [x[variant] for x in paired]
            mu, sd = mean(xs), stdev(xs)
            delta = None if paper is None else mu - paper
            limit = (
                None
                if paper is None
                else 3 * math.hypot(sd, psd) / math.sqrt(20) + ALLOWANCE[task]
            )
            points.append(
                dict(
                    task=task,
                    tau=tau,
                    v=v,
                    n=n,
                    variant=variant,
                    paper=paper,
                    paper_sd=psd,
                    local=mu,
                    local_sd=sd,
                    delta=delta,
                    tolerance=limit,
                    within=None if delta is None else abs(delta) <= limit,
                )
            )
    return points, groups


def roots(a, b, c):
    if a == 0:
        return [] if b == 0 else [-c / b]
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    q = -0.5 * (b + math.copysign(math.sqrt(disc), b))
    return [q / a, c / q] if q else [0.0]


def pass_intervals(y, z, paper, paper_sd, allowance):
    """Solve |mean(y-wz)-paper| <= allowance + 3*combined_SE(w)."""
    mu, nu = mean(y), mean(z)
    a = stdev(z) ** 2
    b = -2 * math.fsum((v - mu) * (t - nu) for v, t in zip(y, z)) / (len(y) - 1)
    c = stdev(y) ** 2 + paper_sd**2
    k = 9 / len(y)

    def ok(w):
        return (
            abs(mu - paper - w * nu)
            <= allowance + math.sqrt(k * max(0, a * w * w + b * w + c)) + 1e-12
        )

    cuts = {0.0, 1.0}
    for sign in (-1, 1):
        r = mu - paper + sign * allowance
        cuts.update(
            t
            for t in roots(nu * nu - k * a, -2 * r * nu - k * b, r * r - k * c)
            if 0 < t < 1
        )
    return intervals(cuts, ok)


def intervals(cuts, ok):
    result = []

    def add(a, b):
        if result and a <= result[-1][1] + 1e-12:
            result[-1][1] = max(b, result[-1][1])
        else:
            result.append([a, b])

    xs = sorted(cuts)
    for i, x in enumerate(xs):
        if ok(x):
            add(x, x)
        if i + 1 < len(xs) and ok((x + xs[i + 1]) / 2):
            add(x, xs[i + 1])
    return result


def weight_analysis(groups, reference):
    infos = []
    curves = {}
    for key, paired in groups.items():
        task, tau, v, n = key
        if task != "PC":
            continue
        paper, psd = reference[key]
        if paper is None:
            continue
        y = [x["body"] for x in paired]
        z = [x["delay_zero"] for x in paired]
        allowed = pass_intervals(y, z, paper, psd, ALLOWANCE["PC"])
        info = dict(tau=tau, v=v, n=n, intervals=allowed)
        infos.append(info)
        curves.setdefault((v, tau), []).append(info)
    boundaries = sorted(
        {0.0, 1.0} | {v for p in infos for ab in p["intervals"] for v in ab}
    )
    candidates = set(boundaries)
    candidates.update((a + b) / 2 for a, b in zip(boundaries, boundaries[1:]))
    best = max(
        sum(any(a - 1e-12 <= w <= b + 1e-12 for a, b in p["intervals"]) for p in infos)
        for w in candidates
    )
    best_intervals = []
    ordered = sorted(candidates)
    for lo, hi in zip(ordered, ordered[1:]):
        mid = (lo + hi) / 2
        count = sum(
            any(a - 1e-12 <= mid <= b + 1e-12 for a, b in p["intervals"]) for p in infos
        )
        if count == best:
            if best_intervals and abs(best_intervals[-1][1] - lo) < 1e-10:
                best_intervals[-1][1] = hi
            else:
                best_intervals.append([lo, hi])
    for w in ordered:
        count = sum(
            any(a - 1e-12 <= w <= b + 1e-12 for a, b in p["intervals"]) for p in infos
        )
        if count == best and not any(
            lo - 1e-12 <= w <= hi + 1e-12 for lo, hi in best_intervals
        ):
            best_intervals.append([w, w])
    best_intervals.sort()
    line_sets = []
    for curve in curves.values():
        if len(curve) != 6:
            continue
        means = []
        for p in curve:
            key = ("PC", p["tau"], p["v"], p["n"])
            means.append(
                (
                    mean(x["body"] for x in groups[key]) - reference[key][0],
                    mean(x["delay_zero"] for x in groups[key]),
                )
            )
        a = mean(z * z for y, z in means)
        b = -2 * mean(z * y for y, z in means)
        c = mean(y * y for y, z in means) - RMSE_LIMIT["PC"] ** 2
        cuts = set(boundaries)
        cuts.update(t for t in roots(a, b, c) if 0 < t < 1)

        def ok(w):
            return a * w * w + b * w + c <= 1e-12 and all(
                any(lo - 1e-12 <= w <= hi + 1e-12 for lo, hi in p["intervals"])
                for p in curve
            )

        line_sets.append(intervals(cuts, ok))
    ends = sorted({0.0, 1.0} | {v for row in line_sets for ab in row for v in ab})

    def lines(w):
        return sum(
            any(a - 1e-12 <= w <= b + 1e-12 for a, b in row) for row in line_sets
        )

    line_count = max(lines(w) for w in ends)
    line_windows = intervals(ends, lambda w: lines(w) == line_count)
    disjoint = [p for p in infos if not p["intervals"]]
    return dict(
        visible_points=len(infos),
        max_points=best,
        max_point_fraction=best / len(infos),
        w_intervals_approx=best_intervals,
        full_lines=48,
        lines_with_common_w=line_count,
        best_line_windows=line_windows,
        lines_at_no_zero=lines(1.0),
        points_without_any_allowed_w=disjoint,
        point_intervals=infos,
        interpretation="interval endpoints located by quadratic roots and sign checks; original tolerance retained",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--trials", type=Path, default=TRIALS)
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    args = ap.parse_args()
    ref = read_reference(args.reference)
    trials = read_trials(args.trials)
    points, groups = summarize(trials, ref)
    weights = weight_analysis(groups, ref)
    curves = []
    for task in ("STM", "PC"):
        for v in VS:
            for tau in TAUS:
                subset = [
                    p
                    for p in points
                    if p["task"] == task
                    and p["v"] == v
                    and p["tau"] == tau
                    and p["variant"] == "body"
                    and p["paper"] is not None
                ]
                rmse = (
                    math.sqrt(mean(p["delta"] ** 2 for p in subset)) if subset else None
                )
                curves.append(
                    dict(
                        task=task,
                        v=v,
                        tau=tau,
                        visible=len(subset),
                        points_within=sum(p["within"] for p in subset),
                        rmse=rmse,
                        rmse_limit=RMSE_LIMIT[task],
                        passed=len(subset) == 6
                        and all(p["within"] for p in subset)
                        and rmse <= RMSE_LIMIT[task],
                    )
                )
    summary = {}
    for task in ("STM", "PC"):
        for variant in (
            ("body",)
            if task == "STM"
            else ("body", "no_zero", "double_zero", "extra_background")
        ):
            ps = [
                p
                for p in points
                if p["task"] == task
                and p["variant"] == variant
                and p["paper"] is not None
            ]
            summary[task + ":" + variant] = dict(
                visible=len(ps),
                within=sum(p["within"] for p in ps),
                positive=sum(p["delta"] > 0 for p in ps),
                rmse=math.sqrt(mean(p["delta"] ** 2 for p in ps)) if ps else None,
            )
    metrics = dict(
        paper="arXiv:1602.08159v2 p.11 Fig.8",
        paper_reproduced=False,
        source_trials=args.trials.name,
        paired_instances=len(trials),
        configurations=288,
        summary=summary,
        curves=curves,
        global_pc_zero_weight=weights,
        points_file="comparison.csv",
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(points[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(points)
    print("wrote %s and comparison.csv" % args.output)


if __name__ == "__main__":
    main()
