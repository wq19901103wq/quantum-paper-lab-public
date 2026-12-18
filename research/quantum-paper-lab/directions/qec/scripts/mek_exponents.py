"""High precision check of MEK small-error asymptotic exponents (standard library)."""

import argparse
import csv
import json
from decimal import Decimal, getcontext, localcontext
from pathlib import Path

PRECISION = 80
A_ACC = [1, -10, 58, -192, 400, -544, 480, -256, 64]
A_WRONG = [0, 0, 9, -56, 160, -256, 240, -128, 32]


def poly(cs, x):
    y = Decimal(0)
    for c in reversed(cs):
        y = y * x + c
    return y


def round_data(kind, p):
    z = 1 - 2 * p
    if kind == "A":
        accept = poly(A_ACC, p)
        wrong = poly(A_WRONG, p)
        inputs, outputs = 10, 2
    elif kind == "B":
        accept = (1 + 15 * z**8) / 16
        wrong = (1 - 15 * z**7 + 15 * z**8 - z**15) / 32
        inputs, outputs = 15, 1
    else:
        raise ValueError(kind)
    output_rate = accept * Decimal(outputs) / inputs
    conditional_error = wrong / accept
    return accept, output_rate, conditional_error


def a_leading(p, rounds):
    e = p
    for _ in range(rounds):
        e = 9 * e * e
    return e


def compute():
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return evaluate()


def evaluate():
    xi_a = Decimal(1) / (Decimal(5).ln() / Decimal(2).ln())
    xi_b = Decimal(1) / (Decimal(15).ln() / Decimal(3).ln())
    samples = []
    for p in map(Decimal, ("0.01", "0.001", "0.0001")):
        for kind in ("A", "B"):
            acc, rate, err = round_data(kind, p)
            lead = 9 * p * p if kind == "A" else 35 * p**3
            samples.append(
                {
                    "p": str(p),
                    "protocol": kind,
                    "acceptance": str(acc),
                    "outputs_per_input": str(rate),
                    "conditional_error": str(err),
                    "leading_error": str(lead),
                    "error_ratio_to_leading": str(err / lead),
                }
            )
    rounds = []
    p = exact = Decimal("0.001")
    cost = Decimal(1)
    for step in range(1, 7):
        _, outputs, exact = round_data("A", exact)
        cost /= outputs
        leading = a_leading(p, step)
        rounds.append(
            {
                "rounds": step,
                "input_error": str(p),
                "leading_error": str(leading),
                "closed_form": str((9 * p) ** (2**step) / 9),
                "leading_cost": str(5**step),
                "full_error": str(exact),
                "full_cost": str(cost),
                "ratio": str(exact / leading),
            }
        )
    return {
        "precision_digits": getcontext().prec,
        "exponents": {
            "A": {
                "paper": "1/log_2(5)",
                "value": str(xi_a),
                "difference": str(xi_a - Decimal("0.43")),
                "tolerance": "0.005",
            },
            "B": {
                "paper": "0.4",
                "value": str(xi_b),
                "difference": str(xi_b - Decimal("0.4")),
                "tolerance": "0.05",
            },
        },
        "round_samples": samples,
        "A_fixed_rounds": rounds,
        "interpretation": {
            "fixed_rounds": "p tends to zero at fixed l; the leading recurrence gives the stated power of p",
            "fixed_p_long_sequence": "l grows at fixed p; errors remain small below threshold, but relative deviations from the leading recurrence can accumulate",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = compute()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(data["round_samples"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(data["round_samples"])


if __name__ == "__main__":
    main()
