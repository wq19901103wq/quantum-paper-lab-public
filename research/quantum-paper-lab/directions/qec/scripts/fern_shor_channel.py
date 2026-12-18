#!/usr/bin/env python3
"""Complete Pauli-channel recursions for generalized Shor codes (Fern et al., V.B.)."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import fern_generalized as previous

PAULI = ((0, 0), (1, 0), (1, 1), (0, 1))  # I, X, Y, Z; (x,z) bits
NAMES = ("I", "X", "Y", "Z")
TOL = 5e-7


def multiply(a, b):
    return a[0] ^ b[0], a[1] ^ b[1]


def majority_block(channel, n, kind):
    """Enumerate independent Pauli error labels and apply majority recovery."""
    out = [0.0] * 4
    probs = tuple(channel)
    for events in itertools.product(range(4), repeat=n):
        weight = math.prod(probs[e] for e in events)
        xs = sum(PAULI[e][0] for e in events)
        zs = sum(PAULI[e][1] for e in events)
        if kind == "bf":
            # Correct X parity by majority; phase parity is a logical phase if odd.
            lx = int(xs > n // 2)
            lz = zs & 1
        else:
            lx = xs & 1
            lz = int(zs > n // 2)
        out[PAULI.index((lx, lz))] += weight
    total = math.fsum(out)
    if abs(total - 1) > 2e-12 or min(out) < 0:
        raise ValueError("invalid block mass")
    return tuple(p / total for p in out)


def compose(a, b):
    # Apply a followed by b; combine independent Pauli labels.
    out = [0.0] * 4
    for i, j in itertools.product(range(4), repeat=2):
        out[PAULI.index(multiply(PAULI[i], PAULI[j]))] += a[i] * b[j]
    return tuple(out)


def recursion(channel, a, b, order="pf_after_bf"):
    if order == "printed_nine":
        return majority_block(majority_block(channel, 3, "pf"), 3, "bf")
    if order == "pf_after_bf":
        return majority_block(majority_block(channel, a, "bf"), b, "pf")
    return majority_block(majority_block(channel, b, "pf"), a, "bf")


def bloch(c):
    i, x, y, z = c
    return (i + x - y - z, i - x + y - z, i - x - y + z)


def from_bloch(v):
    x, y, z = v
    return (
        (1 + x + y + z) / 4,
        (1 + x - y - z) / 4,
        (1 - x + y - z) / 4,
        (1 - x - y + z) / 4,
    )


def depol(p):
    return (1 - p, p / 3, p / 3, p / 3)


def iterate(channel, fn, limit=20000):
    cur = channel
    for count in range(1, limit + 1):
        nxt = fn(cur)
        if max(abs(a - b) for a, b in zip(bloch(cur), bloch(nxt))) < 1e-14:
            return nxt, count
        cur = nxt
    raise RuntimeError("channel failed to converge")


def axis_root(fn, axis):
    # A pure Z error changes x and y, a pure X error changes y and z.
    def delta(t):
        q = (1 - t) / 2
        c = (1 - q, 0.0, 0.0, q) if axis == 0 else (1 - q, q, 0.0, 0.0)
        return bloch(fn(c))[axis] - t

    lo, hi = 0.01, 0.99
    if not delta(lo) < 0 < delta(hi):
        raise ValueError("axis not bracketed")
    for _ in range(48):
        mid = (lo + hi) / 2
        if delta(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def scalar_f(n, t):
    p = (1 - t) / 2
    err = sum(
        math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n // 2 + 1, n + 1)
    )
    if n % 2 == 0:
        err += 0.5 * math.comb(n, n // 2) * p ** (n // 2) * (1 - p) ** (n // 2)
    return 1 - 2 * err


def calculate():
    specs = [
        ("(3,3)", 3, 3, "pf_after_bf"),
        ("(5,5)", 5, 5, "pf_after_bf"),
        ("(3,5)", 3, 5, "pf_after_bf"),
        ("nine_printed", 3, 3, "printed_nine"),
    ]
    result = {
        "paper": "quant-ph/0409084v2",
        "paper_page": "6, V.B",
        "tolerance": TOL,
        "channel_order": list(NAMES),
        "probabilities": {},
        "maps": {},
        "comparisons": [],
    }
    for name, a, b, order in specs:
        fn = lambda c, a=a, b=b, order=order: recursion(c, a, b, order)
        bounds = {k: axis_root(fn, i) for k, i in [("x", 0), ("z", 2)]}
        # Depolarizing inputs need both marginals to reach the identity.
        # The diagonal is not generally preserved by the map.
        pstar = 0.75 * (1 - max(bounds.values()))
        row = {
            "physical_depolarizing_threshold_p": pstar,
            "physical_diagonal_eigenvalue": 1 - 4 * pstar / 3,
            "sides": {},
        }
        for label, p in (("below", max(0, pstar - 1e-6)), ("above", pstar + 1e-6)):
            end, steps = iterate(depol(p), fn)
            row["sides"][label] = {
                "input_p": p,
                "final_probabilities": dict(zip(NAMES, end)),
                "final_bloch": bloch(end),
                "iterations": steps,
                "normalization": sum(end),
            }
        row["axis_thresholds"] = bounds
        c = depol(0.12)
        out = fn(c)
        v = bloch(out)
        x, _, z = bloch(c)
        target = (
            previous.nine_as_printed(x, z)
            if order == "printed_nine"
            else previous.right_then_left(a, b, x, z)
        )
        errors = dict(x=v[0] - target[0], z=v[2] - target[1])
        if max(map(abs, errors.values())) > 2e-12:
            raise ValueError("axis mismatch")
        result["maps"][name] = row
        result["probabilities"][name] = {
            "input_sample_p": 0.12,
            "output": dict(zip(NAMES, out)),
            "bloch": v,
            "normalization": sum(out),
            "independent_xz_mapping_difference": errors,
        }
    # Legacy paper axis numbers are kept distinct from the newly computed depolarizing threshold.
    paper = {
        "[[25,1,5]] x": (0.916208, "(5,5)", "x"),
        "[[25,1,5]] z": (0.645611, "(5,5)", "z"),
        "[[15,1,3]] x": (0.794438, "(3,5)", "x"),
        "[[15,1,3]] z": (0.850432, "(3,5)", "z"),
    }
    for label, (value, name, axis) in paper.items():
        calc = result["maps"][name]["axis_thresholds"][axis]
        result["comparisons"].append(
            {
                "condition": label,
                "paper_value": value,
                "calculated_axis_threshold": calc,
                "difference": calc - value,
                "passed": abs(calc - value) <= TOL,
            }
        )
    result["method_note"] = (
        "Complete Pauli probabilities from independent per-qubit Pauli-category enumeration; this is distinct from the original two-axis fixed-point calculation."
    )
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = calculate()
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        fields = list(data["comparisons"][0])
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(data["comparisons"])


if __name__ == "__main__":
    main()
