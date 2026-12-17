"""Scan 5-in-m signed rates at the fixed Smith--Smolin two-Pauli noise."""

import argparse
import csv
import json
from pathlib import Path

import fern_two_pauli as fern
from smith_two_pauli import BOUNDARY


TOTAL_P = 0.227091
SINGLE_AXIS_P = TOTAL_P / 2

CSV_FIELDS = (
    "outer_length",
    "physical_qubits",
    "logical_entropy_bits",
    "rate_per_physical_qubit",
    "hashing_rate",
    "rate_minus_hashing",
    "positive_rate",
    "exceeds_hashing",
    "exceeds_both",
)


def hashing_rate(p):
    return 1 - fern.shannon_entropy((p, 1 - p)) - p


def rate(
    outer, p=SINGLE_AXIS_P, step=fern.INTEGRATION_STEP, cutoff=fern.INTEGRATION_CUTOFF
):
    entropy = (
        fern.x_conditional_entropy(outer, p, step=step, cutoff=cutoff)
        + 1
        - fern.z_parity_information(outer, p)
    )
    return entropy, (1 - entropy) / (5 * outer)


def scan(p):
    baseline = hashing_rate(p)
    rows = []
    for outer in range(1, 101):
        entropy, signed_rate = rate(outer, p / 2)
        delta = signed_rate - baseline
        rows.append(
            dict(
                outer_length=outer,
                physical_qubits=5 * outer,
                logical_entropy_bits=entropy,
                rate_per_physical_qubit=signed_rate,
                hashing_rate=baseline,
                rate_minus_hashing=delta,
                positive_rate=signed_rate > 0,
                exceeds_hashing=delta > 0,
                exceeds_both=signed_rate > 0 and delta > 0,
            )
        )

    winner = max(rows, key=lambda row: row["rate_per_physical_qubit"])
    first = next((row for row in rows if row["exceeds_both"]), None)
    # The boundary includes the first crossing and its immediate predecessor;
    # the peak includes both adjacent lengths to expose local placement.
    selected = {1, 100}
    for lo, hi in zip(rows, rows[1:]):
        if lo["exceeds_both"] != hi["exceeds_both"]:
            selected.update((lo["outer_length"], hi["outer_length"]))
    selected.update(
        range(
            max(1, winner["outer_length"] - 1), min(100, winner["outer_length"] + 1) + 1
        )
    )
    precision = []
    for outer in sorted(selected):
        fine_entropy, fine_rate = rate(
            outer, p / 2, step=fern.FINE_STEP, cutoff=fern.FINE_CUTOFF
        )
        row = rows[outer - 1]
        entropy_difference = fine_entropy - row["logical_entropy_bits"]
        rate_difference = fine_rate - row["rate_per_physical_qubit"]
        precision.append(
            dict(
                outer_length=outer,
                default_entropy=row["logical_entropy_bits"],
                fine_entropy=fine_entropy,
                absolute_entropy_difference=abs(entropy_difference),
                default_rate=row["rate_per_physical_qubit"],
                fine_rate=fine_rate,
                absolute_rate_difference=abs(rate_difference),
                fine_exceeds_both=fine_rate > 0 and fine_rate > baseline,
            )
        )
    max_entropy_difference = max(x["absolute_entropy_difference"] for x in precision)
    max_rate_difference = max(x["absolute_rate_difference"] for x in precision)
    return dict(
        title="Smith–Smolin 5-in-m fixed-noise signed rate scan",
        source_paper="Smith & Smolin, arXiv:quant-ph/0604107v2, p.4",
        construction_source="Fern & Whaley, arXiv:0708.1597v3, p.7, Table VII",
        source_claim="Explored concatenated repetition codes except repetition codes lie below 1-H(p)-p; capacity conjectured equal to that rate.",
        total_error_probability=p,
        channel=dict(pI=1 - p, pX=p / 2, pY=0.0, pZ=p / 2),
        fern_single_axis_probability=p / 2,
        code_family="5 in m",
        outer_lengths=[1, 100],
        scan_count=len(rows),
        physical_qubits="5*m",
        primary_metric="(1-H_logical)/(5*m), signed",
        hashing_rate=baseline,
        first_length_exceeding_hashing_and_positive=(
            first["outer_length"] if first else None
        ),
        first_length_rate=(first["rate_per_physical_qubit"] if first else None),
        first_length_difference=(first["rate_minus_hashing"] if first else None),
        peak_outer_length=winner["outer_length"],
        peak_rate=winner["rate_per_physical_qubit"],
        peak_difference=winner["rate_minus_hashing"],
        peak_rate_range=[
            min(r["rate_per_physical_qubit"] for r in rows),
            max(r["rate_per_physical_qubit"] for r in rows),
        ],
        positive_rate_range=[
            min(r["rate_per_physical_qubit"] for r in rows if r["positive_rate"]),
            max(r["rate_per_physical_qubit"] for r in rows if r["positive_rate"]),
        ],
        excess_outer_lengths=[r["outer_length"] for r in rows if r["exceeds_both"]],
        excess_length_range=(
            [
                min(r["outer_length"] for r in rows if r["exceeds_both"]),
                max(r["outer_length"] for r in rows if r["exceeds_both"]),
            ]
            if first
            else None
        ),
        closest_boundary_outer_lengths=sorted(selected),
        integration_precision=precision,
        precision_tolerances=dict(
            entropy_bits=2e-12, rate_bits_per_physical_qubit=2e-12
        ),
        precision_passed=max_entropy_difference <= 2e-12
        and max_rate_difference <= 2e-12,
        comparisons=rows,
        interpretation="Finite search over 5-in-m, m=1..100; not a reconstruction of the authors' search and not a capacity proof.",
    )


def calculate():
    result = scan(TOTAL_P)
    result["hashing_boundary_scan"] = scan(BOUNDARY)
    return result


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
        writer = csv.DictWriter(
            stream, fieldnames=("total_p",) + CSV_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for data in (result, result["hashing_boundary_scan"]):
            writer.writerows(
                dict(total_p=data["total_error_probability"], **r)
                for r in data["comparisons"]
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
                key: result[key]
                for key in (
                    "hashing_rate",
                    "first_length_exceeding_hashing_and_positive",
                    "peak_outer_length",
                    "peak_rate",
                    "peak_difference",
                    "excess_length_range",
                    "precision_passed",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
