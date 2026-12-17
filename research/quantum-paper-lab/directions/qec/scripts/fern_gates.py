#!/usr/bin/env python3
"""Direct density-matrix check of Fern et al. noisy-gate model, §IV.A."""

import argparse
import csv
import json
from pathlib import Path


P_VALUES = (0.0, 0.07, 0.5)
ENCODING_EPSILONS = (0.0, 0.01, 0.2)
DECODING_EPSILONS = (0.0, 0.03, 0.2)
TOLERANCE = 1e-12
CSV_FIELDS = ("p", "epsilon_encoding", "epsilon_decoding", "input", "exact_weight",
              "first_order_weight", "exact_max_abs_error", "first_order_max_abs_error",
              "predicted_second_order_max_abs_error", "trace_error", "first_order_residual_error", "eq10_trace", "passed")


def zeros(rows, cols):
    return [[0j for _ in range(cols)] for _ in range(rows)]


def trace(matrix):
    return sum(matrix[i][i] for i in range(len(matrix)))


def pure_density(vector):
    return [[vector[r] * vector[c].conjugate() for c in range(len(vector))]
            for r in range(len(vector))]


def encode(rho):
    """Isometry |0>→|000>, |1>→|111>."""
    result = zeros(8, 8)
    for r in range(2):
        for c in range(2):
            result[7 * r][7 * c] = rho[r][c]
    return result


def bit_flip_channel(rho, p):
    """Independent X flips on all three physical bits."""
    result = zeros(8, 8)
    for mask in range(8):
        flips = bin(mask).count("1")
        weight = p ** flips * (1 - p) ** (3 - flips)
        for r in range(8):
            for c in range(8):
                result[r ^ mask][c ^ mask] += weight * rho[r][c]
    return result


def decode_recover(rho):
    """Decode by majority correction then trace out the two syndrome bits."""
    # CNOTs q0→q1,q2 map basis index b2b1b0 to b2b1b0 xor b0 in
    # the syndrome positions. Correct q0 iff both syndrome bits are set.
    result = zeros(2, 2)
    for r in range(8):
        r0 = r & 1
        syndrome_r = ((r >> 1) & 1) ^ r0, ((r >> 2) & 1) ^ r0
        corrected_r = (r0 ^ int(syndrome_r == (1, 1)))
        for c in range(8):
            c0 = c & 1
            syndrome_c = ((c >> 1) & 1) ^ c0, ((c >> 2) & 1) ^ c0
            if syndrome_r == syndrome_c:
                corrected_c = c0 ^ int(syndrome_c == (1, 1))
                result[corrected_r][corrected_c] += rho[r][c]
    return result


def logical_bit_flip_channel(rho, p):
    """Ideal encoded repetition-code channel, from the same 8D path without gate noise."""
    return decode_recover(bit_flip_channel(encode(rho), p))


def mix_identity(rho, epsilon):
    n = len(rho)
    return [[(1 - epsilon)*rho[r][c] + (epsilon/n if r == c else 0)
             for c in range(n)] for r in range(n)]


def max_abs_difference(left, right):
    return max(abs(left[r][c] - right[r][c])
               for r in range(len(left)) for c in range(len(left[0])))


def six_states():
    inv = 1 / (2 ** 0.5)
    return {
        "+X": [inv, inv], "-X": [inv, -inv],
        "+Y": [inv, 1j * inv], "-Y": [inv, -1j * inv],
        "+Z": [1, 0], "-Z": [0, 1],
    }


def evaluate():
    rows = []
    largest_exact_error = largest_first_order_residual_error = largest_trace_error = 0.0
    for p in P_VALUES:
        for eps_e in ENCODING_EPSILONS:
            for eps_d in DECODING_EPSILONS:
                exact_weight = eps_e + eps_d - eps_e * eps_d
                first_weight = eps_e + eps_d
                for label, vector in six_states().items():
                    rho = pure_density(vector)
                    # Literal 8×8 path: encode, noisy encoding channel, flips,
                    # recovery/decoding, and noisy decoding channel.
                    direct = decode_recover(bit_flip_channel(
                        mix_identity(encode(rho), eps_e), p))
                    direct = mix_identity(direct, eps_d)
                    ideal = logical_bit_flip_channel(rho, p)
                    exact = mix_identity(ideal, exact_weight)
                    first = mix_identity(ideal, first_weight)
                    predicted_first_difference = [
                        [eps_e * eps_d * (ideal[r][c] - (1 if r == c else 0) / 2)
                         for c in range(2)] for r in range(2)]
                    exact_error = max_abs_difference(direct, exact)
                    first_error = max_abs_difference(direct, first)
                    predicted_second = max(abs(x) for row in predicted_first_difference for x in row)
                    first_residual_error = max_abs_difference(
                        [[direct[r][c] - first[r][c] for c in range(2)] for r in range(2)],
                        predicted_first_difference)
                    trace_error = abs(trace(direct) - 1)
                    largest_exact_error = max(largest_exact_error, exact_error)
                    largest_first_order_residual_error = max(largest_first_order_residual_error,
                                                              first_residual_error)
                    largest_trace_error = max(largest_trace_error, trace_error)
                    rows.append({
                        "p": p, "epsilon_encoding": eps_e, "epsilon_decoding": eps_d,
                        "input": label, "exact_weight": exact_weight,
                        "first_order_weight": first_weight,
                        "exact_max_abs_error": exact_error,
                        "first_order_max_abs_error": first_error,
                        "predicted_second_order_max_abs_error": predicted_second,
                        "trace_error": trace_error,
                        "first_order_residual_error": first_residual_error,
                        # Eq. (3) fixes the first row to (1,0,0,0). Eq. (10)
                        # uses the first-order epsilon here, as in Eq. (9).
                        "eq10_trace": (1 - first_weight) + first_weight / 2,
                        "passed": exact_error <= TOLERANCE and
                                 first_residual_error <= TOLERANCE and
                                 trace_error <= TOLERANCE,
                    })
    return {
        "status": "computed",
        "paper_id": "arxiv:quant-ph/0409084",
        "paper_version": "quant-ph/0409084v2, section IV.A, equation (8)",
        "model": "3-qubit bit-flip repetition code; encode isometry, independent X flips, majority recovery/decoding",
        "gate_noise": "G_epsilon(rho)=(1-epsilon)G rho G†+epsilon I_N/N, N is operation output dimension",
        "six_inputs": list(six_states()),
        "grid": {"p": list(P_VALUES), "epsilon_encoding": list(ENCODING_EPSILONS),
                 "epsilon_decoding": list(DECODING_EPSILONS), "combinations": len(rows)},
        "identity": {
            "exact_weight": "epsilon_E+epsilon_D-epsilon_E*epsilon_D",
            "first_order_weight": "epsilon_E+epsilon_D",
            "first_order_direct_minus_prediction": "epsilon_E*epsilon_D*(Lambda(rho)-I/2)",
            "tolerance": TOLERANCE,
            "maximum_exact_error": largest_exact_error,
            "maximum_first_order_residual_error": largest_first_order_residual_error,
            "maximum_trace_error": largest_trace_error,
            "all_passed": all(row["passed"] for row in rows),
        },
        "paper_comparison": {
            "paper_numeric_table": None,
            "eq10_first_row_conflicts": sum(abs(r["eq10_trace"] - 1) > TOLERANCE for r in rows),
            "max_delta_from_first_order": max(r["first_order_max_abs_error"] for r in rows),
            "comparison_scope": "Eqs. (8) and (9); diagnostic of the literal Eq. (10) in Eq. (3) coordinates",
        },
        "reuse": {
            "fern_generalized": "V.B Bloch-axis threshold recurrences; not a density-matrix noisy-gate simulator",
            "rahn": "Shor-code recursion polynomials; no direct reuse for this 3-qubit matrix channel",
        },
        "records": rows,
    }


def write_outputs(output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = evaluate()
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with output_path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = write_outputs(args.output)
    print(json.dumps(result["identity"], ensure_ascii=False))


if __name__ == "__main__":
    main()
