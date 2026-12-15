"""Fixed-model threshold diagnostics for quant-ph/9902030v2 Figs. 5, 6."""
import argparse
import csv
import json
import math
from pathlib import Path

PUMPS = (.1, .2, .4, .6, 1.)
WIDTHS = {5: (5.8, 8.6, 12.4, 15.2, 19.6),
          6: (1.2, 2.6, 4.2, 5.2, 6.8)}
CASES = [(f, e, p) for f in (5, 6) for e, p in zip(PUMPS, WIDTHS[f])]
THRESHOLD, TOL, STEP = .51, .05, .1


def fidelity(fig, epsilon, omega):
    if fig not in (5, 6) or not 0 < epsilon <= 1 or not math.isfinite(omega):
        raise ValueError("invalid figure, pump or frequency")
    a = (1 + epsilon)**2 + omega**2
    b = (1 - epsilon)**2 + omega**2
    return 1 / (2 - 4 * epsilon / a) if fig == 5 else 1 / (1 + 2*a*b/(a*a+b*b))


def width(fig, epsilon, threshold):
    if not .5 < threshold <= 1:
        raise ValueError("threshold must be in (0.5, 1]")
    if threshold >= fidelity(fig, epsilon, 0):
        return 0.
    if fig == 5:
        square = 4*epsilon/(2 - 1/threshold) - (1+epsilon)**2
    else:
        q = 1/threshold - 1
        ratio = q/(1 + math.sqrt(1-q*q))
        square = (ratio*(1+epsilon)**2 - (1-epsilon)**2)/(1-ratio)
    return 2*math.sqrt(max(0., square))


def numerical_width(fig, epsilon, threshold):
    if threshold >= fidelity(fig, epsilon, 0):
        return 0.
    lo, hi = 0., 1.
    while fidelity(fig, epsilon, hi) >= threshold:
        hi *= 2
    for _ in range(100):
        mid = (lo+hi)/2
        if fidelity(fig, epsilon, mid) >= threshold:
            lo = mid
        else:
            hi = mid
    return lo+hi


def grid_width(fig, epsilon, threshold):
    n = 0
    while fidelity(fig, epsilon, (n+1)*STEP) >= threshold:
        n += 1
    return 2*n*STEP


def interval(case, error=TOL, discrete=False):
    fig, e, p = case
    if discrete:
        n = round(p/(2*STEP))
        lo, hi = fidelity(fig, e, (n+1)*STEP), fidelity(fig, e, n*STEP)
    else:
        lo = fidelity(fig, e, (p+error)/2)
        hi = 1. if error >= p else fidelity(fig, e, (p-error)/2)
    return dict(lower=lo, upper=hi, lower_closed=not discrete, upper_closed=True,
                case=f"{fig}/{e:g}")


def intersection(intervals):
    low = max(intervals, key=lambda v: v["lower"])
    high = min(intervals, key=lambda v: v["upper"])
    lo, hi = low["lower"], high["upper"]
    lc = all(v["lower_closed"] for v in intervals if v["lower"] == lo)
    uc = all(v["upper_closed"] for v in intervals if v["upper"] == hi)
    return dict(lower=lo, upper=hi, lower_closed=lc, upper_closed=uc,
                nonempty=lo < hi or (lo == hi and lc and uc),
                lower_case=low.get("case"), upper_case=high.get("case"))


def bounds(cases, error=TOL, discrete=False):
    return intersection([interval(c, error, discrete) for c in cases])


def minimax(cases):
    lo, hi = 0., max(c[2] for c in cases)
    for _ in range(120):
        mid = (lo+hi)/2
        if bounds(cases, mid)["nonempty"]:
            hi = mid
        else:
            lo = mid
    feasible = bounds(cases, hi)
    threshold = (feasible["lower"]+feasible["upper"])/2
    actual = max(abs(width(f, e, threshold)-p) for f, e, p in cases)
    return dict(threshold=threshold, max_abs_error=actual,
                minimum_error_bracket=[lo, hi], active_bounds=feasible)


def evaluate():
    groups = {}
    for name, cases in (("fig5", CASES[:5]), ("fig6", CASES[5:]), ("all", CASES)):
        continuous = bounds(cases)
        rounded = intersection([continuous, dict(lower=.505, upper=.515,
                                 lower_closed=True, upper_closed=True, case="rounding")])
        groups[name] = dict(continuous=continuous, rounded_051=rounded,
                            discrete=bounds(cases, discrete=True), minimax=minimax(cases))
    optimum = groups["all"]["minimax"]["threshold"]
    rows = []
    for c in CASES:
        f, e, p = c
        old, grid, best = width(f, e, THRESHOLD), grid_width(f, e, THRESHOLD), width(f, e, optimum)
        ci, di = interval(c), interval(c, discrete=True)
        rows.append(dict(figure=f, epsilon=e, paper=p, continuous_051=old,
                         continuous_delta=old-p, continuous_pass=abs(old-p) <= TOL,
                         grid_01=grid, grid_delta=grid-p, grid_pass=abs(grid-p) <= TOL,
                         minimax_width=best, minimax_delta=best-p,
                         continuous_lower=ci["lower"], continuous_upper=ci["upper"],
                         discrete_lower_open=di["lower"], discrete_upper_closed=di["upper"],
                         root_check_delta=old-numerical_width(f, e, THRESHOLD)))
    return dict(experiment="broadband-threshold", paper_reproduced=False,
                scope="Post-hoc threshold diagnosis only; retain archived paper judgments",
                threshold=THRESHOLD, tolerance=TOL, step=STEP,
                rounding_box=[.505, .515], groups=groups, rows=rows,
                original_continuous_passes=sum(r["continuous_pass"] for r in rows),
                discrete_passes=sum(r["grid_pass"] for r in rows),
                max_root_check_error=max(abs(r["root_check_delta"]) for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with (args.output.parent/"comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data["rows"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["rows"])


if __name__ == "__main__":
    main()
