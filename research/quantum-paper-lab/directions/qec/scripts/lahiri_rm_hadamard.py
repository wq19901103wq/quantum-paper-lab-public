"""Replay Lahiri and Marquardt v2 Fig. 6, the two-ancilla Reed–Muller Hadamard."""
import argparse
import json
from pathlib import Path

from lahiri_code_switch import score


def circuit():
    # Adapted from build_circuit on p. 20. Measurements are numbered in
    # execution order, even when the two physical ancillas exchange roles.
    gauges = [(6, 5, 1, 2), (9, 1, 2, 10), (14, 12, 10, 8),
              (2, 10, 12, 4), (14, 10, 0, 4), (12, 13, 14, 11)]
    fixes = [(0, 2, 8, 10), (0, 2, 4, 6), (3, 4, 9, 10),
             (1, 2, 5, 6), (1, 2, 3, 4), (0, 4, 8, 12)]
    frames = [set() for _ in range(15)]
    previous = {15: set(), 16: set()}
    ops = [("H", q) for q in range(15)]
    for k in range(3):
        a, b = 15 + k % 2, 16 - k % 2
        ops.extend([("H", b), ("CX", b, a)])
        for i, j in zip(gauges[2*k], gauges[2*k+1]):
            ops.extend([("CX", i, a), ("CZ", b, j)])
        ops.extend([("CX", b, a), ("M", a), ("H", b), ("M", b)])
        for m, anc in enumerate((a, b), start=2*k):
            for q in fixes[m]:
                frames[q] ^= {m} | previous[anc]
            previous[anc] = {m}

    ops.extend([("H", 15), ("CX", 15, 16), ("CX", 8, 15), ("CX", 3, 16),
                ("CX", 0, 15), ("CX", 11, 16), ("CX", 16, 15), ("M", 15),
                ("CZ", 16, 0), ("CX", 16, 15)])
    for i, j in zip((8, 1, 5), (9, 6, 11)):
        ops.extend([("CX", i, 15), ("CZ", 16, j)])
    ops.extend([("CX", 16, 15), ("CX", 12, 15), ("M", 15), ("H", 16), ("M", 16)])
    ops.extend(("Z_IF", q, tuple(previous[15])) for q in (3, 11))
    ops.extend(("X_IF", q, tuple(sorted(bits))) for q, bits in enumerate(frames) if bits)
    return ops


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = score(circuit(), 15, 15, 0, 15, 17, css_hadamard=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
