"""Exhaustive check of Smith--Smolin's CatCodeProbs joint law."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path


LENGTHS = range(1, 8)
CHANNELS = {
    "asymmetric_correlated": (0.43, 0.11, 0.19, 0.27),
    "depolarizing": (0.55, 0.15, 0.15, 0.15),
    "independent_xz": (0.72, 0.18, 0.02, 0.08),
}
PAULI = "IXYZ"


def syndrome(word):
    x = tuple(letter in "XY" for letter in word)
    z = tuple(letter in "YZ" for letter in word)
    r = tuple(x[0] ^ bit for bit in x[1:])
    return r, int(x[0]), sum(z) % 2


def polynomial_probability(word, probabilities):
    counts = tuple(word.count(letter) for letter in "IXYZ")
    return math.prod(
        probability**count for probability, count in zip(probabilities, counts)
    )


def formula_probability(m, r, u, v, probabilities):
    p_i, p_x, p_y, p_z = probabilities
    weight = sum(r)
    k = u * (m - 2 * weight) + weight
    a = (p_x + p_y) ** k * (p_i + p_z) ** (m - k)
    b = (p_x - p_y) ** k * (p_i - p_z) ** (m - k)
    return (a + (-1) ** v * b) / 2


def distribution(m, probabilities):
    totals = {}
    for word in itertools.product(PAULI, repeat=m):
        key = syndrome(word)
        totals[key] = totals.get(key, 0.0) + polynomial_probability(word, probabilities)
    expected = {}
    for r in itertools.product((0, 1), repeat=m - 1):
        for u, v in itertools.product((0, 1), repeat=2):
            expected[r, u, v] = formula_probability(m, r, u, v, probabilities)
    return totals, expected


def shannon_entropy(probabilities):
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0)


def coefficients(m):
    """Check the integer coefficient of every monomial for each syndrome."""
    from collections import Counter, defaultdict

    groups = defaultdict(Counter)
    for word in itertools.product(PAULI, repeat=m):
        groups[syndrome(word)][tuple(word.count(ch) for ch in PAULI)] += 1
    if len(groups) != 2 ** (m + 1):
        raise ArithmeticError("missing syndrome")
    count = 0
    for (r, u, v), poly in groups.items():
        k = sum(r) + u * (m - 2 * sum(r))
        # Multiplying by (-1)^v and averaging removes the opposite parity.
        expanded = {
            (m - k - z, k - y, y, z): math.comb(k, y) * math.comb(m - k, z)
            for y in range(k + 1)
            for z in range(m - k + 1)
            if (y + z) % 2 == v
        }
        if poly != expanded:
            raise ArithmeticError((r, u, v))
        count += len(poly)
    return count


def coherent(dist, m, merge=False):
    from collections import defaultdict

    blocks = defaultdict(lambda: [0.0] * 4)
    for (r, u, v), mass in dist.items():
        blocks[sum(r) if merge else r][2 * u + v] += mass
    conditional = 0.0
    for row in blocks.values():
        total = math.fsum(row)
        if total:
            conditional += total * shannon_entropy(x / total for x in row)
    return (1 - conditional) / m


def run():
    rows, summaries = [], []
    counts = {m: coefficients(m) for m in LENGTHS}
    for name, channel in CHANNELS.items():
        for m in LENGTHS:
            got, expected = distribution(m, channel)
            differences = [got.get(key, 0.0) - value for key, value in expected.items()]
            # The categories are the complete (r,u,v) joint law.
            h_joint = shannon_entropy(expected.values())
            h_single = shannon_entropy(channel)
            rate = coherent(got, m)
            merged = coherent(expected, m, True)
            summaries.append(
                {
                    "exact_nonzero_coefficients": counts[m],
                    "weight_rate": merged,
                    "rate_difference": rate - merged,
                    "channel": name,
                    "m": m,
                    "comparison_count": len(expected),
                    "max_abs_difference": max(map(abs, differences), default=0.0),
                    "sum_abs_difference": math.fsum(map(abs, differences)),
                    "enumerated_words": 4**m,
                    "weight_merged_matches": abs(rate - merged) <= 2e-15,
                    "pauli_entropy_per_physical_bit": h_single,
                    "coherent_information_per_physical_bit": rate,
                    "joint_entropy_per_physical_bit": h_joint / m,
                    "zero_probability_branches": sum(
                        value == 0 for value in expected.values()
                    ),
                }
            )
            rows.extend(
                {
                    "channel": name,
                    "m": m,
                    "r": "".join(map(str, key[0])),
                    "u": key[1],
                    "v": key[2],
                    "enumerated": got.get(key, 0.0),
                    "formula": value,
                    "delta": got.get(key, 0.0) - value,
                }
                for key, value in expected.items()
            )
    return {
        "paper": "Smith & Smolin, quant-ph/0604107v2, p. 2, Eq. CatCodeProbs",
        "lengths": list(LENGTHS),
        "channels": CHANNELS,
        "summaries": summaries,
        "comparisons": rows,
    }


def write_results(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    fields = ["channel", "m", "r", "u", "v", "enumerated", "formula", "delta"]
    with path.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    write_results(args.output, run())


if __name__ == "__main__":
    main()
