"""Canonical-form tests for affine qubit channels under Steane recursion."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fern_css_rotation as fern

DEPTH = 120
TOL = 1e-12
XC_PAPER = 0.870807
BC_PAPER = 0.927334


def mm(a, b):
    return [
        [math.fsum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def transpose(a):
    return [list(x) for x in zip(*a)]


def det3(a):
    return (
        a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
        - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
        + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    )


def rotation(axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    if axis == "x":
        r = [[1, 0, 0], [0, c, -s], [0, s, c]]
    elif axis == "y":
        r = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    else:
        r = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    return r


def affine_amplitude_damping(gamma, angle):
    """Explicit amplitude-damping Kraus channel followed by known X rotation."""
    if not 0 <= gamma < 1:
        raise ValueError("gamma outside [0,1)")
    k0 = [[1, 0], [0, math.sqrt(1 - gamma)]]
    k1 = [[0, math.sqrt(gamma)], [0, 0]]
    # PTM is derived from the Kraus operators on I,X,Y,Z, avoiding a guessed
    # translation/diagonal ordering.
    paulis = [
        [[1, 0], [0, 1]],
        [[0, 1], [1, 0]],
        [[0, -1j], [1j, 0]],
        [[1, 0], [0, -1]],
    ]
    out = [[0.0] * 4 for _ in range(4)]
    for j, p in enumerate(paulis):
        q = [[0j, 0j], [0j, 0j]]
        for k in (k0, k1):
            for a in range(2):
                for b in range(2):
                    q[a][b] += sum(
                        k[a][u] * p[u][v] * k[b][v] for u in range(2) for v in range(2)
                    )
        for i, sigma in enumerate(paulis):
            out[i][j] = (
                sum(sigma[a][b] * q[b][a] for a in range(2) for b in range(2)).real / 2
            )
    xrot = [[1, 0, 0, 0]] + [[0] + row for row in rotation("x", angle)]
    return mm(xrot, out)


def unital_frame(ptm):
    """Two-sided signed-SVD frame; return O_left, diagonal, O_right."""
    a = [row[1:] for row in ptm[1:]]
    # Jacobi diagonalization of A^T A, deterministic pivot order.
    s = mm(transpose(a), a)
    v = [[float(i == j) for j in range(3)] for i in range(3)]
    for _ in range(80):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda ij: abs(s[ij[0]][ij[1]]))
        if abs(s[p][q]) < 1e-15:
            break
        tau = (s[q][q] - s[p][p]) / (2 * s[p][q])
        t = math.copysign(1.0, tau) / (abs(tau) + math.sqrt(1 + tau * tau))
        c, sn = 1 / math.sqrt(1 + t * t), t / math.sqrt(1 + t * t)
        j = [[float(i == k) for k in range(3)] for i in range(3)]
        j[p][p] = j[q][q] = c
        j[p][q] = sn
        j[q][p] = -sn
        s = mm(transpose(j), mm(s, j))
        v = mm(v, j)
    order = sorted(range(3), key=lambda i: s[i][i], reverse=True)
    vals = [math.sqrt(max(0, s[i][i])) for i in order]
    right = [[v[r][i] for i in order] for r in range(3)]
    if det3(right) < 0:
        for row in right:
            row[2] *= -1
    left = [
        [
            math.fsum(a[r][k] * right[k][i] for k in range(3)) / vals[i]
            if vals[i] > 1e-14
            else float(r == i)
            for i in range(3)
        ]
        for r in range(3)
    ]
    # Orthonormalize roundoff; signed last diagonal carries orientation.
    for i in range(3):
        n = math.sqrt(math.fsum(x * x for x in (left[r][i] for r in range(3))))
        if n:
            for r in range(3):
                left[r][i] /= n
    if det3(left) < 0:
        for row in left:
            row[2] *= -1
    diag = mm(transpose(left), mm(a, right))
    return left, diag, right


def describe(m):
    return {
        "translation": [m[i][0] for i in range(1, 4)],
        "linear_diagonal": [m[i][i] for i in range(1, 4)],
        "linear": [row[1:] for row in m[1:]],
    }


def run_channel(gamma, angle):
    m = affine_amplitude_damping(gamma, angle)
    initial = describe(m)
    layers = []
    for level in range(DEPTH + 1):
        layers.append({"level": level, **describe(m)})
        if level < DEPTH:
            m = fern.encoded_first_layer(m)
    l, d, r = unital_frame(affine_amplitude_damping(gamma, angle))
    # Canonical axes are the signed singular directions; translation is
    # transformed by the output rotation and kept separate from diagonal data.
    t = initial["translation"]
    canonical_translation = [
        math.fsum(l[k][i] * t[k] for k in range(3)) for i in range(3)
    ]
    linear = [row[1:] for row in affine_amplitude_damping(gamma, angle)[1:]]
    rebuilt = mm(l, mm(d, transpose(r)))
    # Put the two largest canonical contractions on X and Z; Y is the
    # remaining axis. Keep the affine shift in the output coordinates.
    # Swap y,z and negate the old y in both frames. The signed permutation
    # must be a proper rotation, otherwise no unitary implements it.
    order = (0, 2, 1)
    orient = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    assert det3(orient) == 1
    canonical_translation[1] *= -1
    canonical = [[1.0, 0.0, 0.0, 0.0]]
    for i in order:
        canonical.append(
            [canonical_translation[i], *[d[i][j] if j == i else 0.0 for j in order]]
        )
    canonical_layers = []
    for level in range(DEPTH + 1):
        canonical_layers.append({"level": level, **describe(canonical)})
        if level < DEPTH:
            canonical = fern.encoded_first_layer(canonical)
    return {
        "gamma": gamma,
        "known_x_rotation_rad": angle,
        "initial": initial,
        "canonical_signed_diagonal": [d[i][i] for i in range(3)],
        "canonical_translation": [canonical_translation[i] for i in order],
        "rotation_after_svd": orient,
        "descending_axes": ["X", "Z", "Y"],
        "canonical_layers": canonical_layers,
        "svd_reconstruction_max_error": max(
            abs(rebuilt[i][j] - linear[i][j]) for i in range(3) for j in range(3)
        ),
        "layers": layers,
        "paper_reproduced": False,
    }


def evaluate():
    # Fixed physically valid channels span both sides of the paper's printed
    # diagonal and unit-disk thresholds; rotation prevents an axis-only shortcut.
    cases = [
        run_channel(g, a)
        for g, a in ((0.08, 0.31), (0.18, 0.31), (0.32, 0.31), (0.48, 0.31))
    ]
    return {
        "source": {
            "paper": "Fern, Kempe, Simic, Sastry, arXiv:quant-ph/0409084v2",
            "pages": "10 (Eq. 22 and VI.A.1), Proposition 6.3; Theorem 5.9",
            "url": "https://arxiv.org/pdf/quant-ph/0409084v2#page=10",
        },
        "protocol": "results/fern-canonical-20261218/protocol.md",
        "thresholds_printed": {"xc": XC_PAPER, "bc": BC_PAPER},
        "selection": "four predeclared amplitude-damping strengths, common known rotation; no fitting",
        "cases": cases,
        "limitations": [
            "Finite-depth trajectories are numerical checks, not a proof of Proposition 6.3.",
            "Amplitude damping plus one known rotation samples the affine-channel family, not all CPTP maps.",
        ],
        "paper_reproduced": False,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    path = Path(ap.parse_args().output)
    data = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "gamma",
                "rotation_rad",
                "level",
                "translation_x",
                "translation_y",
                "translation_z",
                "diagonal_x",
                "diagonal_y",
                "diagonal_z",
                "canonical_translation_x",
                "canonical_translation_y",
                "canonical_translation_z",
                "canonical_diagonal_x",
                "canonical_diagonal_y",
                "canonical_diagonal_z",
            ]
        )
        for c in data["cases"]:
            for row, can in zip(c["layers"], c["canonical_layers"]):
                w.writerow(
                    [
                        c["gamma"],
                        c["known_x_rotation_rad"],
                        row["level"],
                        *row["translation"],
                        *[row["linear"][i][i] for i in range(3)],
                        *can["translation"],
                        *[can["linear"][i][i] for i in range(3)],
                    ]
                )
    print(
        json.dumps(
            {"cases": len(data["cases"]), "levels_per_case": DEPTH + 1},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
