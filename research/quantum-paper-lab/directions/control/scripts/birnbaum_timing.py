"""Affine timing diagnosis of the archived Fig. 6 polyline; stdlib only."""

import argparse
import bisect
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/birnbaum-delay-20261216"
HALF = 0.5 / ((269 - 0.2 * 139.5 - (269 - 0.2 * 1136.5)) / 1.2)
INK_NS = 0.5 / 0.36
EPS = 1e-10


def merge(intervals):
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1] + 1e-12:
            out[-1][1] = max(hi, out[-1][1])
        else:
            out.append([lo, hi])
    return out


def inverse(times, values, target, tolerance, window=None):
    """All closed preimages, including flat segments; never extrapolate."""
    out = []
    for x, xx, y, yy in zip(times, times[1:], values, values[1:]):
        left, right = x, xx
        if window is not None:
            left, right = max(left, window[0]), min(right, window[1])
        if left > right:
            continue
        if yy == y:
            if abs(y - target) <= tolerance:
                out.append([left, right])
            continue
        p = x + (target - tolerance - y) * (xx - x) / (yy - y)
        q = x + (target + tolerance - y) * (xx - x) / (yy - y)
        lo, hi = max(left, min(p, q)), min(right, max(p, q))
        if lo <= hi:
            out.append([lo, hi])
    return merge(out)


def intersect(a, b):
    return merge(
        [[max(x, u), min(y, v)] for x, y in a for u, v in b if max(x, u) <= min(y, v)]
    )


def interpolate(times, values, t):
    if not times[0] <= t <= times[-1]:
        raise ValueError("extrapolation forbidden")
    i = min(bisect.bisect_right(times, t) - 1, len(times) - 2)
    return values[i] + (values[i + 1] - values[i]) * (t - times[i]) / (
        times[i + 1] - times[i]
    )


def clip(poly, c, d, e):
    """Clip (scale, shift) polygon to c*scale+d*shift <= e."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        fp, fq = c * p[0] + d * p[1] - e, c * q[0] + d * q[1] - e
        if fp <= 0:
            out.append(p)
        if (fp <= 0) != (fq <= 0):
            r = fp / (fp - fq)
            out.append((p[0] + r * (q[0] - p[0]), p[1] + r * (q[1] - p[1])))
    return out


def affine(xs, bands, width=0):
    # Domain for all center coordinates: 0 <= a*x+b <= 1000, a >= 0.
    # a=0 is kept as a closed boundary; actual witnesses must have a>0.
    span = xs[-1] - xs[0]
    polys = [[(0.0, 0.0), (1000 / span, -1000 * xs[0] / span), (0.0, 1000.0)]]
    for index, (x, intervals) in enumerate(zip(xs, bands)):
        new = []
        for poly in polys:
            for lo, hi in intervals:
                p = clip(poly, -(x + width), -1, -lo)
                p = clip(p, x - width, 1, hi) if p else []
                if p:
                    new.append(p)
        polys = new
        if not polys:
            return {"feasible": False, "first_empty_index": index}, []
    points = [p for poly in polys for p in poly if p[0] > 0]
    if not points:
        return {"feasible": False, "only_zero_scale": True}, []
    a, b = max(points)
    return {
        "feasible": True,
        "scale": a,
        "shift_ns": b,
        "polygon_count": len(polys),
    }, polys


def crossing(xs, ys):
    for x, xx, y, yy in zip(xs, xs[1:], ys, ys[1:]):
        if y < 1 <= yy:
            return x + (1 - y) * (xx - x) / (yy - y)
    raise ValueError("no rising crossing")


def load():
    raw = {
        name: (SOURCE / name).read_bytes()
        for name in ("reference.csv", "comparison.csv")
    }
    ref = list(csv.DictReader(raw["reference.csv"].decode().splitlines()))
    comp = list(csv.DictReader(raw["comparison.csv"].decode().splitlines()))
    times = [float(r["ns"]) for r in comp]
    if times != list(range(0, 1001, 2)) or [float(r["ns"]) for r in ref] != times:
        raise ValueError("expected complete 501-point grid")
    values = [float(r["computed"]) for r in comp]
    ys = [float(r["g2"]) for r in ref]
    if any(float(c["paper"]) != y for c, y in zip(comp, ys)):
        raise ValueError("reference mismatch")
    return raw, ref, times, values, ys


def diagnose(times, values, ys, xs, width=0):
    bands = [inverse(times, values, y, HALF) for y in ys]
    local = [inverse(times, values, y, HALF, (x - 2, x + 2)) for x, y in zip(xs, ys)]
    shifts = [[-1000.0, 1000.0]]
    first = None
    for i, (x, ints) in enumerate(zip(xs, local)):
        shifts = intersect(shifts, [[lo - x, hi - x] for lo, hi in ints])
        if not shifts and first is None:
            first = i
    global_shifts = [[-xs[0], 1000 - xs[-1]]]
    for x, ints in zip(xs, bands):
        global_shifts = intersect(
            global_shifts, [[lo - x - width, hi - x + width] for lo, hi in ints]
        )
    result, _ = affine(xs, bands, width)
    local_result, _ = affine(xs, local, width)
    # Monotone tolerance feasibility, with a rigorously bracketed search for
    # the finite archived polyline up to ordinary floating-point roundoff.
    lo, hi = 0.0, max(abs(y - v) for y, v in zip(ys, values)) + 1.0
    for _ in range(36):
        mid = (lo + hi) / 2
        ok, _ = affine(xs, [inverse(times, values, y, mid) for y in ys], width)
        if ok["feasible"]:
            hi = mid
        else:
            lo = mid
    witness, _ = affine(xs, [inverse(times, values, y, hi) for y in ys], width)
    return dict(
        affine=result,
        affine_local_2ns=local_result,
        local_shift_intersection=shifts,
        local_first_empty_index=first,
        local_empty_indices=[i for i, v in enumerate(local) if not v],
        global_shift_intersection=global_shifts,
        minimum_vertical_tolerance_bracket=[lo, hi],
        minimum_extra_over_halfwidth=max(0, hi - HALF),
        minimax_witness=witness,
    ), local


def run(output):
    raw, ref, times, values, ys = load()
    exact = [(float(r["x_pt"]) - 54.5) / 0.36 for r in ref]
    nominal, local = diagnose(times, values, ys, times)
    precise, exact_local = diagnose(times, values, ys, exact)
    ink, _ = diagnose(times, values, ys, exact, INK_NS)
    data = dict(
        paper_reproduced=False,
        scope="archived_piecewise_linear_curve",
        points=len(times),
        halfwidth=HALF,
        transform="computed_time = scale * reference_time + shift_ns; scale > 0",
        no_extrapolation=True,
        nominal=nominal,
        exact_eps=precise,
        horizontal_ink_only=ink,
        ink_halfwidth_ns=INK_NS,
        eps_rounding_max_ns=max(abs(x - t) for x, t in zip(exact, times)),
        original_within_halfwidth=sum(abs(v - y) <= HALF for v, y in zip(values, ys)),
        original_inside_ink=sum(
            float(r["ink_low"]) <= v <= float(r["ink_high"])
            for r, v in zip(ref, values)
        ),
        crossing=dict(
            text_ns=80,
            reference_nominal_ns=crossing(times, ys),
            reference_exact_ns=crossing(exact, ys),
            computed_ns=crossing(times, values),
        ),
        input_sha256={k: hashlib.sha256(v).hexdigest() for k, v in raw.items()},
        limitations="No rigorous physical interpolation error bound; conclusions concern archived polylines only. Binary64 clipping and 36-step tolerance bracket.",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with (output.parent / "comparison.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ns", "local_shift_ns", "exact_local_shift_ns"])
        for t, x, a, b in zip(times, exact, local, exact_local):
            # CSV is a compact display; decisions use unrounded binary64 values.
            def offsets(intervals, center):
                return json.dumps(
                    [
                        [round(lo - center, 6), round(hi - center, 6)]
                        for lo, hi in intervals
                    ],
                    separators=(",", ":"),
                )

            w.writerow([int(t), offsets(a, t), offsets(b, x)])
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
    )
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = run(args.output)
    print(
        json.dumps(
            {k: result[k] for k in ("nominal", "exact_eps", "horizontal_ink_only")},
            ensure_ascii=False,
        )
    )
