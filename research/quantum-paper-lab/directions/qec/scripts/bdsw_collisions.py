"""Exact finite-block trajectory counts for Bennett et al., Eq. (46)."""

import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
import bdsw_parity as circuit


def labels(x, m):
    return tuple(map(circuit.unpack, circuit.bits_of(x, m)))


def step(pairs, mask):
    """Parity and packed remaining labels. Empty mask: local discard rule."""
    if not any(mask):
        return 0, pack(pairs[1:])
    work, dest = circuit.transformed(pairs, mask)
    phase, bit = work[dest]
    for i, selected in enumerate(mask):
        if selected and i != dest:
            p, a = work[i]
            bit ^= a
            work[i] = (p ^ phase, a)
    del work[dest]
    return bit, pack(work)


def pack(pairs):
    value = 0
    for p, a in pairs:
        value = 4 * value + 2 * p + a
    return value


def successors(m, d, masks):
    """Group all nonempty masks by the surviving XOR difference."""
    pairs = labels(d, m)
    counts = Counter()
    merged = []
    for s, mask in enumerate(masks, 1):
        bit, y = step(pairs, mask)
        if bit != (s & d).bit_count() % 2:
            raise ArithmeticError("dot product mismatch")
        if bit == 0:
            if y:
                counts[y] += 1
            else:
                merged.append(s)
    if merged != [pack((a, p) for p, a in pairs)] or counts.total() != 4**m // 2 - 2:
        raise ArithmeticError("unexpected merge or survival count")
    return counts


def simulate(limit):
    previous = {False: [], True: []}
    rows = []
    for n in range(2, limit + 1):
        q = 4**n
        masks = [circuit.bits_of(s, n) for s in range(1, q)]
        paths = {full: [[0] * q for _ in range(n - 1)] for full in previous}
        for d in range(1, q):
            hist = successors(n, d, masks)
            for full in previous:
                if full:
                    _, left = step(labels(d, n), (0,) * n)
                    if left:
                        hist[left] += 1
                paths[full][0][d] = hist.total()
                for r, sub in enumerate(previous[full], 1):
                    paths[full][r][d] = sum(k * sub[y] for y, k in hist.items())
        for full in previous:
            denom = 1
            for r, v in enumerate(paths[full], 1):
                denom *= 4 ** (n + 1 - r) - (not full)
                low, high = min(v[1:]), max(v[1:])
                bound = Fraction(1, 2**r)
                pmax = Fraction(high, denom)
                rows.append(
                    dict(
                        n=n,
                        r=r,
                        rule="discard_first_if_empty" if full else "redraw_empty",
                        differences=q - 1,
                        ordered_inputs=q * (q - 1),
                        mask_sequences=denom,
                        parity_only_first_round=str(
                            Fraction(q // 2 - (not full), q - (not full))
                        ),
                        min_probability=str(Fraction(low, denom)),
                        max_probability=str(pmax),
                        argmin_xor=format(v.index(low, 1), f"0{2 * n}b"),
                        argmax_xor=format(v.index(high, 1), f"0{2 * n}b"),
                        paper_bound=str(bound),
                        max_minus_bound=str(pmax - bound),
                        max_decimal=float(pmax),
                        exceeding_differences=sum(k * 2**r > denom for k in v[1:]),
                    )
                )
        previous = paths
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    rows = simulate(5)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            dict(
                source="quant-ph/9604024v2 Eq. (46)",
                rows=rows,
                tested_difference_cases=sum(r["differences"] for r in rows),
                exceeding_cases=sum(r["exceeding_differences"] for r in rows),
            ),
            indent=2,
        )
        + "\n"
    )
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
