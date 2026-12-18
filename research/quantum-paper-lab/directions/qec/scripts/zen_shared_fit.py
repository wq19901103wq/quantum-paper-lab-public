"""Jointly test Zen Fig. 21 grid acceptance and conditional-error labels."""

import argparse
import itertools
import csv
import json
import math
from pathlib import Path

import zen_fault_orders as zf
import zen_curve_classes as zc
import zen_orders as zo

ROOT = Path(__file__).resolve().parents[1]
GRID = [10 ** (-3 + 2.5 * i / 19) for i in range(20)]
ROUNDED = ((8.215, 8.225), (2.975, 2.985))


def hull(points):
    points = sorted(set(points))
    if len(points) <= 1:
        return points

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _segment_box(a, b, box):
    lo, hi = 0.0, 1.0
    for axis, (mn, mx) in enumerate(box):
        d = b[axis] - a[axis]
        if d == 0:
            if not mn <= a[axis] <= mx:
                return False
            continue
        t0, t1 = (mn - a[axis]) / d, (mx - a[axis]) / d
        lo, hi = max(lo, min(t0, t1)), min(hi, max(t0, t1))
        if lo > hi:
            return False
    return True


def intersects(h, box):
    if any(box[0][0] <= x <= box[0][1] and box[1][0] <= y <= box[1][1] for x, y in h):
        return True
    if len(h) == 1:
        return False
    edges = list(zip(h, h[1:] + h[:1])) if len(h) > 2 else [(h[0], h[-1])]
    if any(_segment_box(a, b, box) for a, b in edges):
        return True
    if len(h) < 3:
        return False
    return any(
        all(
            (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -1e-12
            for a, b in edges
        )
        for x in box[0]
        for y in box[1]
    )


def x_slice_bounds(h, interval):
    points = list(h)
    for boundary, keep_right in ((interval[0], True), (interval[1], False)):
        clipped = []
        if not points:
            break
        for a, b in zip(points, points[1:] + points[:1]):
            ina = a[0] >= boundary if keep_right else a[0] <= boundary
            inb = b[0] >= boundary if keep_right else b[0] <= boundary
            if ina:
                clipped.append(a)
            if ina != inb:
                t = (boundary - a[0]) / (b[0] - a[0])
                clipped.append((boundary, a[1] + t * (b[1] - a[1])))
        points = clipped
    return [min(p[1] for p in points), max(p[1] for p in points)] if points else None


def _mass(paths, p):
    n = len(paths) - 1
    w = zf.weights(p, n)
    return math.fsum(int(v) * x for v, x in zip(paths, w))


def witness(data, scale, box):
    """Try the printed center, then interior points in the rounding band."""
    ykey = "Q_over_p2" if scale == "raw" else "ln_Q_over_p2"
    points = [(r["minus_ln_A_over_p"], r[ykey]) for r in data]
    for x in [8.22, 8.216, 8.224, 8.2151, 8.2249]:
        span = x_slice_bounds(hull(points), (x, x))
        if span is None:
            continue
        lo, hi = max(span[0], box[1][0]), min(span[1], box[1][1])
        if hi < lo:
            continue
        center = 2.98 if scale == "raw" else math.log(2.98)
        y = center if lo <= center <= hi else (lo + hi) / 2
        for ids in itertools.combinations(range(len(points)), 3):
            (u, v), (a, b), (c, d) = [points[i] for i in ids]
            det = (a - u) * (d - v) - (b - v) * (c - u)
            if abs(det) < 1e-12:
                continue
            j = ((x - u) * (d - v) - (y - v) * (c - u)) / det
            k = ((y - v) * (a - u) - (x - u) * (b - v)) / det
            weights = [1 - j - k, j, k]
            if min(weights) < 0:
                continue
            xx, yy = [
                sum(w * points[i][col] for w, i in zip(weights, ids))
                for col in range(2)
            ]
            return dict(
                indices=ids,
                weights=weights,
                acceptance=xx,
                C=yy if scale == "raw" else math.exp(yy),
            )
    raise ValueError("unresolved intersection")


def all_joint():
    # Conditional Q alone does not identify the acceptance polynomial.
    archive = json.loads(zc.ARCHIVE.read_text())["joint"]
    saved = {r["class"]: r for r in archive["per_class"]}
    grouped = {}
    circuits = {}
    for r in archive["hits"]:
        cls = r["class"]
        if cls not in circuits:
            spec = saved[cls]
            gates, n = zo.schedules(
                tuple(map(int, spec["fan10"])),
                tuple(map(int, spec["fan11"])),
                tuple(spec["shared"]),
            )
            if not n:
                raise ValueError("empty gate class")
            circuits[cls] = zf.build_circuit(dict(zc.FIG["flag"], cx=gates))
        curve = zc._curves(circuits[cls], "flag", int(r["table"], 16))
        grouped.setdefault(curve, []).append((cls, r["table"]))
    if sum(map(len, grouped.values())) != 384:
        raise ValueError("incomplete archive")
    return grouped


def run():
    ref = json.loads((ROOT / "references/zen-fig9.json").read_text(encoding="utf-8"))
    table = json.loads(
        (ROOT / "references/zen-table1.json").read_text(encoding="utf-8")
    )
    zs = [word for word in table["code_generators"]["Surface-17"] if "Z" in word]
    layouts = json.loads(
        (ROOT / "results/zen-surface-layouts-20261216/metrics.json").read_text(
            encoding="utf-8"
        )
    )
    specs = {"printed_8e": ref["flag"]}
    rows, result = [], {}
    rawbox = ((8.215, 8.225), (2.975, 2.985))
    logbox = (rawbox[0], (math.log(rawbox[1][0]), math.log(rawbox[1][1])))
    exact = all_joint()
    members = {}
    for idx, ((accept, fail), keys) in enumerate(exact.items()):
        name = f"joint_{idx:03}"
        members[name] = keys
        layouts[name] = {
            "fault_paths": {"accepted_k": accept, "accepted_failed_k": fail}
        }
    for name in ("printed_8e", "9_0.stim", "9_5.stim", *members):
        if name == "printed_8e":
            paths = zf.decompose(zf.build_circuit(specs[name]), "flag", zs)
        else:
            paths = layouts[name]["fault_paths"]

        accepted, failed = paths["accepted_k"], paths["accepted_failed_k"]
        data = []
        for i, p in enumerate(GRID):
            # All three circuits have four H and sixteen CX gates: 3 and 15
            # non-identity Pauli labels per gate, respectively.
            accepted_mass = _mass(accepted, p)
            if accepted[0] != 3**4 * 15**16:
                raise ValueError("unexpected normalization")
            a = accepted_mass / accepted[0]
            q = _mass(failed, p) / accepted_mass
            row = {
                "circuit": name,
                "p_index": i,
                "p": p,
                "A": a,
                "Q": q,
                "minus_ln_A_over_p": -math.log(a) / p,
                "Q_over_p2": q / p**2,
                "ln_Q_over_p2": math.log(q / p**2),
            }
            rows.append(row)
            data.append(row)
        raw = hull([(r["minus_ln_A_over_p"], r["Q_over_p2"]) for r in data])
        logh = hull([(r["minus_ln_A_over_p"], r["ln_Q_over_p2"]) for r in data])
        result[name] = {
            "points": 20,
            "raw_vertices": len(raw),
            "raw_hull": raw,
            "raw_box_intersects": intersects(raw, rawbox),
            "raw_box": rawbox,
            "log_hull": logh,
            "log_box_intersects": intersects(logh, logbox),
            "log_box": logbox,
            "raw_bounds": {
                "acceptance": [min(x for x, y in raw), max(x for x, y in raw)],
                "error": [min(y for x, y in raw), max(y for x, y in raw)],
                "error_at_target_acceptance_interval": x_slice_bounds(raw, rawbox[0]),
            },
            "log_bounds": {
                "acceptance": [min(x for x, y in logh), max(x for x, y in logh)],
                "log_error": [min(y for x, y in logh), max(y for x, y in logh)],
                "log_error_at_target_acceptance_interval": x_slice_bounds(
                    logh, logbox[0]
                ),
            },
        }
        for scale, box in (("raw", rawbox), ("log", logbox)):
            if result[name][scale + "_box_intersects"]:
                result[name][scale + "_witness"] = witness(data, scale, box)
    return {
        "paper_reproduced": False,
        "scope": "Joint shared-weight compatibility of the nine-qubit grid acceptance and conditional-error fit labels.",
        "paper_values": {
            "Fig21a_grid_acceptance_exponent": 8.22,
            "Fig21b_grid_C": 2.98,
            "Fig9b_grid_C": 2.98,
            "rounding_intervals": [[8.215, 8.225], [2.975, 2.985]],
            "source": "Zen et al., PRX 15, 041012 (2025), Fig. 9b p.14 and Fig. 21 p.31; author repository commit 849341f5d7cf9051a721f5beb3bb4a6618e43e2a.",
        },
        "fit": {
            "paired_coordinates": ["-ln(A)/p", "Q/p^2"],
            "log_coordinates": ["-ln(A)/p", "ln(Q/p^2)"],
            "p_grid": GRID,
            "weights": "shared nonnegative weights summing to one across the same 20 paired p points",
        },
        "noise_model": "independent post-gate uniformly distributed nonidentity Pauli; 4 H gates × 3 labels and 16 CX gates × 15 labels",
        "joint_members": members,
        "joint_status": {
            scale: [name for name in members if result[name][scale + "_box_intersects"]]
            for scale in ("raw", "log")
        },
        "circuits": result,
        "rows": rows,
        "inputs": [
            "results/zen-joint-recovery-20261218/metrics.json",
            "references/zen-fig9.json",
            "references/zen-table1.json",
            "results/zen-surface-layouts-20261216/metrics.json",
        ],
        "dependencies": [
            "scripts/zen_shared_fit.py",
            "scripts/zen_fault_orders.py",
            "scripts/zen_curve_classes.py",
            "scripts/zen_surface17_lookup.py",
            "scripts/zen_orders.py",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    data = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(data["rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data["rows"])


if __name__ == "__main__":
    main()
