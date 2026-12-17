"""Full Pauli-transfer recursion for the physical X rotation in Fern VI.A.1."""

import argparse
import csv
import json
import math
from pathlib import Path

TOL = 1e-12
DEPTH = 120
PAPER_THETA = 0.383572


def g(u, v):
    return u**3 * (7 - 3 * u**4 - 21 * v**4) / 4


def codewords():
    return [
        sum((bin(a & b).count("1") & 1) << (b - 1) for b in range(1, 8))
        for a in range(8)
    ]


def logical_expansion(lx, lz):
    words = codewords()
    for u in words:
        for v in words:
            x, z = u ^ (127 * lx), v ^ (127 * lz)
            # Pauli basis I,X,Y,Z; signs retain Y=iXZ in the logical operators.
            phase = (lx * lz - bin(x & z).count("1")) % 4
            assert phase in (0, 2)
            sign = 1 if phase == 0 else -1
            word = tuple(
                (0, 1, 3, 2)[((x >> j) & 1) + 2 * ((z >> j) & 1)] for j in range(7)
            )
            weight = (1 - bin(x).count("1") / 4) * (1 - bin(z).count("1") / 4)
            yield word, sign, weight


EXPANSIONS = [tuple(logical_expansion(*v)) for v in ((0, 0), (1, 0), (1, 1), (0, 1))]


def encoded_first_layer(ptm):
    """Stable-subspace Pauli expansion, including syndrome recovery signs."""
    out = []
    for output in EXPANSIONS:
        row = []
        for inp in EXPANSIONS:
            terms = []
            for ow, os, od in output:
                if not od:
                    continue
                for iw, ins, _ in inp:
                    prod = math.prod(ptm[a][b] for a, b in zip(ow, iw))
                    terms.append(od * os * ins * prod)
            row.append(math.fsum(terms))
        out.append(row)
    return out


def family(c, s):
    """Trace preserving X-axis channels, including damping inside the disk."""
    if c * c + s * s > 1 + TOL:
        raise ValueError("outside the physical disk")
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, c, s],
        [0.0, 0.0, -s, c],
    ]


def rotation_ptm(theta):
    return family(math.cos(theta), math.sin(theta))


def apply_level(m):
    # Steane recovery restricted to Kraus operators in span{I,X}.
    c, s = m[2][2:4]
    if gap(m, family(c, s)) > TOL:
        raise ValueError("not an X-axis channel")
    return family(g(c, s), -g(s, c))


def gap(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def compose(a, b):
    return [
        [math.fsum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)]
        for i in range(4)
    ]


def checks():
    rows = []
    for theta in (0.0, 0.1, -0.1, 0.3, PAPER_THETA, -PAPER_THETA, 0.5, math.pi / 4):
        m = rotation_ptm(theta)
        # Equal inverse half rotations before and after the physical channel.
        inv = rotation_ptm(-theta / 2)
        corrected = compose(inv, compose(m, inv))
        record = {
            "theta": theta,
            "eq22_distance": distance(corrected),
            "eq22_encoded_distance": distance(encoded_first_layer(corrected)),
            "step_errors": [],
        }
        for _ in range(3):
            raw = encoded_first_layer(m)
            m = apply_level(m)
            record["step_errors"].append(gap(m, raw))
        rows.append(record)
    return rows


def distance(m):
    ident = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    return max(abs(m[i][j] - ident[i][j]) for i in range(4) for j in range(4))


def iter_ptm(theta, depth=DEPTH):
    m = rotation_ptm(theta)
    for _ in range(depth):
        m = apply_level(m)
    return m


def classify(theta, depth=DEPTH):
    return distance(iter_ptm(theta, depth)) <= TOL


def find_boundary(depth=DEPTH):
    lo, hi = 0.0, math.pi / 4
    # The threshold is between convergent rotations (low angle) and the
    # non-convergent branch. Verify endpoints before relying on bisection.
    if not classify(lo, depth) or classify(hi, depth):
        raise RuntimeError("full-PTM boundary bracket failed")
    for _ in range(60):
        mid = (lo + hi) / 2
        if classify(mid, depth):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2, lo, hi


def evaluate():
    theta, lo, hi = find_boundary()
    controls = checks()
    initial = rotation_ptm(theta)
    direct = encoded_first_layer(initial)
    recursive = apply_level(initial)
    discrepancy = max(
        abs(direct[i][j] - recursive[i][j]) for i in range(4) for j in range(4)
    )
    layers = []
    m = initial
    for level in range(DEPTH + 1):
        layers.append(
            {
                "level": level,
                "ptm": m,
                "translation": [m[i][0] for i in range(1, 4)],
                "off_diagonal_max": max(
                    abs(m[i][j]) for i in range(1, 4) for j in range(1, 4) if i != j
                ),
                "identity_distance": distance(m),
            }
        )
        if level < DEPTH:
            m = apply_level(m)
    return {
        "source": {
            "citation": "Fern et al., arXiv:quant-ph/0409084v2, p.10, VI.A.1 and Eq. (22)",
            "url": "https://arxiv.org/pdf/quant-ph/0409084v2#page=10",
        },
        "protocol": "results/fern-css-rotation-20261218/protocol.md",
        "model": {
            "physical_unitary": "exp(i theta X/2)",
            "pauli_order": ["I", "X", "Y", "Z"],
            "initial_ptm": rotation_ptm(theta),
            "translation": "rows 1..3 of column 0",
        },
        "paper_reference": {
            "theta_c_printed_rad": PAPER_THETA,
            "source": "p.10 VI.A.1 final paragraph",
            "absolute_tolerance_rad": 5e-7,
        },
        "result": {
            "theta_c_rad": theta,
            "bracket_rad": [lo, hi],
            "difference_from_printed_rad": theta - PAPER_THETA,
            "passes_printed_tolerance": abs(theta - PAPER_THETA) <= 5e-7,
            "depth": DEPTH,
            "classification_tolerance": TOL,
            "final_ptm": m,
            "final_distance": distance(m),
        },
        "first_layer": {
            "stabilizer_pauli_expansion_ptm": direct,
            "recursive_ptm": recursive,
            "max_abs_difference": discrepancy,
            "independent_check_passed": discrepancy <= 1e-12,
        },
        "eq22_perfect_rotation_control": controls,
        "boundary_by_depth": {
            str(n): find_boundary(n)[0] for n in (80, 119, 120, 121, 240)
        },
        "bracketing_channels": [iter_ptm(theta + eps) for eps in (-1e-8, 1e-8)],
        "layers": layers,
        "paper_reproduced": False,
        "limitations": [
            "X-axis channels and ideal independent CSS recovery only.",
            "A finite-depth boundary is not a proof of the infinite-depth limit.",
        ],
    }


def run(path):
    data = evaluate()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "level",
                "identity_distance",
                "translation_x",
                "translation_y",
                "translation_z",
                "off_diagonal_max",
                "paper_theta_c_rad",
                "computed_theta_c_rad",
                "difference_rad",
            )
        )
        for x in data["layers"]:
            w.writerow(
                (
                    x["level"],
                    x["identity_distance"],
                    *x["translation"],
                    x["off_diagonal_max"],
                    PAPER_THETA,
                    data["result"]["theta_c_rad"],
                    data["result"]["difference_from_printed_rad"],
                )
            )
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    a = p.parse_args()
    d = run(a.output)
    print(json.dumps(d["result"], ensure_ascii=False))
