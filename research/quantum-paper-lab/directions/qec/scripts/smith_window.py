"""Numerically locate the 5-in-27 strict-advantage interval."""

import argparse
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

import fern_two_pauli as fern


OUTER = 27
PHYSICAL_QUBITS = 5 * OUTER
FIXED_P = (0.227091, 0.22709219521934815)
HASHING_ZERO = 0.22709219521934815
GRID_COUNT = 400
SEARCH_DOMAIN = (0.20, 0.24)
ROOT_WIDTH = 5e-12
ROOT_ITERATIONS = 80
SOURCE = "Smith & Smolin, arXiv:quant-ph/0604107v2, p.4"


def h2(p):
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def hashing(p):
    return 1 - h2(p) - p


@lru_cache(maxsize=1024)
def rate(p):
    entropy = (
        fern.x_conditional_entropy(OUTER, p / 2)
        + 1
        - fern.z_parity_information(OUTER, p / 2)
    )
    return (1 - entropy) / PHYSICAL_QUBITS


def bisection(function, lo, hi):
    flo, fhi = function(lo), function(hi)
    if flo == 0:
        return dict(
            root=lo, bracket=[lo, lo], bracket_width=0.0, residual=0.0, iterations=0
        )
    if fhi == 0:
        return dict(
            root=hi, bracket=[hi, hi], bracket_width=0.0, residual=0.0, iterations=0
        )
    if flo * fhi >= 0:
        raise ValueError("root is not bracketed")
    iterations = 0
    while hi - lo > ROOT_WIDTH and iterations < ROOT_ITERATIONS:
        mid = (lo + hi) / 2
        fm = function(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
        iterations += 1
    root = (lo + hi) / 2
    return dict(
        root=root,
        bracket=[lo, hi],
        bracket_width=hi - lo,
        residual=function(root),
        iterations=iterations,
    )


def crossings(function, grid):
    roots = []
    previous_p, previous_y = grid[0], function(grid[0])
    for p in grid[1:]:
        value = function(p)
        if previous_y * value < 0:
            roots.append(bisection(function, previous_p, p))
        previous_p, previous_y = p, value
    return roots


def calculate():
    grid = [
        SEARCH_DOMAIN[0] + (SEARCH_DOMAIN[1] - SEARCH_DOMAIN[0]) * i / GRID_COUNT
        for i in range(GRID_COUNT + 1)
    ]
    zero_roots = crossings(rate, grid)
    hash_roots = crossings(lambda p: rate(p) - hashing(p), grid)
    if len(zero_roots) != 1 or len(hash_roots) != 1:
        raise ArithmeticError("expected one zero-rate and one hashing crossing")
    left, right = hash_roots[0], zero_roots[0]
    if left["root"] >= right["root"]:
        raise ArithmeticError("crossings do not bound a positive interval")

    fixed = []
    for p in FIXED_P:
        r, h = rate(p), hashing(p)
        fixed.append(
            dict(
                total_p=p,
                fern_single_axis_p=p / 2,
                channel=dict(pI=1 - p, pX=p / 2, pY=0.0, pZ=p / 2),
                code="5 in 27",
                physical_qubits=PHYSICAL_QUBITS,
                rate_per_physical_qubit=r,
                zero_baseline=0.0,
                hashing_rate=h,
                rate_minus_hashing=r - h,
                strict_advantage=(r > 0 and r > h),
            )
        )

    hashing_zero = bisection(hashing, *SEARCH_DOMAIN)
    points = [
        left["root"] + (right["root"] - left["root"]) * j / 256 for j in range(1, 256)
    ]
    points += [HASHING_ZERO, *FIXED_P[:1]]

    def advantage(p):
        return rate(p) - max(0.0, hashing(p))

    hash_root_p = max(points, key=advantage)
    peak_rate = rate(hash_root_p)
    peak_hash = hashing(hash_root_p)
    peak = dict(
        candidates=len(points),
        positive_samples=sum(advantage(p) > 0 for p in points),
        total_p=hash_root_p,
        rate_per_physical_qubit=peak_rate,
        zero_baseline=0.0,
        hashing_rate=peak_hash,
        advantage_over_max_baseline=peak_rate - max(0.0, peak_hash),
        interpretation="maximum of 255 interior grid points and two fixed comparisons; numerical, not certified global maximum",
    )

    def endpoint(label, root, intersects):
        p = root["root"]
        r, h = rate(p), hashing(p)
        return dict(
            label=label,
            root=root,
            rate=r,
            zero_baseline=0.0,
            hashing_rate=h,
            intersects=intersects,
            other_margin=(r if intersects == "hashing" else r - h),
        )

    return dict(
        title="Smith–Smolin 5-in-27 numerical strict-advantage window",
        source=SOURCE,
        source_claim="The explored concatenated repetition codes (except repetition codes) lie below 1-H(p)-p; capacity conjectured equal to hashing rate.",
        model="P(I)=1-p, P(X)=P(Z)=p/2, P(Y)=0; Fern input p/2",
        code="5 in 27",
        physical_qubits=PHYSICAL_QUBITS,
        primary_metric="signed R(p)=(1-H_logical(p))/135",
        baselines=["zero rate", "binary hashing 1-h2(p)-p"],
        strict_condition="R(p)>0 and R(p)>1-h2(p)-p",
        search_domain=list(SEARCH_DOMAIN),
        grid_points=GRID_COUNT + 1,
        root_method="uniform grid on [0.20,0.24] brackets sign changes; bisection numerical roots; no derivative bound and no continuous proof",
        root_bracket_width_tolerance=ROOT_WIDTH,
        interval=dict(
            lower=endpoint("lower", left, "hashing"),
            upper=endpoint("upper", right, "zero"),
            open_interval=[left["root"], right["root"]],
        ),
        crossings=dict(
            rate_equals_hashing=hash_roots,
            rate_equals_zero=zero_roots,
            hashing_equals_zero=hashing_zero,
        ),
        peak_advantage=peak,
        fixed_p_comparisons=fixed,
        integration=dict(
            step=fern.INTEGRATION_STEP,
            cutoff=fern.INTEGRATION_CUTOFF,
            z_series_tolerance=fern.ENTROPY_TOLERANCE,
        ),
        selection="Fixed code 5 in 27; numerical sign-change scan restricted to p in [0.20,0.24], covering both stored comparison values and their neighboring crossings; fixed comparisons are p=0.227091 and stored hashing root 0.22709219521934815.",
        paper_reproduced=False,
        limitation="Numerical roots and grid-based candidate peak do not prove absence of narrow additional intervals, a global maximum, or channel capacity. Smith–Smolin give no aligned numerical 5-in-27 value.",
    )


CSV_FIELDS = (
    "row_type",
    "total_p",
    "lower_p",
    "upper_p",
    "rate_per_physical_qubit",
    "zero_baseline",
    "hashing_rate",
    "rate_minus_hashing",
    "intersects",
)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for label in ("lower", "upper"):
            edge = result["interval"][label]
            writer.writerow(
                dict(
                    row_type="endpoint_" + label,
                    total_p=edge["root"]["root"],
                    lower_p=edge["root"]["bracket"][0],
                    upper_p=edge["root"]["bracket"][1],
                    rate_per_physical_qubit=edge["rate"],
                    zero_baseline=0,
                    hashing_rate=edge["hashing_rate"],
                    rate_minus_hashing=edge["rate"] - edge["hashing_rate"],
                    intersects=edge["intersects"],
                )
            )
        for row in result["fixed_p_comparisons"]:
            writer.writerow(
                dict(
                    row_type="fixed_p",
                    total_p=row["total_p"],
                    rate_per_physical_qubit=row["rate_per_physical_qubit"],
                    zero_baseline=0,
                    hashing_rate=row["hashing_rate"],
                    rate_minus_hashing=row["rate_minus_hashing"],
                    intersects="strict_advantage" if row["strict_advantage"] else "no",
                )
            )
        peak = result["peak_advantage"]
        writer.writerow(
            dict(
                row_type="peak_candidate",
                total_p=peak["total_p"],
                rate_per_physical_qubit=peak["rate_per_physical_qubit"],
                zero_baseline=0,
                hashing_rate=peak["hashing_rate"],
                rate_minus_hashing=peak["rate_per_physical_qubit"]
                - peak["hashing_rate"],
                intersects="numerical_candidate",
            )
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(
        json.dumps(
            {
                "interval": result["interval"]["open_interval"],
                "endpoint_crossings": [
                    result["interval"][x]["intersects"] for x in ("lower", "upper")
                ],
                "peak_candidate": result["peak_advantage"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
