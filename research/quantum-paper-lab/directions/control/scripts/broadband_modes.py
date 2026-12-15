"""Finite-window mode diagnostics; Python 3.11 standard library, offline."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REFERENCE = BASE / "results/broadband-20261214/reference.csv"
SHA = "e2daa4957a05e408cd9924de1883e600b6f32f380169210b83367c1ab3167ac6"
PUMPS = (0.1, 0.2, 0.4, 0.6, 1.0)
PAPER = {5: (5.8, 8.6, 12.4, 15.2, 19.6), 6: (1.2, 2.6, 4.2, 5.2, 6.8)}
THRESHOLD, TOL = 0.51, 0.05
HMIN, HMAX = 0.001, 0.5


def fidelity(fig, e, w):
    # Quiet-channel variance from the lossless cavity; optimal swapping gain.
    a, b = (1 + e) ** 2 + w * w, (1 - e) ** 2 + w * w
    quiet = b / a
    noise = quiet if fig == 5 else 2 * quiet / (1 + quiet * quiet)
    return 1 / (1 + noise)


def radius(fig, e):
    lo, hi = 0.0, 1.0
    while fidelity(fig, e, hi) >= THRESHOLD:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        if fidelity(fig, e, mid) >= THRESHOLD:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def intersect(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    lc = (a[2] if lo == a[0] else True) and (b[2] if lo == b[0] else True)
    uc = (a[3] if hi == a[1] else True) and (b[3] if hi == b[1] else True)
    return (lo, hi, lc, uc) if lo < hi or (lo == hi and lc and uc) else None


def mode_summary(fig, e, h, phase):
    # Enumerate actual positive and negative modes, rather than round a root.
    kmax = math.ceil(12 / h) + 2
    good = [
        ((k + phase) * h, fidelity(fig, e, (k + phase) * h))
        for k in range(-kmax, kmax + 1)
        if fidelity(fig, e, (k + phase) * h) >= THRESHOLD
    ]
    xs = [x for x, _ in good]
    last = max(xs)
    next_x = last + h
    fl, fr = fidelity(fig, e, last), fidelity(fig, e, next_x)
    edge = last + h * (THRESHOLD - fl) / (fr - fl)
    return dict(
        count=len(xs),
        first=min(xs),
        last=last,
        span=max(xs) - min(xs),
        count_width=len(xs) * h,
        interpolated=2 * edge,
        edge_fidelity=fl,
        next_fidelity=fr,
    )


def allowed(rows, phase, counting):
    # n is the index of the last nonnegative positive-side mode (n+phase)h.
    feasible = [(HMIN, HMAX, True, True)]
    enumerated = 0
    for row in rows:
        r, p = row["continuous"] / 2, row["paper"]
        options = []
        for n in range(math.floor(r / HMIN - phase) + 1):
            enumerated += 1
            a = n + phase
            c = 2 * a + (1 if counting else 0)
            if c == 0:
                continue
            cell = (r / (a + 1), r / a if a else HMAX, False, True)
            interval = intersect(cell, ((p - TOL) / c, (p + TOL) / c, True, True))
            if interval:
                interval = intersect(interval, (HMIN, HMAX, True, True))
            if interval:
                options.append(interval)
        feasible = [v for x in feasible for y in options if (v := intersect(x, y))]
    return dict(
        enumerated=enumerated,
        intervals=[
            dict(lower=a, upper=b, lower_closed=c, upper_closed=d)
            for a, b, c, d in sorted(feasible)
        ],
    )


def eps_summary():
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != SHA:
        raise ValueError("Archived reference hash differs")
    groups = {}
    with REFERENCE.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            fig, e = int(row["figure"]), float(row["epsilon"])
            if fig in PAPER and e:
                x = 12 * (float(row["x"]) - 58.1023) / (391.537 - 58.1023) - 6
                groups.setdefault((fig, e), []).append(x)
    result = []
    for (fig, e), xs in sorted(groups.items()):
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        # Any two lattice points differ by an integer times h, for either phase.
        # A gap smaller than HMIN, or not an integer multiple, rules out that h.
        result.append(
            dict(
                figure=fig,
                epsilon=e,
                vertices=len(xs),
                min_gap=min(gaps),
                max_gap=max(gaps),
                zero_distance=min(map(abs, xs)),
                integer_01_residual=max(
                    abs(x / 0.1 - round(x / 0.1)) * 0.1 for x in xs
                ),
                half_01_residual=max(
                    abs(x / 0.1 - 0.5 - round(x / 0.1 - 0.5)) * 0.1 for x in xs
                ),
            )
        )
    # A necessary condition using a single pair, with conservative EPS error.
    xs = groups[(5, 0.1)]
    gap = min(b - a for a, b in zip(xs, xs[1:]))
    return dict(
        curves=result, pair_gap=gap, coordinate_tolerance=5e-5, pair_gap_error=1e-4
    )


def evaluate():
    rows = []
    for fig in (5, 6):
        for e, p in zip(PUMPS, PAPER[fig]):
            full = 2 * radius(fig, e)
            row = dict(
                figure=fig,
                epsilon=e,
                paper=p,
                continuous=full,
                continuous_delta=full - p,
            )
            # Display continuous positive-side cutoff to one decimal by truncation.
            row["truncate_half_then_double"] = 2 * math.floor(full / 2 * 10) / 10
            row["truncate_full"] = math.floor(full * 10) / 10
            row["nearest_full"] = round(full, 1)
            for phase, label in ((0.0, "integer"), (0.5, "half")):
                m = mode_summary(fig, e, 0.1, phase)
                for key in ("span", "count_width", "interpolated"):
                    name = label + "_" + key
                    row[name] = m[key]
                    row[name + "_delta"] = m[key] - p
                row[label + "_count"] = m["count"]
            rows.append(row)
    rules = {}
    for phase, label in ((0.0, "integer"), (0.5, "half")):
        for counting, name in ((False, "span"), (True, "count_width")):
            rules[label + "_" + name] = allowed(rows, phase, counting)
    r = radius(5, 1.0)
    # F5(e=1)=1/2 + 1/(w*w+2); F''=2(3w*w-2)/(w*w+2)^3.
    # Bracketing modes have w >= r-HMAX > sqrt(2/3), so the chord
    # lies above F. Thus its .51 intersection is at least r.
    interpolation = dict(
        intervals=[],
        blocking_figure=5,
        blocking_epsilon=1.0,
        bracket_lower_bound=r - HMAX,
        convex_above=math.sqrt(2 / 3),
        width_lower_bound=2 * r,
        allowed_upper=19.65,
    )
    eps = eps_summary()
    # No feasible h here is <= this tiny EPS gap (plus rounding uncertainty).
    for rule in rules.values():
        rule["eps_direct_lattice_possible"] = any(
            v["lower"] <= eps["pair_gap"] + eps["pair_gap_error"]
            for v in rule["intervals"]
        )
    hz = 790e6 / (2 * 180)
    return dict(
        scope="图5、6十条带宽与式62；局部假说诊断，不升级整篇",
        reference_sha256=SHA,
        threshold=THRESHOLD,
        tolerance=TOL,
        practical_h=[HMIN, HMAX],
        rows=rows,
        rules=rules,
        interpolation=interpolation,
        eps=eps,
        frequency=dict(
            hz_per_omega=hz,
            at_h01_spacing_Hz=0.1 * hz,
            at_h01_window_seconds=1 / (0.1 * hz),
            omega_for_1p1_MHz=1.1e6 / hz,
            paper_omega=0.56,
            delta=1.1e6 / hz - 0.56,
        ),
        passes_at_h01={
            key: sum(abs(row[key] - row["paper"]) <= TOL + 1e-12 for row in rows)
            for key in (
                "integer_span",
                "integer_count_width",
                "half_span",
                "half_count_width",
                "integer_interpolated",
                "half_interpolated",
                "truncate_half_then_double",
                "truncate_full",
                "nearest_full",
            )
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(data["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data["rows"])


if __name__ == "__main__":
    main()
