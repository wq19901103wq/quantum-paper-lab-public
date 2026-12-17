#!/usr/bin/env python3
"""Full Pauli recursion for Fern et al. generalized Shor CSS blocks."""

import argparse
import csv
import json
import math
from pathlib import Path


def block(a, b, q):
    """q[u][v]; inner majority(u)/parity(v), then outer parity(u)/majority(v)."""
    if a < 1 or b < 1 or a % 2 == 0 or b % 2 == 0:
        raise ValueError("only positive odd block sizes are implemented")
    # Sum independent physical labels into each inner group's output pair.
    inner = [[0.0, 0.0], [0.0, 0.0]]
    for code in range(4**a):
        u = v = 0
        weight = 1.0
        for _ in range(a):
            label = code & 3
            code >>= 2
            x, z = label >> 1, label & 1
            weight *= q[x][z]
            u += x
            v ^= z
        inner[int(u > a // 2)][v] += weight
    out = [[0.0, 0.0], [0.0, 0.0]]
    # DP over b inner groups; state is number of v errors and u parity.
    dp = {(0, 0): 1.0}
    for _ in range(b):
        nxt = {}
        for (count, parity), w in dp.items():
            for u in range(2):
                for v in range(2):
                    key = (count + v, parity ^ u)
                    nxt[key] = nxt.get(key, 0.0) + w * inner[u][v]
        dp = nxt
    for (count, u), w in dp.items():
        out[u][int(count > b // 2)] += w
    return out


def marginals(q):
    px = q[1][0] + q[1][1]
    pz = q[0][1] + q[1][1]
    return px, pz


def axis_map(n, t):
    p = (1 - t) / 2
    tail = sum(
        math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n // 2 + 1, n + 1)
    )
    if n % 2 == 0:
        k = n // 2
        tail += 0.5 * math.comb(n, k) * p**k * (1 - p) ** (n - k)
    return 1 - 2 * tail


def root(n, m, axis):
    def f(t):
        return axis_map(m, t**n) - t if axis == "x" else axis_map(n, t) ** m - t

    lo, hi = 1e-10, 1 - 1e-10
    for _ in range(100):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def channel(px, pz, py):
    return [[1 - px - pz + py, pz - py], [px - py, py]]


def calculate():
    cases = []
    for a, b, name in ((3, 5, "[[15,1,3]]"), (5, 5, "[[25,1,5]]")):
        xc, zc = root(a, b, "x"), root(a, b, "z")
        cases.append(
            {
                "code": name,
                "a": a,
                "b": b,
                "paper_x": {3: 0.794438, 5: 0.916208}[a],
                "paper_z": {3: 0.850432, 5: 0.645611}[a],
                "x_c": xc,
                "z_c": zc,
                "x_delta": xc - {3: 0.794438, 5: 0.916208}[a],
                "z_delta": zc - {3: 0.850432, 5: 0.645611}[a],
            }
        )
    rows = []
    for a, b, name in ((3, 5, "[[15,1,3]]"), (5, 5, "[[25,1,5]]")):
        xc, zc = root(a, b, "x"), root(a, b, "z")
        tc = max(xc, zc)
        for side, delta in (("below", -1e-6), ("above", 1e-6)):
            p = 1 - (tc + delta)
            q = channel(p / 2, p / 2, p / 4)
            out = block(a, b, q)
            rows.append(
                {
                    "code": name,
                    "axis": "depolarizing diagonal",
                    "side": side,
                    "threshold": tc,
                    "physical_p": p,
                    "P_I": out[0][0],
                    "P_X": out[1][0],
                    "P_Y": out[1][1],
                    "P_Z": out[0][1],
                    "F_identity": out[0][0],
                    "F_average": (2 * out[0][0] + 1) / 3,
                }
            )
        # Same marginals; vary Y overlap from zero to its maximum.
        px, pz = 0.12, 0.18
        for py in (0.0, min(px, pz)):
            out = block(a, b, channel(px, pz, py))
            rows.append(
                {
                    "code": name,
                    "axis": "correlation",
                    "side": f"P_Y={py:g}",
                    "threshold": None,
                    "physical_p": None,
                    "P_I": out[0][0],
                    "P_X": out[1][0],
                    "P_Y": out[1][1],
                    "P_Z": out[0][1],
                    "F_identity": out[0][0],
                    "F_average": (2 * out[0][0] + 1) / 3,
                }
            )
    return {
        "paper": "arxiv:quant-ph/0409084v2 §V.B",
        "order": "pf_b after bf_a",
        "logical_order": "I,X,Y,Z",
        "cases": cases,
        "supplemental_channels": rows,
    }, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    data, rows = calculate()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
