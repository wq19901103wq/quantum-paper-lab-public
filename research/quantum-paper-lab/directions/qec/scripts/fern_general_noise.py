#!/usr/bin/env python3
"""Direct 8x8 density-matrix simulation of Fern et al. §IV.B."""

import argparse
import csv
import json
from pathlib import Path

from fern_gates import (
    decode_recover as decode,
    encode,
    max_abs_difference as diff,
    pure_density as pure,
    six_states as states,
    trace,
)

GAMMA_N, GAMMA_ND = 0.17, 0.31
GRID = (0.0, 0.08, 0.16)
TOL = 1e-12
FIELDS = (
    "input",
    "e",
    "d",
    "direct_max_abs",
    "first_order_max_abs",
    "second_order_max_abs",
    "remainder_identity_error",
    "trace_error",
    "passed",
)


def zeros(n):
    return [[0j for _ in range(n)] for _ in range(n)]


def add_scaled(dst, src, scale):
    for i in range(len(dst)):
        for j in range(len(dst)):
            dst[i][j] += scale * src[i][j]
    return dst


def amp_kraus(g):
    return [[[1, 0], [0, (1 - g) ** 0.5]], [[0, g**0.5], [0, 0]]]


def tensor_kraus(ks, n):
    out = []
    for mask in range(1 << n):
        m = [[1 + 0j]]
        for bit in range(n):
            k = ks[(mask >> bit) & 1]
            size = len(m)
            nxt = zeros(size * 2)
            for i in range(size):
                for j in range(size):
                    for a in range(2):
                        for b in range(2):
                            nxt[2 * i + a][2 * j + b] = m[i][j] * k[a][b]
            m = nxt
        out.append(m)
    return out


def apply_kraus(rho, operators):
    n = len(rho)
    out = zeros(n)
    for k in operators:
        for i in range(n):
            for j in range(n):
                for a in range(n):
                    if k[i][a] == 0:
                        continue
                    for b in range(n):
                        out[i][j] += k[i][a] * rho[a][b] * k[j][b].conjugate()
    return out


KN = tensor_kraus(amp_kraus(GAMMA_N), 3)
KND = amp_kraus(GAMMA_ND)


def nchan(r):
    return apply_kraus(r, KN)


def ndchan(r):
    return apply_kraus(r, KND)


def ne(r):
    o = encode(r)
    return [[o[i ^ 1][j ^ 1] for j in range(8)] for i in range(8)]


def mix(a, b, x):
    return add_scaled(add_scaled(zeros(len(a)), a, 1 - x), b, x)


def direct_channel(rho, e, d):
    physical = nchan(mix(encode(rho), ne(rho), e))
    decoded = decode(physical)
    return mix(decoded, ndchan(decoded), d)


def calculate():
    rows = []
    shrink = []
    for label, v in states().items():
        rho = pure(v)
        ideal = decode(nchan(encode(rho)))
        alt = decode(nchan(ne(rho)))
        noisy_ideal = ndchan(ideal)
        noisy_alt = ndchan(alt)
        for e in GRID:
            for d in GRID:
                direct = direct_channel(rho, e, d)
                first = add_scaled(
                    add_scaled(add_scaled(zeros(2), ideal, 1 - e - d), noisy_ideal, d),
                    alt,
                    e,
                )
                cross = add_scaled(add_scaled(zeros(2), ideal, 1), noisy_ideal, -1)
                cross = add_scaled(cross, alt, -1)
                cross = add_scaled(cross, noisy_alt, 1)
                second = [[e * d * x for x in row] for row in cross]
                predicted = add_scaled(
                    [[first[i][j] for j in range(2)] for i in range(2)], second, 1
                )
                rem = diff(direct, predicted)
                row = {
                    "input": label,
                    "e": e,
                    "d": d,
                    "direct_max_abs": diff(direct, ideal),
                    "first_order_max_abs": diff(direct, first),
                    "second_order_max_abs": max(abs(x) for rr in second for x in rr),
                    "remainder_identity_error": rem,
                    "trace_error": abs(trace(direct) - 1),
                    "passed": rem <= TOL and abs(trace(direct) - 1) <= TOL,
                }
                rows.append(row)
                if label == "+X" and e == d and e:
                    shrink.append(
                        (e, row["first_order_max_abs"], row["second_order_max_abs"])
                    )
    return {
        "paper_id": "arxiv:quant-ph/0409084",
        "paper_version": "quant-ph/0409084v2 p.5 §IV.B",
        "paper_numeric_table": None,
        "paper_comparison": "公式对照；本地差值为直接通道减一阶预测，无原文数值表。",
        "model": {
            "code": "three-qubit repetition code; six states; majority recovery",
            "N": "independent amplitude damping on each physical qubit, gamma=0.17",
            "N_E": "X on physical qubit 0 after ideal encoding",
            "N_D": "ideal recovery followed by logical amplitude damping, gamma=0.31",
            "matrices": "direct 8x8 density matrices and Kraus channels",
        },
        "grid": {"e": GRID, "d": GRID, "inputs": list(states()), "records": len(rows)},
        "metrics": {
            "tolerance": TOL,
            "max_remainder_identity_error": max(
                r["remainder_identity_error"] for r in rows
            ),
            "max_trace_error": max(r["trace_error"] for r in rows),
            "all_passed": all(r["passed"] for r in rows),
            "diagonal_half_scaling": [
                {"epsilon": x, "first_order_residual": y, "second_order_term": z}
                for x, y, z in shrink
            ],
            "halving_second_order_ratio": shrink[1][1] / shrink[0][1],
            "maximum_first_order_error": max(r["first_order_max_abs"] for r in rows),
        },
        "selection": "fixed full grid; no sampling, training or parameter selection",
        "limitations": "Local channel choices illustrate §IV.B algebra; they are not numerical results claimed by the paper.",
        "records": rows,
    }


def write_outputs(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    result = calculate()
    path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(result["records"])
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    a = p.parse_args()
    r = write_outputs(a.output)
    print(json.dumps(r["metrics"], ensure_ascii=False))


if __name__ == "__main__":
    main()
