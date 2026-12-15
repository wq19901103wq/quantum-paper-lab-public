"""MEK v1 Figs. 8 and 2: exhaustive complex matrix comparisons, stdlib only."""

import argparse
import csv
import json
import math
from pathlib import Path

TOL = 1e-12
R = 1 / math.sqrt(2)
G = {
    "H": [[R, R], [R, -R]],
    "X": [[0, 1], [1, 0]],
    "Y": [[0, -1j], [1j, 0]],
    "Z": [[1, 0], [0, -1]],
    "S": [[1, 0], [0, 1j]],
    "Sd": [[1, 0], [0, -1j]],
}


def identity(n):
    return [[complex(i == j) for j in range(n)] for i in range(n)]


def circuit(n, columns):
    """Rows top to bottom = most to least significant bit. Columns chronological.
    Each gate is (name,target[,control]); controlled target glyph is not a solo gate.
    """
    u = identity(1 << n)
    for column in columns:
        occupied = set()
        for gate in column:
            name, target, *controls = gate
            wires = {target, *controls}
            if occupied & wires:
                raise ValueError("overlapping gates in column")
            occupied |= wires
            matrix = G[name]
            mask = 1 << (n - 1 - target)
            for low in range(1 << n):
                if low & mask or any(not low & (1 << (n - 1 - c)) for c in controls):
                    continue
                high = low | mask
                a, b = u[low][:], u[high][:]
                u[low] = [matrix[0][0] * x + matrix[0][1] * y for x, y in zip(a, b)]
                u[high] = [matrix[1][0] * x + matrix[1][1] * y for x, y in zip(a, b)]
    return u


# Explicit nonempty gate columns; qw and preparation/measurement have no unitary.
A = [
    [
        [("X", 1, 0), ("X", 2, 3)],
        [("X", 1, 2)],
        [("X", 0, 3)],
        [("H", 2)],
        [("X", 0, 3)],
        [("X", 1, 2)],
        [("X", 1, 0), ("X", 2, 3)],
    ],
    [[("X", 2, 3)], [("X", 1, 2)], [("H", 2)], [("X", 1, 2)], [("X", 2, 3)]],
    [
        [("H", 1), ("H", 2)],
        [("Z", 3, 2)],
        [("X", 2, 1)],
        [("Z", 2, 1)],
        [("H", 1), ("X", 2, 3)],
    ],
    [
        [("H", 1), ("H", 2)],
        [("S", 1), ("Sd", 3)],
        [("Z", 3, 1)],
        [("Y", 2, 1)],
        [("Y", 2, 3)],
        [("H", 1)],
    ],
]
B = [
    [
        [("H", 3, 0)],
        [("H", 2), ("H", 3)],
        [("S", 2), ("Sd", 4)],
        [("Z", 4, 2)],
        [("Y", 3, 2)],
        [("Y", 3, 4)],
        [("H", 2)],
        [("H", 3, 0)],
    ],
    [
        [("H", 2), ("H", 3)],
        [("S", 2), ("Sd", 4)],
        [("Z", 4, 2)],
        [("H", 3, 0)],
        [("Y", 3, 2)],
        [("Y", 3, 4)],
        [("H", 3, 0)],
        [("H", 2)],
    ],
    [
        [("H", 2), ("H", 3)],
        [("S", 2), ("Sd", 4)],
        [("Z", 4, 2)],
        [("Z", 3, 0)],
        [("Y", 3, 2)],
        [("H", 3, 0)],
        [("Y", 3, 4)],
        [("H", 3, 0)],
        [("H", 2)],
    ],
    [
        [("H", 2), ("H", 3)],
        [("S", 2), ("Sd", 4)],
        [("Z", 4, 2)],
        [("Z", 2, 0)],
        [("Y", 3, 2)],
        [("Y", 3, 4)],
        [("Z", 4, 0)],
        [("H", 2)],
    ],
]


def multiply(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def dagger(a):
    return [[x.conjugate() for x in col] for col in zip(*a)]


def compare(a, b):
    """a = phase*b, using one common phase over ALL matrix entries."""
    overlap = sum(x.conjugate() * y for ar, br in zip(b, a) for x, y in zip(ar, br))
    phase = overlap / abs(overlap) if abs(overlap) > TOL else 1 + 0j
    raw = max(abs(x - y) for ar, br in zip(a, b) for x, y in zip(ar, br))
    aligned = max(abs(x - phase * y) for ar, br in zip(a, b) for x, y in zip(ar, br))
    # Per-input alignment exposes classical basis dependent relative phases.
    phases, residual = [], 0.0
    for ac, bc in zip(zip(*a), zip(*b)):
        z = sum(y.conjugate() * x for x, y in zip(ac, bc))
        p = z / abs(z) if abs(z) > TOL else 1 + 0j
        if abs(z) > TOL:
            phases.append(p)
        residual = max(residual, max(abs(x - p * y) for x, y in zip(ac, bc)))
    spread = max((abs(p - q) for p in phases for q in phases), default=0)
    return dict(
        max_error=raw,
        phase_aligned_error=aligned,
        phase=[phase.real, phase.imag],
        phase_angle=math.atan2(phase.imag, phase.real),
        equal=raw <= TOL,
        equal_up_to_global_phase=aligned <= TOL,
        nontrivial_global_phase=aligned <= TOL and abs(phase - 1) > TOL,
        column_phase_spread=spread,
        column_aligned_error=residual,
        relative_phase_only=residual <= TOL and spread > TOL,
    )


def kraus(u, sign):
    """<X=sign| U |+>, leaving all four data inputs unconstrained."""
    return [
        [
            (u[i][j] + u[i][j + 16] + sign * u[i + 16][j] + sign * u[i + 16][j + 16])
            / 2
            for j in range(16)
        ]
        for i in range(16)
    ]


def code_basis():
    # Fig.2 encoder, inputs |logical1,0,logical2,+>.
    encoder = circuit(4, [[("X", 0, 3)], [("X", 1, 2)], [("X", 1, 0)], [("X", 2, 3)]])
    initial = [[0j] * 4 for _ in range(16)]
    for a in range(2):
        for b in range(2):
            for s in range(2):
                initial[(a << 3) | (b << 1) | s][2 * a + b] = R
    return multiply(encoder, initial)


def row(name, a, b, expected_equal=True):
    return dict(
        name=name,
        paper_error=0 if expected_equal else None,
        expected_equal=expected_equal,
        **compare(a, b),
    )


def build():
    au = [circuit(4, c) for c in A]
    bu = [circuit(5, c) for c in B]
    rows = []
    for label, us in (("8a", au), ("8b_unitary", bu)):
        rows += [row(f"{label}_{i + 1}={i + 2}", us[i], us[i + 1]) for i in range(3)]
    for sign in (1, -1):
        ks = [kraus(u, sign) for u in bu]
        rows += [
            row(f"8b_X{sign:+}_{i + 1}={i + 2}", ks[i], ks[i + 1]) for i in range(3)
        ]
        if sign == 1:
            for i, u in enumerate(bu):
                terms = [multiply(dagger(kraus(u, s)), kraus(u, s)) for s in (1, -1)]
                total = [
                    [terms[0][r][c] + terms[1][r][c] for c in range(16)]
                    for r in range(16)
                ]
                rows.append(row(f"8b_{i + 1}_completeness", total, identity(16)))
    # Printed b3 has ctrl{3} and control-qw on target row 3.
    # Diagnostic only: move both CZ endpoints to control row 2, not the target.
    repaired = [col[:] for col in B[2]]
    repaired[3] = [("Z", 2, 0)]
    fixed = circuit(5, repaired)
    rows.append(row("8b_nonadjacent_2=4", bu[1], bu[3]))
    for name, x, y in (("2=corrected3", bu[1], fixed), ("corrected3=4", fixed, bu[3])):
        rows.append(row("diagnostic_unitary_" + name, x, y))
        for sign in (1, -1):
            rows.append(
                row(f"diagnostic_X{sign:+}_" + name, kraus(x, sign), kraus(y, sign))
            )
    v = code_basis()
    logical_h = circuit(2, [[("H", 1)]])
    for i, u in enumerate(au):
        rows.append(
            row(f"8a_{i + 1}_logical_H2", multiply(u, v), multiply(v, logical_h))
        )
    # Stabilizer membership and induced 4x4 logical matrix, including coherence.
    for name, gates in (
        ("XXXX", [[("X", q) for q in range(4)]]),
        ("ZZZZ", [[("Z", q) for q in range(4)]]),
    ):
        rows.append(row("code_" + name, multiply(circuit(4, gates), v), v))
    # CH and CY on same target anticommute in their joint controlled sector.
    left = circuit(3, [[("H", 2, 0)], [("Y", 2, 1)]])
    right = circuit(3, [[("Y", 2, 1)], [("H", 2, 0)], [("Z", 1, 0)]])
    rows.append(row("CH_CY_swap_with_CZ", left, right))
    rows.append(
        row(
            "negative_swap_without_CZ",
            left,
            circuit(3, [[("Y", 2, 1)], [("H", 2, 0)]]),
            False,
        )
    )
    omitted = [col for i, col in enumerate(B[3]) if i != 3]
    bad = circuit(5, omitted)
    rows.append(row("negative_8b4_omit_ancilla_data_CZ", bu[3], bad, False))
    for sign in (1, -1):
        rows.append(
            row(f"negative_8b4_X{sign:+}", kraus(bu[3], sign), kraus(bad, sign), False)
        )
    # Additional witness. Encoded |00> is (|0000>+|1111>)/sqrt(2).
    plus = [list(zip(*multiply(kraus(u, 1), v)))[0] for u in bu + [fixed]]
    probs = [sum(abs(z) ** 2 for z in state) for state in plus]
    fidelity = [
        abs(sum(x.conjugate() * y for x, y in zip(plus[1], state))) ** 2
        / (probs[1] * p)
        for state, p in zip(plus, probs)
    ]
    return dict(
        encoded_00=dict(
            order=["b1", "b2", "b3", "b4", "modified_b3"],
            p_plus=probs,
            plus_fidelity_to_b2=fidelity,
        ),
        source="https://arxiv.org/pdf/1204.4221v1",
        figures=["8a", "8b", "2"],
        tolerance=TOL,
        arithmetic="Python complex binary64; all computational basis columns",
        rows=rows,
        logical_summary=dict(
            basis_words=["0000", "0110", "1100", "1010"],
            complement_superposition=True,
            expected="I tensor H",
            isometry_shape=[16, 4],
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = list(result["rows"][0])
    with (args.output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(result["rows"])


if __name__ == "__main__":
    main()
