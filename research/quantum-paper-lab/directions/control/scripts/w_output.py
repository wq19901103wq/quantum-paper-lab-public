"""Global lower bounds for Lougovski Figs. 11/12 output-stage eq30 points.

The output-stage per-projection (eq30) matrix is orthogonal and arm
independent: the single-arm amplitude loss rescales every row of the lossless
interferometer by a positive scalar that cancels when the row is normalised.
For 2+2 and 1+3 block-product pure states with q = 0.1 the single-excitation
weight u on the left block satisfies u(1-u) <= 3R/8, i.e. u in [0, v] or
[1-v, 1] with v = (1-sqrt(1-1.5R))/2.  For each row of the orthogonal matrix
the per-row squared norm on the left block is w_i, and Cauchy-Schwarz gives
F_i <= (sqrt(u w_i) + sqrt((1-u)(1-w_i)))^2.  Orthogonality gives sum F = 1,
so sum F^2 is bounded by the square sum obtained by saturating the row with
the largest cap x (x >= 1/2, otherwise fill several bins with x).  The lower
bound for the class is the minimum over partitions and the two roots.

For mixtures, bound each row by a concave envelope in sqrt(u*(1-u))
and condition the mixture weights on single excitation. The bound is
attained on both 2+2 curves by an explicit block product.

Only Python 3 standard library.  Writes a concise metrics.json and a
rectangular LF comparison.csv into the directory of --output.
"""
import argparse
import csv
import hashlib
import importlib.util
import itertools as it
import json
import math
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
TOL = 0.02
Q = 0.1
LOSS_CSV = CONTROL / "results/w-state-20261214/loss.csv"
PREV_COMPARISON = CONTROL / "results/w-loss-bounds-20261215/comparison.csv"

_SPEC = importlib.util.spec_from_file_location(
    "w_loss_bounds", Path(__file__).resolve().parent / "w_loss_bounds.py")
w = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(w)


def root(R):
    """Small root v of u(1-u)=3R/8; feasible u in [0,v] u [1-v,1] (R<=2/3)."""
    return (1 - math.sqrt(max(0.0, 1.0 - 1.5 * R))) / 2


def row_weights(m, left):
    return [sum(row[j] * row[j] for j in left) for row in m]


def caps_at(weights, u):
    out = []
    for wi in weights:
        t = math.sqrt(u * wi) + math.sqrt(max(0.0, (1.0 - u) * (1.0 - wi)))
        out.append(t * t)
    return out


def xonly_sq(x):
    """max sum F^2 over F>=0, sum F = 1, each F_i <= x (fill largest bins)."""
    if x <= 0.0:
        return 0.0
    if x >= 0.5 - 1e-15:
        return x * x + (1.0 - x) * (1.0 - x)
    k = int(math.floor(1.0 / x + 1e-12))
    rem = 1.0 - k * x
    return k * x * x + rem * rem


def max_sq_vertices(caps):
    """Exact max sum F_i^2 over F>=0, sum F = 1, F_i <= caps[i].

    The feasible polytope is the intersection of the box [0, caps] and the
    simplex sum F = 1.  Sum F^2 is convex, so the maximum is attained at a
    vertex: a subset of coordinates saturate their cap and at most one
    coordinate is left free with the remainder.
    """
    n = len(caps)
    best = 0.0
    for subset in range(1 << n):
        sat = 0.0
        sq = 0.0
        for i in range(n):
            if subset >> i & 1:
                sat += caps[i]
                sq += caps[i] * caps[i]
        if sat > 1.0 + 1e-14:
            continue
        rem = 1.0 - sat
        if -1e-14 <= rem <= 1e-14:
            if sq > best:
                best = sq
            continue
        for ell in range(n):
            if not (subset >> ell & 1) and rem <= caps[ell] + 1e-14:
                val = sq + rem * rem
                if val > best:
                    best = val
                break
    return best


def partition_lb(m, left, u):
    weights = row_weights(m, left)
    caps = caps_at(weights, u)
    return (1.0 - max_sq_vertices(caps),
            1.0 - xonly_sq(max(caps)), max(caps), weights, caps)


def parts_for(cut):
    if cut == "2+2":
        return list(it.combinations(range(4), 2))
    if cut == "1+3":
        return [(j,) for j in range(4)]
    return []


def class_lb(m, cut, R):
    """Lower bound over all partitions and both roots, plus monotonicity flag.

    A valid global class bound only needs feasible u inside [0,v] u [1-v,1]
    and every row cap monotone there; the monotonicity prerequisites are
    v <= min w_i and max w_i <= 1-v for the row weights w_i of each partition.
    """
    v = root(R)
    best = None
    monotone_ok = True
    for p in parts_for(cut):
        ws = row_weights(m, p)
        if ws and (min(ws) < v - 1e-9 or max(ws) > 1.0 - v + 1e-9):
            monotone_ok = False
        for u in (v, 1.0 - v):
            lb, lbx, x, _, caps = partition_lb(m, p, u)
            if best is None or lb < best["lb"]:
                best = {"lb": lb, "lb_xonly": lbx, "partition": list(p),
                        "root": u, "x": x, "sum_caps": sum(caps)}
    return best, monotone_ok


def mixture_bound(m, cut, R):
    """Bound for mixtures across partitions. Separable states also obey 2+2."""
    pairs = parts_for("2+2" if cut == "separable" else cut)
    a = min(min(wi, 1 - wi) for part in pairs for wi in row_weights(m, part))
    t = math.sqrt(3 * R / 8)
    threshold = math.sqrt(a * (1 - a))
    if t >= threshold:
        return 0.0
    x = 0.5 + (0.5 - a) * math.sqrt(1 - 4 * t*t) + 2 * threshold * t
    return max(0.0, 2 * x * (1 - x))


def saturating_state(fig, R, m):
    """Reconstruct a normalized product ket and evaluate it without the bound."""
    eta = 0.5 if fig == 11 else 0.55
    v = root(R)
    r = 0.75 * Q**2 * R / (1 - Q + math.sqrt((1 - Q)**2 - 1.5 * Q**2 * R))
    p = 1 - Q - r
    z = [math.sqrt(Q / p * block * mode)
         for block in (1 - v, v) for mode in (eta, 1 - eta)]
    return w.describe(z, [(0, 1), (2, 3)], m, "eq30", R)


def output_matrix(fig, arm):
    """Output-stage eq30 matrix; positive arm scalars cancel under row norm."""
    return w.network(fig, "output", arm, "eq30")


def orthogonality_error(m):
    """max |dot(row_i,row_j) - delta_ij|; orthogonal real rows => unitary."""
    err = 0.0
    for i in range(4):
        for j in range(4):
            err = max(err, abs(w.dot(m[i], m[j]) -
                               (1.0 if i == j else 0.0)))
    return err


def _key(r):
    return tuple(r[k] for k in ("figure", "stage", "arm", "mode", "cut", "R"))


def run(output):
    with LOSS_CSV.open() as f:
        rows = list(csv.DictReader(f))
    source_sha = hashlib.sha256(LOSS_CSV.read_bytes()).hexdigest()
    sel = [r for r in rows if r["stage"] == "output" and r["mode"] == "eq30"]
    if len(sel) != 148:
        raise ValueError("expected 148 output/eq30 rows, got %d" % len(sel))

    with PREV_COMPARISON.open() as f:
        previous = {_key(r): r for r in csv.DictReader(f)}
    missing = [r for r in sel if _key(r) not in previous]
    if missing:
        raise KeyError("missing archived rows: %s" % missing[0])

    # Output/eq30 is arm independent: verify and reuse one matrix per figure.
    max_orth = 0.0
    for fig in (11, 12):
        for arm in range(4):
            max_orth = max(max_orth, orthogonality_error(output_matrix(fig, arm)))
        for arm in range(1, 4):
            a = output_matrix(fig, 0)
            b = output_matrix(fig, arm)
            diff = max(abs(a[i][j] - b[i][j])
                       for i in range(4) for j in range(4))
            if diff > 1e-12:
                raise ValueError("output/eq30 matrix depends on arm")

    if max_orth > 1e-12:
        raise ValueError("row caps require an orthonormal basis")
    records = []
    for r in sel:
        fig = int(r["figure"])
        cut = r["cut"]
        R = float(r["R"])
        paper = float(r["paper"])
        arch = previous[_key(r)]
        upper = float(arch["delta"])
        prev_cond = arch["condition"]
        m = output_matrix(fig, 0)
        if cut == "separable":
            lb = 0.0
            lbx = 0.0
            best = None
            mono = True
            condition = "unresolved_separable"
        else:
            best, mono = class_lb(m, cut, R)
            if not mono:
                raise ValueError("cannot bound both intervals by the endpoints")
            lb = best["lb"]
            lbx = best["lb_xonly"]
            condition = ("certified_above" if lb - paper > TOL + 1e-9
                         else "inside_band_not_certificate")
        mixed = mixture_bound(m, cut, R)
        if mixed > upper + 1e-9:
            raise ValueError("mixture bound exceeds archived feasible value")
        state = saturating_state(fig, R, m) if cut == "2+2" else None
        if state and max(abs(mixed - state["delta"]), abs(mixed - lb)) > 1e-12:
            raise ValueError("2+2 construction does not attain the bound")
        rec = dict(mixture_lower_bound=mixed, diff_mixed=mixed - paper,
                   constructed_delta=state["delta"] if state else "",
                   constraint_error=state["constraint_error"] if state else "",
                   figure=r["figure"], stage=r["stage"], arm=r["arm"],
                   mode=r["mode"], cut=cut, R=R, paper=paper,
                   feasible_upper=upper, prev_condition=prev_cond,
                   lower_bound=lb, lower_bound_xonly=lbx,
                   diff_lb=lb - paper, diff_upper=upper - paper,
                   best_partition=(json.dumps(best["partition"])
                                   if best else ""),
                   best_root=(best["root"] if best else ""),
                   sum_caps=(best["sum_caps"] if best else ""),
                   monotone_ok=1 if mono else 0,
                   pinned=(1 if cut in ("2+2", "1+3")
                           and abs(upper - lb) < 1e-9 else 0),
                   condition=condition)
        records.append(rec)

    counts = {"certified_above": 0, "inside_band_not_certificate": 0,
              "unresolved_separable": 0}
    by_figure_cut = {}
    for rec in records:
        counts[rec["condition"]] += 1
        key = (rec["figure"], rec["cut"])
        cell = by_figure_cut.setdefault("-".join(key),
                                        {"certified_above": 0,
                                         "inside_band_not_certificate": 0,
                                         "unresolved_separable": 0,
                                         "n": 0})
        cell[rec["condition"]] += 1
        cell["n"] += 1

    metrics = dict(
        scope="Lougovski arXiv:0903.0851v1 Figs. 11/12, output-stage "
              "eq30 per-projection normalisation: rigorous class lower "
              "bounds and exact 2+2 minima including mixtures",
        max_construction_gap=max(abs(r["constructed_delta"] - r["mixture_lower_bound"])
                                 for r in records if r["cut"] == "2+2"),
        max_constraint_error=max(r["constraint_error"] for r in records if r["cut"] == "2+2"),
        tolerance=TOL, rows=len(records),
        distinct_points=len({(r["figure"], r["cut"], r["R"]) for r in sel}),
        output_arm_equivalent=True, max_orthogonality_error=max_orth,
        source=str(LOSS_CSV.relative_to(CONTROL)),
        source_sha256=source_sha,
        previous=str(PREV_COMPARISON.relative_to(CONTROL)),
        root_condition="2+2/1+3 at q=0.1: u(1-u)<=3R/8, "
                       "u in [0,v] u [1-v,1], v=(1-sqrt(1-1.5R))/2",
        cap_rule="F_i<=(sqrt(u w_i)+sqrt((1-u)(1-w_i)))^2; sum F=1; "
                 "sum F^2 saturated from the largest cap x",
        counts=counts, by_figure_cut=by_figure_cut,
        monotonicity_checked=True, monotone_ok=True,
        max_abs_diff_lb_paper=max(abs(r["diff_lb"]) for r in records if r["cut"] != "separable"),
        max_abs_diff_upper_paper=max(abs(r["diff_upper"]) for r in records),
    )
    out_path = Path(output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    fieldnames = list(records[0].keys())
    with out_path.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("source_sha256",)}, indent=2,
                     allow_nan=False))
