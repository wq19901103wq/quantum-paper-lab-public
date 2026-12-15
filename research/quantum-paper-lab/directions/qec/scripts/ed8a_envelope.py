"""Fixed shotwise P-mixtures: conservative simplex certificates, Python 3.11."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import ed8a_correlated as source
import ed8a_rounds as base

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/ed8a-correlated-20261216"
MODES = ("standard", "correlated", "undecomposed", "november", "initial_idle")
LIMIT = 60000
EPS = 1e-12


def inverse(rate, n):
    return -math.expm1(n * math.log1p(-2 * rate)) / 2


def load():
    points = source.load_points(DATA)
    idle = {
        (r["distance"], r["rounds"]): r
        for r in json.loads((DATA / "idle.json").read_text())["records"]
    }
    values = {}
    for key, p in points.items():
        values[key] = {}
        for mode in MODES:
            if mode == "initial_idle":
                if key not in idle:
                    continue
                r = idle[key]
                errors, shots = r["errors"], r["shots"]
            else:
                r = p[mode]
                shots = r["shots"]
                errors = round(r["probability"] * shots) if "probability" in r else None
                if errors is None:
                    errors = round(inverse(r["lepr"], key[1]) * shots)
            if errors is None or not 0 < errors < shots / 2:
                raise ValueError("invalid logical counts")
            lo, hi = base.wilson(errors, shots)
            values[key][mode] = (errors / shots, lo, hi)
    with (DATA / "comparison.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return values, rows


def probability(vertex, rates, index):
    return sum(w * p[index] for w, p in zip(vertex, rates))


def bounds(vertices, a, b, n, uncertain=False):
    low, high = (1, 2) if uncertain else (0, 0)
    amin = min(probability(v, a, low) for v in vertices)
    amax = max(probability(v, a, high) for v in vertices)
    bmin = min(probability(v, b, low) for v in vertices)
    bmax = max(probability(v, b, high) for v in vertices)
    return base.lepr(amin, n) / base.lepr(bmax, n), base.lepr(amax, n) / base.lepr(
        bmin, n
    )


def impossible(vertices, a, b, n, lo, hi, uncertain):
    lower, upper = (1, 2) if uncertain else (0, 0)
    # h_t(b)=inverse(t*LEPR(b,n),n) is concave for t>=1.
    # Its tangent majorizes h; its vertex hypograph is convex.
    if lo < 1:
        return False
    av = [probability(v, a, upper) for v in vertices]
    bv = [probability(v, b, lower) for v in vertices]
    if all(x < inverse(lo * base.lepr(y, n), n) - EPS for x, y in zip(av, bv)):
        return True
    av = [probability(v, a, lower) for v in vertices]
    bv = [probability(v, b, upper) for v in vertices]
    mid = (min(bv) + max(bv)) / 2
    f = base.lepr(mid, n)
    if hi * f >= 0.5:
        return False
    h = inverse(hi * f, n)
    slope = hi * (1 - 2 * hi * f) ** (n - 1) * (1 - 2 * mid) ** (1 / n - 1)
    return min(x - h - slope * (y - mid) for x, y in zip(av, bv)) > EPS


def simplex(size):
    return [tuple(float(i == j) for i in range(size)) for j in range(size)]


def solve(constraints, size, uncertain=False, limit=LIMIT):
    stack = [simplex(size)]
    visited = 0
    while stack and visited < limit:
        vertices = stack.pop()
        visited += 1
        if any(
            impossible(vertices, a, b, n, lo, hi, uncertain)
            for a, b, n, lo, hi in constraints
        ):
            continue
        if any(
            (lambda q: q[1] < lo - EPS or q[0] > hi + EPS)(
                bounds(vertices, a, b, n, uncertain)
            )
            for a, b, n, lo, hi in constraints
        ):
            continue
        center = tuple(sum(v[i] for v in vertices) / size for i in range(size))
        if not uncertain:
            for candidate in [center] + vertices:
                if all(
                    lo <= bounds([candidate], a, b, n)[0] <= hi
                    for a, b, n, lo, hi in constraints
                ):
                    return dict(status="feasible", boxes=visited, weights=candidate)
        i, j = max(
            itertools.combinations(range(size), 2),
            key=lambda ij: sum(
                (x - y) ** 2 for x, y in zip(vertices[ij[0]], vertices[ij[1]])
            ),
        )
        middle = tuple((x + y) / 2 for x, y in zip(vertices[i], vertices[j]))
        if middle == vertices[i] or middle == vertices[j]:
            return dict(status="unresolved", boxes=visited)
        left, right = list(vertices), list(vertices)
        left[i], right[j] = middle, middle
        stack.extend((right, left))
    return dict(status="unresolved" if stack else "excluded", boxes=visited)


def witness(constraints, size):
    unknown_smaller = False
    for count in range(1, len(constraints) + 1):
        unknown_here = False
        for subset in itertools.combinations(range(len(constraints)), count):
            result = solve([constraints[i] for i in subset], size)
            if result["status"] == "excluded":
                return dict(
                    indices=list(subset),
                    minimal_cardinality=not unknown_smaller,
                    **result,
                )
            unknown_here |= result["status"] == "unresolved"
        unknown_smaller |= unknown_here
    return dict(status="unresolved" if unknown_smaller else "feasible")


def analyze():
    values, old = load()
    rows = []
    endpoints = []
    for row in old:
        d, n = int(row["distance"]), int(row["rounds"])
        paper, half = float(row["paper"]), float(row["bar_half"])
        out = dict(
            distance=d,
            rounds=n,
            paper=paper,
            bar_half=half,
            window_lo=row["window_lo"],
            window_hi=row["window_hi"],
        )
        for mode in MODES:
            if mode in values[d, n]:
                a, b = values[d, n][mode][0], values[d + 2, n][mode][0]
                r = base.lepr(a, n) / base.lepr(b, n)
                out[mode] = r
                out[mode + "_delta"] = r - paper
        for size in (3, 4, 5):
            modes = MODES[:size]
            if not all(m in values[d, n] for m in modes):
                continue
            a = [values[d, n][m] for m in modes]
            b = [values[d + 2, n][m] for m in modes]
            for uncertain in (False, True):
                lo, hi = bounds(simplex(size), a, b, n, uncertain)
                prefix = f"mix{size}" + ("_wilson" if uncertain else "")
                out.update(
                    {
                        prefix + "_lo": lo,
                        prefix + "_hi": hi,
                        prefix + "_delta_lo": lo - paper,
                        prefix + "_delta_hi": hi - paper,
                    }
                )
        rows.append(out)
        if row["window_lo"]:
            endpoints.append((d, n, float(row["window_lo"]), float(row["window_hi"])))
    reports = {}
    for size in (3, 4, 5):
        constraints = [
            (
                [values[d, n][m] for m in MODES[:size]],
                [values[d + 2, n][m] for m in MODES[:size]],
                n,
                lo,
                hi,
            )
            for d, n, lo, hi in endpoints
        ]
        found = witness(constraints, size)
        if "indices" in found:
            found["targets"] = [endpoints[i] for i in found["indices"]]
        reports[str(size)] = dict(
            modes=MODES[:size],
            endpoints=solve(constraints, size),
            witness=found,
            wilson_outer=solve(constraints, size, True),
        )
    # Uniform absolute perturbations: a lower bound on required raw-rate change.
    constraints5 = [
        (
            [values[d, n][m] for m in MODES],
            [values[d + 2, n][m] for m in MODES],
            n,
            lo,
            hi,
        )
        for d, n, lo, hi in endpoints
    ]

    def relaxed(delta):
        def expand(rates):
            return [
                (p[0], max(1e-15, p[0] - delta), min(0.499, p[0] + delta))
                for p in rates
            ]

        return [(expand(a), expand(b), n, lo, hi) for a, b, n, lo, hi in constraints5]

    lower, upper = 0.0, 0.001
    for _ in range(12):
        mid = (lower + upper) / 2
        if solve(relaxed(mid), 5, True, limit=3000)["status"] == "excluded":
            lower = mid
        else:
            upper = mid
    reports["5"]["necessary_raw_rate_change"] = dict(
        absolute_P_greater_than=lower,
        interpretation="at least one mechanism at d=3,5,7,9 and n=4,20 must change; necessary not sufficient",
        relaxed_box_limit=3000,
    )
    # Wide independent raw-P boxes: necessary, never sufficient changes.
    changes = []
    for d, n, lo, hi in endpoints:
        amin = min(v[0] for v in values[d, n].values())
        amax = max(v[0] for v in values[d, n].values())
        bmin = min(v[0] for v in values[d + 2, n].values())
        bmax = max(v[0] for v in values[d + 2, n].values())
        ratio_lo = base.lepr(amin, n) / base.lepr(bmax, n)
        ratio_hi = base.lepr(amax, n) / base.lepr(bmin, n)
        item = dict(
            distance=d,
            rounds=n,
            window=[lo, hi],
            raw_a=[amin, amax],
            raw_b=[bmin, bmax],
            independent_ratio=[ratio_lo, ratio_hi],
        )
        if ratio_hi < lo:
            need_a = inverse(lo * base.lepr(bmin, n), n)
            need_b = inverse(base.lepr(amax, n) / lo, n)
            item.update(
                raise_numerator_to=need_a,
                numerator_change=need_a - amax,
                lower_denominator_to=need_b,
                denominator_change=need_b - bmin,
            )
        elif ratio_lo > hi:
            need_a = inverse(hi * base.lepr(bmax, n), n)
            need_b = inverse(base.lepr(amin, n) / hi, n)
            item.update(
                lower_numerator_to=need_a,
                numerator_change=need_a - amin,
                raise_denominator_to=need_b,
                denominator_change=need_b - bmax,
            )
        changes.append(item)
    # Shape: reject exact vector centers only when even the outer box misses.
    shape = {}
    for size in (3, 4):
        bad = [
            dict(
                distance=r["distance"],
                rounds=r["rounds"],
                paper=r["paper"],
                lower=r[f"mix{size}_lo"],
                upper=r[f"mix{size}_hi"],
            )
            for r in rows
            if not r[f"mix{size}_lo"] - EPS <= r["paper"] <= r[f"mix{size}_hi"] + EPS
        ]
        shape[str(size)] = dict(
            outside_pointwise_outer_box=bad,
            interpretation="descriptive exact-center exclusion; no shape tolerance agreed",
        )
    return dict(
        paper_reproduced=False,
        model="fixed shotwise mixture of logical P",
        interval="pointwise Wilson95 outer boxes, not simultaneous confidence",
        endpoints=endpoints,
        mixtures=reports,
        raw_rate_requirements=changes,
        shape=shape,
        budget_boxes_per_solve=LIMIT,
    ), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with args.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(metrics["mixtures"], ensure_ascii=False))


if __name__ == "__main__":
    main()
