"""Outer-syndrome erasure diagnostics for the two-level cat code."""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from cat_capacity import cat_flags, conditional_information, threshold

BASE = Path(__file__).resolve().parents[1]
REFERENCE_SHA = "fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c"
CANDIDATES = ((3, 5), (5, 3), (5, 5))


def merged_flags(inner, outer, f, sort_by_weight):
    """Return joint masses after erasing the final outer syndrome bit."""
    base = cat_flags(inner, f)
    rows = []
    for original in itertools.product(range(inner), repeat=outer):
        indices = tuple(sorted(original)) if sort_by_weight else original
        mult = math.prod(base[i][0] for i in indices)
        channels = [
            (base[i][1][0], base[i][1][2], base[i][1][1], base[i][1][3])
            for i in indices
        ]
        merged = {}
        for bits in itertools.product((0, 1), repeat=outer - 1):
            pattern = (0,) + bits
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, pattern):
                    a, b = channel[2 * (bit ^ logical_x) : 2 * (bit ^ logical_x) + 2]
                    total *= a + b
                    contrast *= a - b
                values.extend(((total + contrast) / 2, (total - contrast) / 2))
            key = bits[:-1]
            prior = merged.get(key, (0.0, 0.0, 0.0, 0.0))
            merged[key] = tuple(a + b for a, b in zip(prior, values))
        rows.extend((mult, values) for values in merged.values())
    return rows


def rate(inner, outer, f, sort_by_weight):
    return conditional_information(merged_flags(inner, outer, f, sort_by_weight)) / (
        inner * outer
    )


def calculate():
    ref_path = BASE / "results/cat-capacity-20261214/reference.csv"
    raw = ref_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA:
        raise ValueError("reference.csv version mismatch")
    refs = {r["method"]: r for r in csv.DictReader(raw.decode().splitlines())}
    rows = []
    for inner, outer in CANDIDATES:
        name = f"cat_{inner}x{outer}"
        paper = float(refs[name]["paper"])
        for ordered in (True, False):
            mode = "weight_sorted_drop_last" if ordered else "original_order_drop_last"
            value = threshold(lambda f: rate(inner, outer, f, ordered))
            rows.append(
                dict(
                    method=name,
                    erasure=mode,
                    metric="critical_fidelity",
                    paper=paper,
                    calculated=value,
                    delta=value - paper,
                    tolerance=5e-6,
                    passed=abs(value - paper) <= 5e-6,
                    source=refs[name]["source"],
                )
            )
    return dict(
        paper="quant-ph/9706061v3",
        reference_sha256=REFERENCE_SHA,
        model="iid depolarizing; complete inner syndrome retained; one outer syndrome bit erased",
        root_iterations=44,
        threshold_tolerance=5e-6,
        comparisons=rows,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])


if __name__ == "__main__":
    main()
