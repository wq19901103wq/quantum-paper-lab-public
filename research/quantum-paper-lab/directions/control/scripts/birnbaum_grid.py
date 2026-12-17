"""Diagnose whether Birnbaum Supplementary Fig. 1 zz detuning used a solver grid."""
import argparse
import bisect
import csv
import birnbaum_zz as zz
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RUN = BASE / "results/birnbaum-zz-20261215"
LIMITS = {"T": 4.17899 / (2 * 5302.13),
          "log10_g2": 4.17899 / (2 * 35.001)}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def infer_grid(xs, steps=(0.005, 0.0025, 0.001, 0.0005, 0.00025)):
    """Rank lattices from x coordinates alone; optimize phase and report errors."""
    out = []
    for h in steps:
        phases = [((x / h) % 1.0) for x in xs]
        # Circular mean gives phase modulo one grid interval.
        a = sum(math.cos(2 * math.pi * p) for p in phases)
        b = sum(math.sin(2 * math.pi * p) for p in phases)
        phase = (math.atan2(b, a) / (2 * math.pi)) % 1.0
        origin = phase * h
        residuals = [abs((x - origin) / h - round((x - origin) / h)) * h for x in xs]
        out.append({"step": h, "origin_phase": origin,
                    "median_abs_x_residual": sorted(residuals)[len(residuals)//2],
                    "max_abs_x_residual": max(residuals),
                    "within_0.0005": sum(r <= 0.0005 for r in residuals)})
    return sorted(out, key=lambda r: (r["median_abs_x_residual"], r["max_abs_x_residual"]))


def affine(rows):
    """Eliminate a shared intercept from |a*computed+b-paper| <= limit."""
    low, high = 0., math.inf
    lower = upper = None
    for i in rows:
        for j in rows:
            dx = j["computed"] - i["computed"]
            dy = j["paper"] - i["paper"] + 2 * LIMITS["T"]
            if dx == 0 and dy < 0:
                return dict(feasible=False, equal_prediction_conflict=[i["index"], j["index"]])
            if dx < 0 and dy/dx > low:
                low, lower = dy/dx, [i["index"], j["index"]]
            if dx > 0 and dy/dx < high:
                high, upper = dy/dx, [i["index"], j["index"]]
    return dict(feasible=low <= high, min_scale=low, max_scale=high if upper else None,
                lower_indices=lower, upper_indices=upper)


def offsets(points, states):
    """Finite diagnostic on existing states. Require full coverage at each shift."""
    xs = sorted(states)
    covered, feasible = 0, []
    for k in range(-120, 121):
        low, high = 0., math.inf
        for p in points:
            x = p["x"] + k / 4000
            j = bisect.bisect_left(xs, x)
            t = min(xs[max(0, j-1):j+1], key=lambda z: abs(z-x))
            if abs(x-t) > .0025 + 1e-12:
                break
            m = states[t]["n4_transmission"]
            low = max(low, (p["paper"] - LIMITS["T"])/m)
            high = min(high, (p["paper"] + LIMITS["T"])/m)
        else:
            covered += 1
            if low <= high:
                feasible.append([k/4000, low, high])
    return dict(shifts=241, full_coverage=covered, feasible=feasible)


def load_states(path):
    rows = [{k: float(v) for k, v in row.items()} for row in read_csv(path)]
    states = {s["x"]: s for s in rows}
    if len(states) != len(rows):
        raise ValueError("duplicate detuning")
    for r in rows:
        zz.check(r)
    return states


def compare(points, states, step):
    nodes = [round(round(p["x"]/step)*step, 6) if step else p["x"] for p in points]
    ps = [dict(p, x=x) for p, x in zip(points, nodes)]
    metrics, rows = zz.compare(ps, [states[x] for x in sorted(set(nodes))])
    rows = [dict(r) for r in rows]
    for p, row in zip(points, rows):
        row.update(step=step, node=row["x"], x=p["x"])
    return metrics, rows


def calculate(peaks):
    refs = zz.data()
    states = load_states(RUN / "states.csv")
    old = json.loads((RUN / "metrics.json").read_text())
    full, rows = compare(refs, states, 0)
    if full["curves"] != old["curves"] or len(states) != full["detunings"]:
        raise ValueError("original curves changed")
    t = [p for p in rows if p["quantity"] == "T"]
    regions = {}
    for name, part in (("whole", t), ("left", [p for p in t if -1.03 <= p["x"] <= -.97]),
                       ("right", [p for p in t if .97 <= p["x"] <= 1.03])):
        regions[name] = dict(points=len(part), affine=affine(part), shift_scan=offsets(part, states))
    peak = [p for p in refs if .97 <= abs(p["x"]) <= 1.03]
    grids = {}
    new = load_states(peaks)
    for h in (0, .005, .001):
        result, points = compare(peak, new if h else states, h)
        grids[str(h)] = result
        if h:
            rows.extend(points)
    if {p["node"] for p in rows if p["step"]} != set(new):
        raise ValueError("unexpected set of nodes")
    return dict(full=full, regions=regions, grids=grids, peak_nodes=len(new),
                x_only=infer_grid(sorted({p["x"] for p in t})), paper_reproduced=False), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--peaks", type=Path,
                        default=BASE / "results/birnbaum-grid-20261217/peaks.csv")
    args = parser.parse_args()
    metrics, rows = calculate(args.peaks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    zz.write_csv(args.output.with_name("comparison.csv"), rows)


if __name__ == "__main__":
    main()
