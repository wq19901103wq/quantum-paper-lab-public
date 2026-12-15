"""Signed SU(2) compatibility of APS Appendix A figures 5 and 6; stdlib only."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/robust-waveforms-20261215"
KEYS = ("c0_sq", "cx_sq", "cy_sq", "cz_sq")
EPS = 3e-14


def intervals(row, physical=False):
    out = []
    for a, b in (("low", "high"), ("low2", "high2")):
        if row[a] == "":
            continue
        lo, hi = float(row[a]), float(row[b])
        if physical:
            lo, hi = max(0., lo), min(1., hi)
        if lo <= hi:
            out.append((lo, hi))
    return out


def contains(value, ranges, eps=0.):
    return any(a-eps <= value <= b+eps for a, b in ranges)


def merge(ranges):
    out = []
    for lo, hi in sorted(ranges):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(hi, out[-1][1])
        else:
            out.append([lo, hi])
    return out


def signed(interval):
    lo, hi = map(math.sqrt, interval)
    return ((-hi, -lo), (lo, hi))


def candidates(rect, radii, weights):
    """Extrema of a linear form on a rectangle intersected with a closed annulus."""
    (xl, xh), (yl, yh) = rect
    rl, rh = radii
    if rl > rh:
        return []
    points = list(itertools.product((xl, xh), (yl, yh)))
    a, b = weights
    scale = math.hypot(a, b)
    for radius2 in (rl, rh):
        for x in (xl, xh):
            d = radius2-x*x
            if d >= -EPS:
                y = math.sqrt(max(0., d))
                points.extend(((x, y), (x, -y)))
        for y in (yl, yh):
            d = radius2-y*y
            if d >= -EPS:
                x = math.sqrt(max(0., d))
                points.extend(((x, y), (-x, y)))
        radius = math.sqrt(max(0., radius2))
        points.extend((s*radius*a/scale, s*radius*b/scale) for s in (-1, 1))
    return [(x, y) for x, y in points
            if xl-EPS <= x <= xh+EPS and yl-EPS <= y <= yh+EPS
            and rl-EPS <= x*x+y*y <= rh+EPS]


def line_witness(rect, radii, weights, target):
    """Intersect F=target with each edge and each annulus circle, without convexifying."""
    a, b = weights
    (xl, xh), (yl, yh) = rect
    rl, rh = radii
    points = []
    if b:
        points.extend((x, (target-a*x)/b) for x in (xl, xh))
    if a:
        points.extend(((target-b*y)/a, y) for y in (yl, yh))
    n2 = a*a+b*b
    px, py = target*a/n2, target*b/n2
    for r in (rl, rh):
        d = r-target*target/n2
        if d >= -EPS:
            t = math.sqrt(max(0., d)/n2)
            points.extend(((px-b*t, py+a*t), (px+b*t, py-a*t)))
    for x, y in points:
        if (xl-EPS <= x <= xh+EPS and yl-EPS <= y <= yh+EPS
                and rl-EPS <= x*x+y*y <= rh+EPS):
            return x, y
    return None


def log_error(f):
    return math.log10(1-f) if f < 1 else -math.inf


def solve(squares, log_strokes, k):
    weights = (math.sqrt(1-k/10), math.sqrt(k/10))
    reachable, overlaps = [], []
    witness = None
    for bounds in itertools.product(*squares):
        zlo = bounds[2][0]+bounds[3][0]
        zhi = bounds[2][1]+bounds[3][1]
        radii = (max(0., 1-zhi), min(1., 1-zlo))
        for rect in itertools.product(signed(bounds[0]), signed(bounds[1])):
            pts = candidates(rect, radii, weights)
            if not pts:
                continue
            fs = [weights[0]*x+weights[1]*y for x, y in pts]
            flo, fhi = max(-1., min(fs)), min(1., max(fs))
            # The target and its negative have exactly unit norm analytically.
            if radii[0] <= 1 <= radii[1]:
                if all(lo <= v <= hi for (lo, hi), v in zip(rect, weights)):
                    fhi = 1.
                if all(lo <= -v <= hi for (lo, hi), v in zip(rect, weights)):
                    flo = -1.
            lr = (log_error(fhi), log_error(flo))
            reachable.append(lr)
            for lo, hi in log_strokes:
                left, right = max(lo, lr[0]), min(hi, lr[1])
                if left > right:
                    continue
                overlaps.append((left, right))
                if witness is not None:
                    continue
                # Midpoint stays inside this branch and this original stroke.
                t = (left+right)/2
                xy = line_witness(rect, radii, weights, 1-10**t)
                if xy is None:
                    continue
                x, y = xy
                rest = 1-x*x-y*y
                sy = max(bounds[2][0], rest-bounds[3][1])
                sy = min(bounds[2][1], sy)
                sz = rest-sy
                if sy < -EPS or sz < -EPS:
                    continue
                c = [x, y, math.sqrt(max(0., sy)), math.sqrt(max(0., sz))]
                actual = log_error(weights[0]*x+weights[1]*y)
                if (all(contains(v*v, rs, EPS) for v, rs in zip(c, squares))
                        and abs(sum(v*v for v in c)-1) <= EPS
                        and contains(actual, log_strokes)):
                    witness = c
    return merge(reachable), merge(overlaps), witness


def load_reference(path):
    groups = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (int(row["k"]), float(row["delta"]))
            groups.setdefault(key, {})[row["metric"]] = row
    return groups


def clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    return value


def evaluate(source=SOURCE):
    groups = load_reference(source / "reference.csv")
    archived = {}
    with (source / "comparison.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            archived.setdefault((int(row["k"]), float(row["delta"])), {})[row["metric"]] = row
    stats = {r: dict(total=0, compatible=0, incompatible=0, missing_figure5=0,
                     missing_figure6=0, figure5_feasible=0) for r in ("training", "outside")}
    baselines = {r: {m: dict(figure5_joint_hits=0, figure6_hits=0, joint_hits=0)
                    for m in ("paper_pulse", "archived_model", "rectangular")}
                 for r in stats}
    rows = []
    for (k, delta), data in sorted(groups.items()):
        region = "training" if abs(delta) <= .4 else "outside"
        st = stats[region]
        st["total"] += 1
        sq = [intervals(data[key], True) for key in KEYS]
        logs = intervals(data["log10_error"])
        reachable, overlap, witness = solve(sq, logs, k)
        st["figure5_feasible"] += bool(reachable)
        if not all(sq):
            status = "missing_figure5"
        elif not logs:
            status = "missing_figure6"
        else:
            status = "compatible" if witness is not None else "incompatible"
        st[status] += 1
        weights = (math.sqrt(1-k/10), math.sqrt(k/10))
        actual = log_error(sum(a*b for a, b in zip(weights, witness))) if witness else None
        if overlap and witness is None:
            raise ArithmeticError(f"Unresolved witness: k={k}, delta={delta}")
        rows.append(dict(k=k, delta=delta, region=region, status=status,
                         figure5_intervals=sq, figure6_intervals=logs,
                         reachable_log10=reachable, intersection_log10=overlap,
                         witness=witness, witness_log10=actual))
        old = archived[(k, delta)]
        for model, counts in baselines[region].items():
            joint5 = all(old[key][model+"_inside"] == "True" for key in KEYS)
            hit6 = old["log10_error"][model+"_inside"] == "True"
            counts["figure5_joint_hits"] += joint5
            counts["figure6_hits"] += hit6
            counts["joint_hits"] += joint5 and hit6
    metrics = dict(schema_version=1, paper_reproduced=False, model="signed SU2",
                   geometric_epsilon=EPS, results=stats, archived_propagation=baselines,
                   input_sha256={name: hashlib.sha256((source/name).read_bytes()).hexdigest()
                                 for name in ("reference.csv", "comparison.csv")},
                   nonfinite_encoding="null lower log bound means minus infinity",
                   limitations=["Pointwise existence only; no common control waveform is constructed.",
                                "No author training, new propagation, tolerance change or parameter fitting."])
    return metrics, rows


def write(output, source=SOURCE):
    metrics, rows = evaluate(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(clean(metrics), ensure_ascii=False, indent=2,
                                 allow_nan=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({key: json.dumps(clean(value), separators=(",", ":"), allow_nan=False)
                        if isinstance(value, (list, tuple)) else
                        "" if value is None else value for key, value in row.items()})
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(write(args.output), ensure_ascii=False, indent=2, allow_nan=False))
