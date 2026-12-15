"""Offline Fig.4 inversion; Python 3.11 standard library, no fitting."""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

PI = math.pi
S = 0.1
TOL = 0.03
SHA = "0aa03016d2fb2c41ef09cb15c75cf51e64d7be27e74e11456959fa81de30d57f"
ROOT = Path(__file__).resolve().parents[1]


def coupling(x):
    return 2 / (x * x * (1 + x * x))


def amplitude(x, lam):
    k = coupling(x)
    phi = math.atan(1 / k)
    w = (
        (1 + k * k)
        / (2 * k)
        * ((S + 1 / S) / 2 - (1 / S - S) / 2 * math.cos(2 * (lam + phi)))
    )
    return math.sqrt(max(0.0, w)) / x


def modulo_interval(a, b):
    """Closed circular interval returned as ordinary intervals in [0,pi]."""
    if b - a >= PI:
        return [(0.0, PI)]
    a, b = a % PI, a % PI + b - a
    return [(a, b)] if b <= PI else [(a, PI), (0.0, b - PI)]


def allowed(x, y, tol=TOL):
    """Invert the general SI noise underlying Eq.52, both cosine branches."""
    k = coupling(x)
    phi = math.atan(1 / k)
    factor = (1 + k * k) / (2 * k)
    ch, sh = (S + 1 / S) / 2, (1 / S - S) / 2
    clo = (ch - (x * y * (1 + tol)) ** 2 / factor) / sh
    chi = (ch - (x * y * (1 - tol)) ** 2 / factor) / sh
    if clo > 1 or chi < -1:
        return []
    dl = 0.5 * math.acos(min(1.0, chi))
    dh = 0.5 * math.acos(max(-1.0, clo))
    return sorted(
        modulo_interval(-phi - dh, -phi - dl) + modulo_interval(-phi + dl, -phi + dh)
    )


def contains(intervals, a):
    a %= PI
    return any(lo - 1e-12 <= a <= hi + 1e-12 for lo, hi in intervals)


def distance(a, b):
    """Minimum geodesic distance between unions of closed arcs."""
    best = PI
    for l, h in a:
        for u, v in b:
            for shift in (-PI, 0.0, PI):
                best = min(best, max(0.0, u + shift - h, l - v - shift))
    return best


def minimum_range(sets):
    """Exact shortest circular arc meeting every allowed set, via endpoints."""
    best = (PI, 0.0)
    for start in (h % PI for arcs in sets for _, h in arcs):
        reaches = []
        for arcs in sets:
            reaches.append(
                0.0 if contains(arcs, start) else min((l - start) % PI for l, _ in arcs)
            )
        best = min(best, (max(reaches), start))
    width, start = best
    witness = [
        start
        if contains(arcs, start)
        else start + min((l - start) % PI for l, _ in arcs)
        for arcs in sets
    ]
    return dict(
        width_rad=width,
        width_deg=math.degrees(width),
        start_mod_pi=start,
        end_unwrapped=start + width,
        witness=witness,
    )


def cot_intervals(arcs):
    """cot(lambda-theta), theta=-pi/4. Include both inverse branches."""
    out = []
    for lo, hi in arcs:
        lo, hi = lo + PI / 4, hi + PI / 4
        cuts = [lo] + [n * PI for n in range(-1, 3) if lo < n * PI < hi] + [hi]
        for a, b in zip(cuts, cuts[1:]):
            left = math.inf if abs(math.sin(a)) < 1e-14 else 1 / math.tan(a)
            right = -math.inf if abs(math.sin(b)) < 1e-14 else 1 / math.tan(b)
            out.append((right, left))
    return out


def triple_bounds(ts, bands):
    """Affine f(t): f2=(1-w)f1+w*f3. All branch choices retained."""
    w = (ts[1] - ts[0]) / (ts[2] - ts[0])
    out = []
    for a, b, c in itertools.product(*bands):
        lo = (1 - w) * a[0] + w * c[0] - b[1]
        hi = (1 - w) * a[1] + w * c[1] - b[0]
        out.append([lo, hi])
    return out


def certificate(rows, sets):
    """A triple rejecting even arbitrary affine cot; stronger than physical cavity."""
    bands = [cot_intervals(arcs) for arcs in sets]
    finite = [
        i for i, bs in enumerate(bands) if all(math.isfinite(v) for b in bs for v in b)
    ]
    for ids in itertools.combinations(finite, 3):
        ts = [rows[i]["x"] ** 2 for i in ids]
        bounds = triple_bounds(ts, [bands[i] for i in ids])
        if all(lo > 1e-10 or hi < -1e-10 for lo, hi in bounds):
            return dict(
                excluded=True,
                indices=list(ids),
                eps_lines=[rows[i]["eps_line"] for i in ids],
                x_squared=ts,
                cot_bands=[bands[i] for i in ids],
                residual_intervals=bounds,
                margin=min(min(abs(lo), abs(hi)) for lo, hi in bounds),
                identity="(1-w)*cot1+w*cot3-cot2=0",
                w=(ts[1] - ts[0]) / (ts[2] - ts[0]),
            )
    return dict(
        excluded=False, limitation="No three-point certificate found; not a witness."
    )


def load_source(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("source.csv checksum differs")
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for key in ("x", "paper", "gwinc", "u", "v"):
            r[key] = float(r[key])
        r["eps_line"] = int(r["eps_line"])
    return rows


def baseline(rows, curve):
    selected = [r for r in rows if r["curve"] == curve]
    data = []
    for r in selected:
        x, y = r["x"], r["paper"]
        lam = -PI / 4 if curve == "fixed" else -math.atan(1 / coupling(x))
        a = amplitude(x, lam)
        data.append((abs(a / y - 1), x, y, a, a - y))
    worst = max(data)
    return dict(
        points=len(data),
        pass_3pct=sum(e <= TOL for e, *_ in data),
        max_relative_amplitude_error=worst[0],
        worst=dict(x=worst[1], paper=worst[2], computed=worst[3], delta=worst[4]),
        max_relative_to_archived_gwinc=max(
            abs(
                amplitude(
                    r["x"],
                    -PI / 4 if curve == "fixed" else -math.atan(1 / coupling(r["x"])),
                )
                / r["gwinc"]
                - 1
            )
            for r in selected
        ),
    )


def build(source=None):
    source = source or ROOT / "results/qnd-source-20261216/source.csv"
    allrows = load_source(source)
    rows = sorted([r for r in allrows if r["curve"] == "fixed"], key=lambda r: r["x"])
    assert len(rows) == 117
    sets = [allowed(r["x"], r["paper"]) for r in rows]
    if not all(sets):
        raise ValueError("At least one point is individually impossible")
    span = minimum_range(sets)
    witness = span.pop("witness")
    adjacent = [distance(a, b) for a, b in zip(sets, sets[1:])]
    cert = certificate(rows, sets)
    metrics = dict(
        paper="https://arxiv.org/pdf/gr-qc/0008026v2#page=9",
        protocol=dict(
            p=1,
            s=S,
            tolerance_relative_amplitude=TOL,
            input_angle=-PI / 4,
            source_sha256=SHA,
            selection="All 117 fixed EPS vertices; sorted x; no removal; 116 inside frame",
            training_budget=0,
            fitting_budget=0,
        ),
        baselines={c: baseline(allrows, c) for c in ("fixed", "si")},
        inversion=dict(
            points=len(rows),
            empty=0,
            minimum_angle_range=span,
            adjacent_max_lower_bound_rad=max(adjacent),
            adjacent_sum_lower_bounds_rad=sum(adjacent),
            adjacent_nonzero=sum(v > 1e-12 for v in adjacent),
            note="Sum of pairwise bounds is a lower bound, not asserted jointly attainable.",
        ),
        single_lossless_cavity=cert,
        paper_reproduced=False,
        limitations=[
            "Pointwise admissibility does not identify a physical frequency response.",
            "Single-cavity result fixes the paper angle; no fitted input angle.",
            "Nominal EPS coordinates, no new coordinate uncertainty allowance.",
            "Original source/author/GWINC search reused; no new online search.",
        ],
    )
    records = []
    for i, (r, arcs, angle) in enumerate(zip(rows, sets, witness)):
        x, y = r["x"], r["paper"]
        records.append(
            [
                r["eps_line"],
                x,
                y,
                amplitude(x, -PI / 4),
                amplitude(x, -PI / 4) - y,
                json.dumps(arcs, separators=(",", ":")),
                angle,
                amplitude(x, angle),
                "" if i == 0 else adjacent[i - 1],
            ]
        )
    return metrics, records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    metrics, records = build()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with (path.parent / "comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "eps_line",
                "x",
                "paper",
                "fixed",
                "delta",
                "lambda_intervals_mod_pi",
                "minimum_range_witness_unwrapped",
                "witness_amplitude",
                "adjacent_lower_bound_rad",
            ]
        )
        w.writerows(
            [
                [
                    format(v, ".10g")
                    if isinstance(v, float) and j not in (1, 2)
                    else json.dumps(
                        [
                            [float(format(a, ".10g")), float(format(b, ".10g"))]
                            for a, b in json.loads(v)
                        ],
                        separators=(",", ":"),
                    )
                    if j == 5
                    else v
                    for j, v in enumerate(row)
                ]
                for row in records
            ]
        )
    print(json.dumps(metrics, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
