"""Offline budget/interval diagnostics for archived Colmenarez plus-state points.

Only standard library. Candidate compatibility is not author configuration.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "results/colmenarez-plus-20261215/reference.csv"
COMBINED = ROOT / "results/colmenarez-slice-20261215/full/comparison.csv"
BUDGETS = (100_000, 1_000_000, 5_000_000, 10_000_000,
           20_000_000, 38_414_588, 40_000_000, 50_000_000, 100_000_000)
EPSILONS = (1e-5, 5e-5, 1e-4)
MODELS = ("wald", "poisson", "wilson_rate", "wilson_midpoint", "example")
ZS = (1., 1.959963984540054, 2.)


def interval(k, n, model, z):
    """Return plotted center, half width, midpoint-minus-center."""
    p = k / n
    if model == "wald":
        return p, z * math.sqrt(p * (1-p) / n), 0.
    if model == "poisson":
        return p, z * math.sqrt(p / n), 0.
    if model == "example":
        return p, z * p * (1-p) / math.sqrt(n), 0.
    den = 1 + z*z/n
    mid = (p + z*z/(2*n)) / den
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    if model == "wilson_midpoint":
        return mid, half, 0.
    if model == "wilson_rate":
        return p, half, mid-p
    raise ValueError(model)


def diagnose(q, h, n, model="wald", z=1., epsilon=5e-5):
    """Intersect center uncertainty with integer counts; bound bar over that range.

    Coordinate errors are assumed independent bounded relative errors, not
    confidence intervals. The 0.0003 midpoint bound comes from archived extractor.
    """
    if not (math.isfinite(q) and math.isfinite(h) and 0 < h < q < .5):
        raise ValueError("require finite 0 < h < q < 0.5")
    if type(n) is not int or n <= 0 or z <= 0 or epsilon <= 0:
        raise ValueError("invalid diagnostic parameters")
    def inverse(value):
        return value*(n+z*z)-z*z/2 if model == "wilson_midpoint" else value*n
    a, b = inverse(q*(1-epsilon)), inverse(q*(1+epsilon))
    lo, hi = max(0, math.ceil(a)), min(n, math.floor(b))
    k = min(n, max(0, round(inverse(q))))
    center, half, offset = interval(k, n, model, z)
    integer_ok = lo <= hi
    bar_ok = midpoint_ok = shared_ok = False
    if integer_ok:
        midpoint_ok = abs(interval(hi, n, model, z)[2]) <= (.0003+epsilon)*q
        # In the observed domain (<0.5), all candidate widths are monotone.
        # Find the largest integer whose width does not exceed the upper
        # bound. This avoids treating a continuous count interval as discrete.
        left, right = lo, hi
        if interval(lo, n, model, z)[1] <= h+epsilon*q:
            while left < right:
                mid = (left+right+1)//2
                if interval(mid, n, model, z)[1] <= h+epsilon*q:
                    left = mid
                else:
                    right = mid-1
            _, width, shift = interval(left, n, model, z)
            bar_ok = width >= h-epsilon*q
            # For Wilson-rate, the positive shift decreases with k in this
            # domain, so this same count also minimizes the midpoint shift.
            shared_ok = abs(shift) <= (.0003+epsilon)*q
    return dict(count=k, count_low=lo, count_high=hi,
                integer_ok=integer_ok, bar_ok=bar_ok, midpoint_ok=midpoint_ok,
                joint=integer_ok and bar_ok and shared_ok,
                center_delta=center-q, predicted_half=half,
                half_delta=half-h, half_relative_delta=half/h-1,
                midpoint_offset=offset)


def quantiles(values):
    values = sorted(values)
    return dict(min=values[0], median=statistics.median(values), max=values[-1])


def load(reference, combined):
    with reference.open() as f:
        refs = list(csv.DictReader(f))
    with combined.open() as f:
        local = [r for r in csv.DictReader(f) if r["sample"] == "combined" and r["figure"]]
    def key(r):
        return r["layout"], r["scheme"], int(r["d"]), int(r["index"])
    local_map = {key(r): r for r in local}
    if len(refs) != 362 or len({key(r) for r in refs}) != 362 or len(local_map) != 362:
        raise ValueError("expected 362 unique readable points")
    rows = []
    for r in refs:
        k = key(r)
        if k not in local_map:
            raise ValueError("missing combined point")
        c = local_map[k]
        q, h = float(r["figure"]), float(r["half_bar"])
        if q != float(c["figure"]) or h != float(c["half_bar"]):
            raise ValueError("reference mismatch")
        n, errors = int(c["shots"]), int(c["errors"])
        p = errors/n
        limit = 3*math.sqrt(h*h+q*(1-q)/n)+.002*q
        outside = int(abs(p-q) > limit)
        if outside != int(c["outside"]) or not math.isclose(limit, float(c["limit"]), rel_tol=1e-12):
            raise ValueError("archived tolerance mismatch")
        diag = diagnose(q, h, 10_000_000)
        rows.append(dict(layout=k[0], scheme=k[1], d=k[2], index=k[3],
                         p=float(c["p"]), figure=q, half_bar=h,
                         implied_wald=q*(1-q)/h**2, implied_poisson=q/h**2,
                         nearest_budget=min(BUDGETS, key=lambda n: abs(math.log(n/(q*(1-q)/h**2)))),
                         center_count_10M=diag["count"],
                         center_count_delta_10M=q*1e7-diag["count"],
                         **{"wald_10M_"+name: value for name, value in diag.items()},
                         shots=n, errors=errors, local=p, delta=p-q,
                         limit=limit, outside=outside))
    return rows


def summarize(rows):
    candidates = []
    for model in MODELS:
        for z in ZS:
            for n in BUDGETS:
                diags = {eps: [diagnose(r["figure"], r["half_bar"], n, model, z, eps)
                               for r in rows] for eps in EPSILONS}
                candidates.append(dict(model=model, z=z, shots=n,
                    median_abs_half_relative_delta=statistics.median(
                        abs(d["half_relative_delta"]) for d in diags[5e-5]),
                    sensitivity={str(eps): {field: sum(d[field] for d in ds)
                                           for field in ("integer_ok", "bar_ok", "midpoint_ok", "joint")}
                                 for eps, ds in diags.items()}))
    return dict(points=len(rows),
                implied_wald=quantiles([r["implied_wald"] for r in rows]),
                implied_poisson=quantiles([r["implied_poisson"] for r in rows]),
                nearest_wald_budget=dict(Counter(str(r["nearest_budget"]) for r in rows)),
                candidates=sorted(candidates, key=lambda c: (
                    -c["sensitivity"]["5e-05"]["joint"], c["median_abs_half_relative_delta"])))


def analyze(reference=REFERENCE, combined=COMBINED):
    rows = load(reference, combined)
    groups = defaultdict(list)
    for r in rows:
        groups[f'{r["layout"]}/{r["scheme"]}/d{r["d"]}'].append(r)
    # Full fixed-model search globally; test the key N=10M hypothesis in each
    # independent series, including all distances rather than selecting low q.
    grouped = {}
    for name, rs in sorted(groups.items()):
        grouped[name] = dict(points=len(rs),
            implied_wald=quantiles([r["implied_wald"] for r in rs]),
            nearest_wald_budget=dict(Counter(str(r["nearest_budget"]) for r in rs)),
            sensitivity={str(e): {m: sum(diagnose(r["figure"], r["half_bar"],
                10_000_000, m, 1., e)["joint"] for r in rs)
                for m in MODELS} for e in EPSILONS})
    metrics = dict(paper_reproduced=False, author_budget_known=False,
        author_interval_known=False, source="archived vector-figure extraction",
        coordinate_error="assumed sensitivity only; raw PDF/SVG absent",
        original_tolerance="3*sqrt(h*h+q*(1-q)/N)+0.002*q",
        input_sha256={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):
                      hashlib.sha256(p.read_bytes()).hexdigest() for p in (reference, combined)},
        summary=summarize(rows), groups=grouped,
        original_outside=[r for r in rows if r["outside"]],
        readable=362, missing_figure=88, combined_in_tolerance=sum(not r["outside"] for r in rows))
    return metrics, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--combined", type=Path, default=COMBINED)
    args = parser.parse_args(argv)
    metrics, rows = analyze(args.reference, args.combined)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(readable=len(rows), outside=len(metrics["original_outside"]),
                          best=metrics["summary"]["candidates"][:3]), ensure_ascii=False))


if __name__ == "__main__":
    main()
