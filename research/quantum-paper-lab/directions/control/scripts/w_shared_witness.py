"""Test archived fully separable witnesses over the common angle interval."""

import argparse
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
COHORTS = CONTROL / "results/w-cohorts-20261216/metrics.json"
ANGLE = CONTROL / "results/w-common-angle-20261217/metrics.json"
SOURCE = CONTROL / "results/w-state-20261214/loss.csv"
Q = 0.1
TOL = 0.02
LIPSCHITZ = 8.0
SUBDIVISIONS = 4096
BASE_ETA = {11: 0.50, 12: 0.55}

_spec = importlib.util.spec_from_file_location(
    "w_reflectivity_local", CONTROL / "scripts/w_reflectivity.py"
)
wr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wr)


def input_singles(components, expected_r=None):
    """Return unnormalized single-excitation amplitudes and mixture weight."""
    result = []
    q = vacuum = mass = 0.0
    for item in components:
        weight = item["weight"]
        local = item["local"]
        local = [
            tuple(z / math.sqrt(abs(pair[0]) ** 2 + abs(pair[1]) ** 2) for z in pair)
            for pair in local
        ]
        if weight < 0:
            raise ValueError("negative mixture weight")
        mass += weight
        vacuum += weight * math.prod(abs(pair[0]) ** 2 for pair in local)
        amps = []
        for j in range(4):
            amp = local[j][1]
            for k in range(4):
                if k != j:
                    amp *= local[k][0]
            amps.append(amp)
        q += weight * sum(abs(z) ** 2 for z in amps)
        result.append((weight, amps))
    if abs(q - Q) > 1e-10:
        raise ValueError(f"archived witness single-excitation mass is {q}")
    if abs(mass - 1) > 1e-10:
        raise ValueError("mixture normalization")
    if (
        expected_r is not None
        and abs(8 * vacuum * (1 - vacuum - q) / (3 * q * q) - expected_r) > 1e-10
    ):
        raise ValueError("wrong R")
    return result, q


def delta_for(components, q, eta):
    matrix = wr.network(eta)
    clicks = [0.0] * 4
    for weight, amps in components:
        for i, row in enumerate(matrix):
            clicks[i] += weight * abs(sum(row[j] * amps[j] for j in range(4))) ** 2
    f = [v / q for v in clicks]
    return 1.0 - sum(v * v for v in f)


def certified_upper(components, q, fig, low, high, bins=SUBDIVISIONS):
    """Grid maximum plus a global derivative bound covers every closed subinterval."""
    theta0 = math.asin(math.sqrt(BASE_ETA[fig]))
    step = (high - low) / bins
    maximum = -math.inf
    for k in range(bins + 1):
        delta = low + (high - low) * k / bins
        theta = theta0 + delta
        maximum = max(maximum, delta_for(components, q, math.sin(theta) ** 2))
    # For the product of two real beam-splitter rotations, ||dM/dtheta|| <= 2.
    # A normalized conditional single-excitation density then gives |d Delta/dtheta| <= 8.
    return maximum + LIPSCHITZ * step / 2, maximum, step


def load_inputs():
    angle = json.loads(ANGLE.read_text(encoding="utf-8"))
    if len(angle["common_delta_intervals"]) != 1:
        raise ValueError("expected one closed common-angle interval")
    span = angle["common_delta_intervals"][0]
    with SOURCE.open(newline="", encoding="utf-8") as f:
        targets = {
            (int(r["figure"]), float(r["R"])): float(r["paper"])
            for r in csv.DictReader(f)
            if r["stage"] == "output"
            and r["mode"] == "eq30"
            and r["cut"] == "separable"
            and r["arm"] == "1"
        }
    cohorts = json.loads(COHORTS.read_text(encoding="utf-8"))
    return span, targets, cohorts


def run(output):
    span, targets, cohorts = load_inputs()
    witnesses = {float(w["R"]): w for w in cohorts["witnesses"]}
    records = []
    for fig in (11, 12):
        theta0 = math.asin(math.sqrt(BASE_ETA[fig]))
        for i in range(1, 7):
            R = i / 10
            paper = targets[(fig, R)]
            witness = witnesses.get(R)
            if witness is None:
                records.append(
                    dict(
                        figure=fig,
                        R=R,
                        paper_delta=paper,
                        lower_tolerance=paper - TOL,
                        witness_source="",
                        witness_delta="",
                        interval_low=span["low"],
                        interval_high=span["high"],
                        interval_upper_bound="",
                        max_sampled_delta="",
                        upper_margin="",
                        status="缺少该 R 的归档见证",
                        subdivisions=0,
                        endpoint_low="",
                        endpoint_mid="",
                        endpoint_high="",
                    )
                )
                continue
            components, q = input_singles(witness["components"], R)
            upper, sampled, step = certified_upper(
                components, q, fig, span["low"], span["high"]
            )
            mid = (span["low"] + span["high"]) / 2
            theta_low = theta0 + span["low"]
            theta_high = theta0 + span["high"]
            values = [
                delta_for(components, q, math.sin(theta) ** 2)
                for theta in (theta_low, theta0 + mid, theta_high)
            ]
            baseline = delta_for(components, q, BASE_ETA[fig])
            status = "排除" if upper < paper - TOL else "未排除"
            records.append(
                dict(
                    figure=fig,
                    R=R,
                    paper_delta=paper,
                    lower_tolerance=paper - TOL,
                    witness_source="w-cohorts-20261216",
                    witness_delta=witness["observed"]["delta"],
                    baseline_delta=baseline,
                    baseline_difference=baseline - paper,
                    interval_low=span["low"],
                    interval_high=span["high"],
                    interval_upper_bound=upper,
                    max_sampled_delta=sampled,
                    upper_margin=upper - (paper - TOL),
                    status=status,
                    subdivisions=SUBDIVISIONS,
                    endpoint_low=values[0],
                    endpoint_mid=values[1],
                    endpoint_high=values[2],
                )
            )
    metrics = dict(
        task="fixed archived fully separable witness check over common angle interval",
        paper_reproduced=False,
        tolerance=TOL,
        q=Q,
        model=dict(
            R="8pr/(3q^2), archived large-p root",
            eta_by_figure=BASE_ETA,
            angle_offset_interval=span,
            loss="output arm, power transmission 0.60; Eq. (30) row normalization",
            network="same real 4x4 two-beam-splitter network as w_reflectivity",
        ),
        source_files=[str(p.relative_to(CONTROL)) for p in (SOURCE, ANGLE, COHORTS)],
        source_sha256={
            str(p.relative_to(CONTROL)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (SOURCE, ANGLE, COHORTS)
        },
        subdivision_count=SUBDIVISIONS,
        derivative_bound_per_radian=LIPSCHITZ,
        records=records,
        limitations=[
            "Only four archived Fig. 12 R witnesses (0.1, 0.3, 0.4, 0.5) are available; the same fixed input states are also propagated through Fig. 11 network.",
            "No witnesses for R=0.2 or 0.6; no interpolation or new state search.",
            "A non-exclusion result does not establish curve compatibility.",
            "The derivative enclosure uses binary64 arithmetic and a proved analytic Lipschitz constant, not directed rounding.",
            "Output-arm loss placement and digitized graph values are inherited assumptions.",
        ],
    )
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = run(args.output)
    print(
        json.dumps(
            {
                "records": len(result["records"]),
                "excluded": sum(r["status"] == "排除" for r in result["records"]),
                "missing": sum(
                    r["status"] == "缺少该 R 的归档见证" for r in result["records"]
                ),
            },
            ensure_ascii=False,
        )
    )
