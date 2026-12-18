#!/usr/bin/env python3
"""Exact standard-library density-matrix simulation of BDSW's direct protocol."""

import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

TOLERANCE = 1e-12
OUTCOMES = ("00", "01", "10", "11")
PSI_PLUS = (0, 1, 1, 0)


def zero_matrix(n):
    return [[Fraction(0) for _ in range(n)] for _ in range(n)]


def input_state(p):
    p = Fraction(p)
    rho = zero_matrix(4)
    rho[0][0] = 1 - p
    for i in (1, 2):
        for j in (1, 2):
            rho[i][j] = p / 2
    return rho


def overlaps(rho):
    # Bell projectors in computational order: Phi+, Phi-, Psi+, Psi-.
    vectors = ((1, 0, 0, 1), (1, 0, 0, -1), PSI_PLUS, (0, 1, -1, 0))
    for vector in vectors:
        weight = sum(
            Fraction(vector[i] * vector[j], 2) * rho[i][j]
            for i in range(4)
            for j in range(4)
        )
        yield weight, vector


def bell_diagonalize(rho):
    result = zero_matrix(4)
    for weight, vector in overlaps(rho):
        for i in range(4):
            for j in range(4):
                result[i][j] += weight * vector[i] * vector[j] / 2
    return result


def tensor(a, b):
    n, m = len(a), len(b)
    out = zero_matrix(n * m)
    for i in range(n):
        for j in range(n):
            for k in range(m):
                for ell in range(m):
                    out[i * m + k][j * m + ell] = a[i][j] * b[k][ell]
    return out


def bit(index, position):
    return (index >> (3 - position)) & 1


def bilateral_cnot(rho):
    # Basis bit order is source-A, source-B, target-A, target-B.
    perm = []
    for index in range(16):
        a, b, c, d = (bit(index, i) for i in range(4))
        perm.append(((a << 3) | (b << 2) | ((c ^ a) << 1) | (d ^ b)))
    out = zero_matrix(16)
    for i in range(16):
        for j in range(16):
            out[perm[i]][perm[j]] = rho[i][j]
    return out


def branches(rho):
    joint = bilateral_cnot(tensor(rho, rho))
    result = {}
    for outcome in OUTCOMES:
        selected = [i for i in range(16) if f"{bit(i, 2)}{bit(i, 3)}" == outcome]
        source = [[joint[i][j] for j in selected] for i in selected]
        result[outcome] = source
    return result


def trace(matrix):
    return sum(matrix[i][i] for i in range(len(matrix)))


def fidelity_psi_plus(matrix):
    # <Psi+|M|Psi+>, including normalization only when requested.
    return sum(matrix[i][j] for i in (1, 2) for j in (1, 2)) / 2


def fraction_text(value):
    return f"{value.numerator}/{value.denominator}"


def as_number(value):
    return float(value)


def branch_record(matrix):
    probability = trace(matrix)
    conditional = None
    fidelity = None
    if probability:
        conditional = [[value / probability for value in row] for row in matrix]
        fidelity = fidelity_psi_plus(conditional)
    return {
        "unnormalized_source": [[fraction_text(v) for v in row] for row in matrix],
        "probability_exact": fraction_text(probability),
        "probability": as_number(probability),
        "conditional_source": (
            [[fraction_text(v) for v in row] for row in conditional]
            if conditional is not None
            else None
        ),
        "psi_plus_fidelity_exact": (
            fraction_text(fidelity) if fidelity is not None else None
        ),
        "psi_plus_fidelity": (as_number(fidelity) if fidelity is not None else None),
    }


def simulate_point(p):
    rho = input_state(p)
    # 00/11 principal minor of the partial transpose on Bob.
    minor = rho[0][0] * rho[3][3] - rho[1][2] * rho[2][1]
    # The Bell maximum is tight for this family (see comparison).
    f = max(w for w, _ in overlaps(rho))
    x = 0.5 + math.sqrt(f * (1 - f))
    h = (
        0.0
        if f <= Fraction(1, 2) or x == 1
        else -x * math.log2(x) - (1 - x) * math.log2(1 - x)
    )
    raw = branches(rho)
    twirled = branches(bell_diagonalize(rho))
    return {
        "p_exact": fraction_text(p),
        "input_f_exact": fraction_text(f),
        "lower_bound_ebits": h,
        "pt_minor_exact": fraction_text(minor),
        "input_entangled": minor < 0,
        "target_yield": fraction_text(p * p / 4),
        "yield_difference": fraction_text(trace(raw["11"]) / 2 - p * p / 4),
        "raw": {key: branch_record(value) for key, value in raw.items()},
        "bell_diagonalized": {
            key: branch_record(value) for key, value in twirled.items()
        },
        "raw_11_yield_per_input_pair": fraction_text(trace(raw["11"]) / 2),
        "bell_diagonalized_acceptance_probability": fraction_text(trace(twirled["11"])),
        "bell_diagonalized_acceptance_per_input_pair": fraction_text(
            trace(twirled["11"]) / 2
        ),
    }


def polynomial(a, b, c):
    # Values at 0, 1/2, 1. Each unnormalized entry has degree at most 2.
    second = 2 * (c - 2 * b + a)
    return [fraction_text(x) for x in (a, c - a - second, second)]


def coefficients(transform):
    values = [branches(transform(input_state(Fraction(j, 2)))) for j in range(3)]
    result = {}
    for label in OUTCOMES:
        mats = [row[label] for row in values]
        result[label] = {
            "probability": polynomial(*map(trace, mats)),
            "source": [
                [polynomial(*(m[i][j] for m in mats)) for j in range(4)]
                for i in range(4)
            ],
        }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    points = [Fraction(i, 16) for i in range(17)]
    records = [simulate_point(p) for p in points]
    result = {
        "source": "Bennett et al., quant-ph/9604024v2, Sections 2 and 3.2.2",
        "source_url": "https://arxiv.org/pdf/quant-ph/9604024v2",
        "method": "exact Fraction density matrices; source-control-target bilateral CNOT; target computational-basis projection",
        "tolerance": TOLERANCE,
        "coefficients_constant_linear_quadratic": {
            "raw": coefficients(lambda x: x),
            "bell_diagonalized": coefficients(bell_diagonalize),
        },
        "points": records,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    csv_path = output.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            (
                "p",
                "input",
                "branch",
                "probability",
                "psi_plus_fidelity",
                "Bell_diagonal_probability",
                "Bell_diagonal_psi_plus_fidelity",
                "raw_yield_per_input_pair",
                "Bell_diagonal_acceptance_per_input_pair",
                "target_yield",
                "yield_difference",
            )
        )
        for point in records:
            for outcome in OUTCOMES:
                raw = point["raw"][outcome]
                bell = point["bell_diagonalized"][outcome]
                writer.writerow(
                    (
                        point["p_exact"],
                        "non-Bell",
                        outcome,
                        raw["probability_exact"],
                        raw["psi_plus_fidelity_exact"] or "",
                        bell["probability_exact"],
                        bell["psi_plus_fidelity_exact"] or "",
                        point["raw_11_yield_per_input_pair"] if outcome == "11" else "",
                        point["bell_diagonalized_acceptance_per_input_pair"]
                        if outcome == "11"
                        else "",
                        point["target_yield"] if outcome == "11" else "",
                        point["yield_difference"] if outcome == "11" else "",
                    )
                )
    print(f"Wrote {output} and {csv_path}")


if __name__ == "__main__":
    main()
