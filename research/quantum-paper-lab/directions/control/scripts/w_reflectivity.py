"""Invert the Fig. 11/12 2+2 output-stage curve over splitter reflectivity."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
SOURCE = CONTROL / "results/w-state-20261214/loss.csv"
OLD = CONTROL / "results/w-output-20261215/comparison.csv"
TOL = 0.02
Q = 0.1


def network(eta):
    r, t = math.sqrt(eta), math.sqrt(1 - eta)
    a = [[r, t, 0, 0], [t, -r, 0, 0], [0, 0, r, t], [0, 0, t, -r]]
    b = [[row[i] for i in (0, 2, 1, 3)] for row in a]
    return [
        [sum(b[i][k] * a[k][j] for k in range(4)) for j in range(4)] for i in range(4)
    ]


def state(R, eta):
    v = (1 - math.sqrt(1 - 1.5 * R)) / 2
    r = 0.75 * Q**2 * R / ((1 - Q) + math.sqrt((1 - Q) ** 2 - 1.5 * Q**2 * R))
    p = 1 - Q - r
    # Align the heavier block with the larger row mass. For a<v the
    # spare multi-excitation budget can be placed inside the first block.
    u = min(eta, 1 - eta, v)
    left = 1 - u if eta >= 0.5 else u
    z = [
        math.sqrt(Q / p * mass * mode)
        for mass in (left, 1 - left)
        for mode in (eta, 1 - eta)
    ]
    extra = max(0, r - Q**2 * u * (1 - u) / p) / (p + Q * (1 - left))
    A = (1, z[0], z[1], math.sqrt(extra))
    B = (1, z[2], z[3], 0)
    psi = [math.sqrt(p) * b * a for b in B for a in A]
    q = sum(abs(psi[1 << i]) ** 2 for i in range(4))
    r_multi = sum(abs(x) ** 2 for i, x in enumerate(psi) if bin(i).count("1") > 1)
    actual = 8 * abs(psi[0]) ** 2 * r_multi / (3 * q * q)
    assert abs(sum(x * x for x in psi) - 1) < 1e-13
    return [psi[1 << i] / math.sqrt(q) for i in range(4)], q, actual


def evaluate(R, eta):
    ket, q, actual = state(R, eta)
    m = network(eta)
    f = [abs(sum(row[j] * ket[j] for j in range(4))) ** 2 for row in m]
    delta = sum(x * (1 - x) for x in f)
    return delta, max(abs(q - Q), abs(actual - R)), f


def minimum(R, eta):
    a = min(eta, 1 - eta)
    angle = math.asin(math.sqrt(a)) - math.asin(math.sqrt(1.5 * R)) / 2
    return 0.5 * math.sin(2 * max(0, angle)) ** 2


def intervals(R, paper):
    # Invert the monotone branch on [v,1/2], then reflect about 1/2.
    low, high = max(0.0, paper - TOL), min(minimum(R, 0.5), paper + TOL)
    if low > high:
        return []

    def inverse(d):
        return (
            math.sin((math.asin(math.sqrt(1.5 * R)) + math.asin(math.sqrt(2 * d))) / 2)
            ** 2
        )

    start = inverse(low) if low > 0 else 0.0
    if high == minimum(R, 0.5):
        return [(start, 1 - start)]
    end = inverse(high)
    return [(start, end), (1 - end, 1 - start)]


def run(output):
    with SOURCE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    selected = [
        r
        for r in rows
        if r["stage"] == "output"
        and r["mode"] == "eq30"
        and r["cut"] == "2+2"
        and r["arm"] == "1"
    ]
    with OLD.open(newline="") as f:
        old = list(csv.DictReader(f))
    old_map = {
        (int(r["figure"]), float(r["R"])): r
        for r in old
        if r["stage"] == "output"
        and r["mode"] == "eq30"
        and r["cut"] == "2+2"
        and r["arm"] == "1"
    }
    result = []
    for row in selected:
        fig, R, paper = int(row["figure"]), float(row["R"]), float(row["paper"])
        spans = intervals(R, paper)
        eta0 = 0.5 if fig == 11 else 0.55
        old_row = old_map[(fig, R)]
        old_delta = float(old_row["constructed_delta"])
        old_distance = old_delta - paper
        result.append(
            dict(
                figure=fig,
                R=R,
                paper_delta=paper,
                allowed_delta=[paper - TOL, paper + TOL],
                eta_intervals=[list(x) for x in spans],
                reachable=bool(spans),
                eta_fixed=eta0,
                fixed_delta=evaluate(R, eta0)[0],
                fixed_distance=evaluate(R, eta0)[0] - paper,
                previous_delta=old_delta,
                previous_distance=old_distance,
                old_fixed_within=abs(old_distance) <= TOL,
                endpoint_constraint_error=max(
                    (evaluate(R, x)[1] for s in spans for x in s), default=None
                ),
            )
        )
    groups = {}
    for fig in (11, 12):
        rs = [r for r in result if r["figure"] == fig]
        common = [[0.0, 1.0]]
        for row in rs:
            common = intersect(common, row["eta_intervals"])
        example = 0.54 if fig == 11 else 0.59
        groups[str(fig)] = dict(
            points=len(rs),
            example_eta=example,
            example_deltas=[evaluate(row["R"], example)[0] for row in rs],
            common_eta_intervals=common,
            individually_reachable=sum(r["reachable"] for r in rs),
            old_fixed_within=sum(r["old_fixed_within"] for r in rs),
        )
    metrics = dict(
        task="2+2 reflectivity interval inversion; analytic continuation of the paper's real beam-splitter network",
        source=str(SOURCE.relative_to(CONTROL)),
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        previous=str(OLD.relative_to(CONTROL)),
        tolerance=TOL,
        model=dict(
            q=Q,
            loss_location="output",
            power_transmission=0.60,
            normalization="Eq. (30), row by row",
            eta_domain=[0, 1],
        ),
        groups=groups,
        records=result,
    )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    fields = list(result[0])
    with output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for row in result:
            w.writerow(
                {
                    k: json.dumps(v, separators=(",", ":"))
                    if isinstance(v, (list, dict))
                    else v
                    for k, v in row.items()
                }
            )
    return metrics


def intersect(left, right):
    out = []
    for a, b in left:
        for c, d in right:
            lo, hi = max(a, c), min(b, d)
            if lo <= hi:
                out.append([lo, hi])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.output)["groups"], indent=2))
