"""Enumerate all one-dimensional linear erasures of outer cat syndromes."""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from cat_capacity import cat_flags, conditional_information

BASE = Path(__file__).resolve().parents[1]
REFERENCE_SHA = "fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c"
CANDIDATES = ((3, 5), (5, 3), (5, 5))
TOLERANCE = 5e-6


def vectors(width):
    """All nonzero vectors in GF(2)^width, with leftmost bit first."""
    return tuple(format(i, f"0{width}b") for i in range(1, 1 << width))


def _complete_bins(inner, outer, f, sort_by_weight, vector=None):
    """Joint logical masses indexed by the complete outer syndrome."""
    base = cat_flags(inner, f)
    width = outer - 1
    bins = [[] for _ in range(1 << width)]
    if sort_by_weight:
        tuples = (
            (
                indices,
                math.factorial(outer)
                // math.prod(math.factorial(indices.count(i)) for i in range(inner)),
            )
            for indices in itertools.combinations_with_replacement(range(inner), outer)
        )
    elif vector:
        # Keep the reference block fixed. Permute only equal-mask coordinates.
        def grouped(size):
            for values in itertools.combinations_with_replacement(range(inner), size):
                yield (
                    values,
                    math.factorial(size)
                    // math.prod(math.factorial(values.count(i)) for i in range(inner)),
                )

        def blocks():
            for a, (zeros, m0), (ones, m1) in itertools.product(
                range(inner), grouped(vector.count("0")), grouped(vector.count("1"))
            ):
                it = {"0": iter(zeros), "1": iter(ones)}
                yield (a,) + tuple(next(it[c]) for c in vector), m0 * m1

        tuples = blocks()
    else:
        tuples = (
            (indices, 1) for indices in itertools.product(range(inner), repeat=outer)
        )
    for indices, permutations in tuples:
        multiplicity = permutations * math.prod(base[i][0] for i in indices)
        channels = [
            (base[i][1][0], base[i][1][2], base[i][1][1], base[i][1][3])
            for i in indices
        ]
        for syndrome in range(1 << width):
            bits = (0,) + tuple((syndrome >> (width - j - 1)) & 1 for j in range(width))
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, bits):
                    a, b = channel[2 * (bit ^ logical_x) : 2 * (bit ^ logical_x) + 2]
                    total *= a + b
                    contrast *= a - b
                values.extend(((total + contrast) / 2, (total - contrast) / 2))
            bins[syndrome].append((multiplicity, tuple(values)))
    return bins


def _coset_key(vector, syndrome):
    """Canonical representative of {s, s xor v}; preserve the quotient flag."""
    other = syndrome ^ int(vector, 2)
    return min(syndrome, other)


def _rate(inner, outer, vector, sort_by_weight, f):
    bins = _complete_bins(inner, outer, f, sort_by_weight, vector)
    # Syndrome buckets have the same tuple ordering. Merge each tuple's joint
    # logical masses before evaluating entropy; never average entropies.
    full = {}
    for syndrome, rows in enumerate(bins):
        coset = _coset_key(vector, syndrome)
        for index, (multiplicity, values) in enumerate(rows):
            key = (coset, index, multiplicity)
            prior = full.get(key, (multiplicity, [0.0] * 4))
            for k, value in enumerate(values):
                prior[1][k] += value
            full[key] = prior
    flags = list(full.values())
    return conditional_information(flags) / (inner * outer)


def _root(inner, outer, vector, sort_by_weight, iterations):
    lo, hi = 0.75, 1.0
    for _ in range(iterations):
        mid = (lo + hi) / 2
        if _rate(inner, outer, vector, sort_by_weight, mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def calculate():
    reference_path = BASE / "results/cat-capacity-20261214/reference.csv"
    raw = reference_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != REFERENCE_SHA:
        raise ValueError("reference.csv version mismatch")
    references = {
        row["method"]: row for row in csv.DictReader(raw.decode().splitlines())
    }
    rows = []
    for inner, outer in CANDIDATES:
        name = f"cat_{inner}x{outer}"
        ref = references[name]
        paper = float(ref["paper"])
        width = outer - 1
        for sorted_order in (False, True):
            mode = "weight_sorted" if sorted_order else "original_order"
            # Under original block order, coordinate permutations merely
            # relabel syndrome fibers. Do not apply this symmetry after sorting.
            cache = {}
            for vector in vectors(width):
                key = vector.count("1") if not sorted_order else vector
                if key not in cache:
                    representative = (
                        "0" * (width - key) + "1" * key if not sorted_order else vector
                    )
                    cache[key] = _root(inner, outer, representative, sorted_order, 44)
                value = cache[key]
                rows.append(
                    {
                        "method": name,
                        "order": mode,
                        "vector": vector,
                        "vector_weight": vector.count("1"),
                        "metric": "critical_fidelity",
                        "paper": paper,
                        "calculated": value,
                        "delta": value - paper,
                        "tolerance": TOLERANCE,
                        "passed": abs(value - paper) <= TOLERANCE,
                        "source": ref["source"],
                        "root_iterations": 44,
                        "high_precision": False,
                    }
                )
    # Refine every in-window result and the closest candidate per code/order.
    selected = set()
    for group_key in sorted({(r["method"], r["order"]) for r in rows}):
        group = [r for r in rows if (r["method"], r["order"]) == group_key]
        selected.update(id(r) for r in group if r["passed"])
        selected.add(id(min(group, key=lambda r: abs(r["delta"]))))
    for row in rows:
        if id(row) in selected:
            inner, outer = map(int, row["method"][4:].split("x"))
            row["calculated"] = _root(
                inner, outer, row["vector"], row["order"] == "weight_sorted", 60
            )
            row["delta"] = row["calculated"] - row["paper"]
            row["passed"] = abs(row["delta"]) <= TOLERANCE
            row["root_iterations"] = 60
            row["high_precision"] = True
    return {
        "paper": "quant-ph/9706061v3",
        "reference_sha256": digest,
        "model": "iid depolarizing; complete inner records; outer syndrome s and s xor v merged",
        "outer_syndrome_width": "outer block length minus one",
        "vectors_per_code": {f"cat_{n}x{m}": (1 << (m - 1)) - 1 for n, m in CANDIDATES},
        "comparisons": rows,
        "summary": _summary(rows),
        "shared_outer_length_5_vectors": _shared_vectors(rows),
    }


def _summary(rows):
    result = {}
    for method, order in sorted({(r["method"], r["order"]) for r in rows}):
        group = [r for r in rows if r["method"] == method and r["order"] == order]
        closest = min(group, key=lambda r: abs(r["delta"]))
        result[f"{method}/{order}"] = {
            "count": len(group),
            "within_tolerance": sum(r["passed"] for r in group),
            "closest_vector": closest["vector"],
            "closest_value": closest["calculated"],
            "closest_delta": closest["delta"],
        }
    return result


def _shared_vectors(rows):
    result = []
    for order in ("original_order", "weight_sorted"):
        small = {
            (r["vector"], r["method"]): r
            for r in rows
            if r["order"] == order and r["method"] in ("cat_3x5", "cat_5x5")
        }
        for vector in vectors(4):
            a, b = small[(vector, "cat_3x5")], small[(vector, "cat_5x5")]
            result.append(
                {
                    "order": order,
                    "vector": vector,
                    "cat_3x5": a["calculated"],
                    "cat_5x5": b["calculated"],
                    "difference_5x5_minus_3x5": b["calculated"] - a["calculated"],
                }
            )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    fields = list(result["comparisons"][0])
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


if __name__ == "__main__":
    main()
