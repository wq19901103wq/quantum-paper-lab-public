"""Geometry-only lower bounds for FAST Fig.3; Python standard library."""
import argparse
import csv
import json
import math
from pathlib import Path

P = 0.8
N = 127 ** 2
M = 101 ** 2
OBSERVED = {"avg_hungarian": 0.5112, "avg_gnn": 0.5120,
            "max_hungarian": 1.82, "max_gnn": 1.93}
K = 32
NUMERICAL_ALLOWANCE = 1e-10  # absolute, initial lattice units
DIAMETER = 126 * math.sqrt(2)
POINTS = [(i, j, (1 if i == 0 else 4 if j == 0 or i == j else 8))
          for i in range(51) for j in range(i + 1)]
LIPSCHITZ = math.fsum(w * math.hypot(i, j) for i, j, w in POINTS) / M
SOURCE_SUM = {a: math.fsum((1 if r == 0 else 8*r) * max(0, a-r)
                           for r in range(64)) for a in range(1, 66)}
# Hoeffding upper bound; no numerical binomial-tail cancellation.
FAILURE_LOG = -2 * (N * P - M) ** 2 / N


def layer_expectation(distances, p=P, k=K):
    """E[min(nearest occupied distance,d[k-1])]; exact truncated layers.

    Ties can be processed separately: their geometric masses telescope.
    If all sites are empty this finite surrogate equals the truncation radius.
    """
    ds = sorted(distances)[:k]
    if not ds or not 0 <= p <= 1:
        raise ValueError("nonempty distances and probability in [0,1] required")
    q = 1 - p
    value = math.fsum(d * p * q**rank for rank, d in enumerate(ds))
    return value + ds[-1] * q**len(ds)


def local_distances(x, y, side=127):
    """A 17x17 patch contains the global nearest 32, including boundaries.

    From the nearest lattice site, choose six inward coordinates per axis.
    These 36 sites are within sqrt(2)*5.5 < 8.5 of the target. Every
    omitted site is >=8.5 away in at least one coordinate. Targets must
    lie inside the initial square, as they do throughout this scan.
    """
    half = (side - 1) // 2
    cx, cy = math.floor(x + 0.5), math.floor(y + 0.5)
    return [math.hypot(a-x, b-y)
            for a in range(max(-half, cx-8), min(half, cx+8)+1)
            for b in range(max(-half, cy-8), min(half, cy+8)+1)]


def nearest_bound(spacing):
    return math.fsum(w * layer_expectation(local_distances(spacing*i, spacing*j))
                     for i, j, w in POINTS) / M


def potential(spacing, a):
    target = math.fsum((1 if r == 0 else 8*r) * max(0, a-spacing*r)
                       for r in range(51))
    return (target - P * SOURCE_SUM[a]) / M


def potential_bound(spacing):
    value, a = max((potential(spacing, a), a) for a in SOURCE_SUM)
    return max(0., value), a


def merge_intervals(intervals):
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(hi, out[-1][1])
        else:
            out.append([lo, hi])
    return out


def excluded_intervals(rows, threshold, field="lower_bound"):
    """Every returned point has a Lipschitz-certified bound > threshold.

    Endpoints themselves can be equality; intervals are open there except
    physical endpoints whose sampled lower bounds strictly exceed threshold.
    """
    intervals = []
    for row in rows:
        radius = (row[field] - threshold) / LIPSCHITZ
        if radius > 0:
            intervals.append((max(1., row["spacing"]-radius),
                              min(1.26, row["spacing"]+radius)))
    return merge_intervals(intervals)


def build(step=0.001):
    if not 0 < step <= 0.26:
        raise ValueError("step must be in (0,0.26]")
    spacings = sorted(set([1., 1.26] +
                         [round(1+i*step, 12)
                          for i in range(int(0.26/step)+1)
                          if 1+i*step <= 1.26]))
    rows = []
    # A finite lower-bound surrogate is <=DIAMETER on all initial states.
    # Conditioning correction <= DIAMETER*eps/(1-eps); eps underflows here.
    # 1e-300 is a conservative representable upper bound, checked below.
    assert FAILURE_LOG < math.log(1e-300)
    correction = DIAMETER * 1e-300 / (1-1e-300)
    for s in spacings:
        nn = nearest_bound(s)
        pot, a = potential_bound(s)
        source_square_sum = math.fsum((1 if r == 0 else 8*r) * max(0, a-r)**2
                                      for r in range(64))
        variance = P*(1-P)*source_square_sum/M**2
        row = dict(spacing=s, nearest_lower=nn,
                   potential_lower=pot, potential_radius=a,
                   potential_variance=variance,
                   lower_bound=max(nn, pot)-correction-NUMERICAL_ALLOWANCE)
        for metric, value in OBSERVED.items():
            row["difference_lower_minus_" + metric] = row["lower_bound"]-value
            row["nearest_minus_" + metric] = nn-value
            row["potential_minus_" + metric] = pot-value
            threshold = value + (0.00005 if metric.startswith("avg") else 0.005)
            gap = pot-threshold-NUMERICAL_ALLOWANCE
            # Fixed geometry, independent shots: Cantelli for mean raw
            # potential, not for nearest-neighbour or assignment variance.
            row["batch1024_cantelli_" + metric] = (
                (variance/1024)/(variance/1024+gap*gap) if gap > 0 else None)
        rows.append(row)
    exclusions = {}
    for name, value in OBSERVED.items():
        tolerance = 0.00005 if name.startswith("avg") else 0.005
        exclusions[name] = excluded_intervals(rows, value+tolerance)
    return dict(paper="https://arxiv.org/html/2604.08669v1",
                paper_reproduced=False, loading=P, initial_side=127,
                target_side=101, unit="initial lattice spacing",
                statistic="analytic expectation lower bound, not 1024 shots",
                independent_instance_count=0, layers=K,
                nearest_tail_error_upper=DIAMETER*(1-P)**K,
                supply_failure_log_upper=FAILURE_LOG,
                conditioning_correction_upper=correction,
                lipschitz=LIPSCHITZ, step=step,
                numerical_allowance=NUMERICAL_ALLOWANCE,
                continuous_excluded_open_intervals=exclusions,
                continuous_claim_scope="expectation only; interval interior strict",
                batch1024_scope="pointwise Cantelli for potential only; not a simultaneous spacing test",
                rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--step", type=float, default=0.001)
    args = parser.parse_args()
    result = build(args.step)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, lineterminator="\n", fieldnames=list(result["rows"][0]))
        writer.writeheader()
        writer.writerows(result["rows"])
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}))
    print(json.dumps({"endpoints": [result["rows"][0], result["rows"][-1]],
                      "min_lower": min(result["rows"], key=lambda r:r["lower_bound"])}))


if __name__ == "__main__":
    main()
