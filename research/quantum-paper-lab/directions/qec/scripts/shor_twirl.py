#!/usr/bin/env python3
"""Shor–Smolin (quant-ph/9604006v2), eq. (9) twirl convention audit.

Only Python's standard library is used. The 24 projective single-qubit
Cliffords form an exact unitary 2-design, so their equal average reproduces
the Haar second moment for these density-matrix twirls.
"""

import argparse
import csv
from shor_smolin import threshold
import json
import math
from pathlib import Path

TOL = 1e-12
FC = threshold(5)  # local fixed k=5 crossing, scripts/shor_smolin.py


def mm(a, b):
    n, k, m = len(a), len(b), len(b[0])
    return [
        [sum(a[i][q] * b[q][j] for q in range(k)) for j in range(m)] for i in range(n)
    ]


def dagger(a):
    return [[a[j][i].conjugate() for j in range(len(a))] for i in range(len(a[0]))]


def kron(a, b):
    return [
        [a[i][j] * b[r][s] for j in range(len(a[0])) for s in range(len(b[0]))]
        for i in range(len(a))
        for r in range(len(b))
    ]


def outer(v):
    return [[x * y.conjugate() for y in v] for x in v]


def matadd(a, b):
    return [[x + y for x, y in zip(ar, br)] for ar, br in zip(a, b)]


def scale(a, x):
    return [[x * z for z in row] for row in a]


def cliffords():
    I = [[1 + 0j, 0j], [0j, 1 + 0j]]
    H = [[1 / math.sqrt(2), 1 / math.sqrt(2)], [1 / math.sqrt(2), -1 / math.sqrt(2)]]
    S = [[1 + 0j, 0j], [0j, 1j]]
    found = {((1 + 0j, 0j), (0j, 1 + 0j)): I}
    todo = [I]
    while todo:
        u = todo.pop()
        for g in (H, S):
            v = mm(g, u)
            flat = [z for row in v for z in row]
            pivot = next(z for z in flat if abs(z) > 1e-9)
            phase = pivot / abs(pivot)
            v = [[z / phase for z in row] for row in v]
            key = tuple(
                tuple(complex(round(z.real, 12), round(z.imag, 12)) for z in row)
                for row in v
            )
            if key not in found:
                found[key] = v
                todo.append(v)
    assert len(found) == 24, len(found)
    return list(found.values())


def rotate(rho, ua, ub):
    u = kron(ua, ub)
    return mm(mm(u, rho), dagger(u))


def twirl(rho, mode, us):
    acc = [[0j] * 4 for _ in range(4)]
    for u in us:
        if mode == "uu":
            v = kron(u, u)
        elif mode == "uustar":
            v = kron(u, [[z.conjugate() for z in row] for row in u])
        elif mode == "singlet":
            # Twirl in singlet frame: (I tensor -iY)|Phi+> = |Psi->.
            t = [[0j, -1 + 0j], [1 + 0j, 0j]]
            ti = dagger(t)
            v = mm(
                kron([[1 + 0j, 0j], [0j, 1 + 0j]], ti),
                mm(kron(u, u), kron([[1 + 0j, 0j], [0j, 1 + 0j]], t)),
            )
        else:
            raise ValueError(mode)
        acc = matadd(acc, mm(mm(v, rho), dagger(v)))
    return scale(acc, 1 / len(us))


def target(g):
    phi = [1 / math.sqrt(2), 0j, 0j, 1 / math.sqrt(2)]
    projector = outer(phi)
    identity = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    complement = [
        [identity[i][j] - projector[i][j] for j in range(4)] for i in range(4)
    ]
    return matadd(scale(projector, g), scale(complement, (1 - g) / 3))


def maxdiff(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def bell_diag(g, probs):
    # Φ+, Φ−, Ψ+, Ψ−, with maximal Φ+ overlap exactly g.
    states = ([1, 0, 0, 1], [1, 0, 0, -1], [0, 1, 1, 0], [0, 1, -1, 0])
    rho = [[0j] * 4 for _ in range(4)]
    if max(probs) != g or probs[0] != g or abs(sum(probs) - 1) > TOL:
        raise ValueError("invalid Bell probabilities")
    for p, v in zip(probs, states, strict=True):
        q = outer([complex(x / math.sqrt(2)) for x in v])
        rho = matadd(rho, scale(q, p))
    return rho


def run():
    us = cliffords()
    cases = []
    # Unequal Bell probabilities, followed by a known nontrivial local basis change.
    cases.append(
        (
            "asymmetric_bell_twisted_low",
            0.79,
            rotate(
                bell_diag(0.79, (0.79, 0.09, 0.07, 0.05)),
                [[0, 1], [1, 0]],
                [
                    [1 / math.sqrt(2), 1 / math.sqrt(2)],
                    [1 / math.sqrt(2), -1 / math.sqrt(2)],
                ],
            ),
        )
    )
    cases.append(
        (
            "asymmetric_bell_twisted_high",
            0.83,
            rotate(
                bell_diag(0.83, (0.83, 0.08, 0.06, 0.03)),
                [[0, 1], [1, 0]],
                [
                    [1 / math.sqrt(2), 1 / math.sqrt(2)],
                    [1 / math.sqrt(2), -1 / math.sqrt(2)],
                ],
            ),
        )
    )
    # Schmidt-real pure state: max overlap with a maximally entangled ket is
    # (sum singular values)^2/2 = (cos θ + sin θ)^2/2.
    theta = 0.31
    g_schmidt = (math.cos(theta) + math.sin(theta)) ** 2 / 2
    psi = [math.cos(theta), 0j, 0j, math.sin(theta)]
    cases.append(("schmidt_real_pure", g_schmidt, outer(psi)))
    cases.append(
        ("ideal_phi_plus", 1.0, outer([1 / math.sqrt(2), 0j, 0j, 1 / math.sqrt(2)]))
    )
    rows = []
    for name, g, rho in cases:
        aligned = rho
        # Rotate the known basis changes back for the first two cases.
        if name.startswith("asymmetric"):
            ua = [[0, 1], [1, 0]]
            ub = [
                [1 / math.sqrt(2), 1 / math.sqrt(2)],
                [1 / math.sqrt(2), -1 / math.sqrt(2)],
            ]
            aligned = rotate(rho, dagger(ua), dagger(ub))
        # Schmidt state is already in its maximally-overlapping Φ+ Schmidt axes.
        w = target(g)
        row = {
            "input": name,
            "g": g,
            "fc_k5": FC,
            "g_minus_fc": g - FC,
            "eligible_g_ge_fc": g >= FC,
        }
        phi = [1 / math.sqrt(2), 0j, 0j, 1 / math.sqrt(2)]
        phip = outer(phi)
        for mode, key in (
            ("uu", "uu_Werner_max_matrix_error"),
            ("uustar", "uUstar_Werner_max_matrix_error"),
            ("singlet", "singlet_same_U_roundtrip_max_matrix_error"),
        ):
            actual = twirl(aligned, mode, us)
            row[key] = maxdiff(actual, w)
            fidelity = sum(
                phip[i][j].conjugate() * actual[j][i]
                for i in range(4)
                for j in range(4)
            ).real
            row[mode + "_f_minus_g"] = fidelity - g
        rows.append(row)
    return {
        "paper": "Shor & Smolin, quant-ph/9604006v2, pp. 7–8, eq. (9)",
        "clifford_representatives": len(us),
        "second_moment": "exact unitary 2-design",
        "tolerance": TOL,
        "k5_fc": FC,
        "cases": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    result = run()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(result["cases"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(result["cases"])


if __name__ == "__main__":
    main()
