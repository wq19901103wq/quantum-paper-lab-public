"""BDSW quant-ph/9604024v2 (EPP30.tex): Bell-basis twirl checks.

Table 4 and Eqs. 99-103 are reproduced numerically in the paper's original
Bell-basis column order

    (Psi-, Phi-, Phi+, Psi+)   =   (SINGLET, PHIM, PHIP, PSIP)

using the Pauli gates and Bell kets from bbpssw.py and pure NumPy.  Pairs are
rotated bilaterally by U x U with U = (I + i sigma)/sqrt(2); the effective
Bell-basis matrix is V^dagger (U x U) V.

Every check returns a JSON-serialisable dict with the common keys

    matched, denominator, max_absolute_error, rows

and `rows` keeps every computed cell, including mismatches.
"""
import json
import operator
from functools import reduce

import numpy as np

from bbpssw import I, X, Y, Z, SINGLET, PHIM, PHIP, PSIP

TOL = 1e-12
BELL_LABELS = ["Psi-", "Phi-", "Phi+", "Psi+"]
BELL = np.array([SINGLET, PHIM, PHIP, PSIP])  # rows: the four kets
V = BELL.T  # columns: the four kets

# Table 4: expected image (target, coefficient) for each basis-ordered input.
TABLE4 = {
    "I": [(0, 1), (1, 1), (2, 1), (3, 1)],
    "Bx": [(0, 1), (1, 1), (3, 1j), (2, 1j)],
    "By": [(0, 1), (3, -1), (2, 1), (1, 1)],
    "Bz": [(0, 1), (2, 1j), (1, 1j), (3, 1)],
}

E100_WORDS = ["I", "xx", "yy", "zz", "xy", "yz", "zx", "yx",
              "xyxy", "yzyz", "zxzx", "yxyx"]
E101_WORDS = ["I", "xx", "yy", "zz"]
E102_WORDS = ["I", "xxxy", "xxxz"]
E103_WORDS = ["x", "y", "z"]


def to_bell_basis(op):
    return V.conj().T @ op @ V


def _generators():
    rots = {s: (I + 1j * p) / np.sqrt(2)
            for s, p in [("x", X), ("y", Y), ("z", Z)]}
    return {s: to_bell_basis(np.kron(rots[s], rots[s])) for s in rots}


GEN = _generators()


def word_matrix(word):
    """Matrix product of a word like 'xxxy' in written (paper) order."""
    if word == "I":
        return np.eye(4, dtype=complex)
    return reduce(operator.matmul, (GEN[ch] for ch in word))


def twirl(m, words):
    """Equal-weight average of U^dagger M U over the given Bell-basis unitaries."""
    us = [word_matrix(w) for w in words]
    return sum(u.conj().T @ m @ u for u in us) / len(us)


def werner_form(m):
    """Werner projection: keep the singlet, equalise the triplet block by its
    trace, and clear every off-diagonal entry."""
    out = np.zeros((4, 4), dtype=complex)
    out[0, 0] = m[0, 0]
    tr = m[1:, 1:].trace() / 3.0
    for k in range(1, 4):
        out[k, k] = tr
    return out


def _m(arr):
    """Represent complex entries by [real, imaginary] pairs in JSON."""
    return np.stack((arr.real, arr.imag), axis=-1).tolist()


def _units():
    for i, left in enumerate(BELL_LABELS):
        for j, right in enumerate(BELL_LABELS):
            unit = np.zeros((4, 4), dtype=complex)
            unit[i, j] = 1.0
            yield f"|{left}><{right}|", unit


def _report(rows):
    return {
        "matched": sum(row["matched"] for row in rows),
        "denominator": len(rows),
        "max_absolute_error": max(row["max_absolute_error"] for row in rows),
        "rows": rows,
    }


def _check_twirl(words, inputs, projector):
    rows = []
    for name, m in inputs:
        res = twirl(m, words)
        exp = projector(m)
        err = float(np.max(np.abs(res - exp)))
        rows.append({
            "input": name,
            "matched": err <= TOL,
            "max_absolute_error": err,
            "actual": _m(res),
            "expected": _m(exp),
        })
    return _report(rows)


def _check_table4():
    rows = []
    for op, images in TABLE4.items():
        if op == "I":
            mat = np.eye(4, dtype=complex)
        else:
            mat = GEN[op[1].lower()]
        for inp, (target, coeff) in enumerate(images):
            actual = mat[:, inp]
            expected = np.zeros(4, dtype=complex)
            expected[target] = coeff
            err = float(np.max(np.abs(actual - expected)))
            rows.append({
                "op": op,
                "input": BELL_LABELS[inp],
                "output": BELL_LABELS[target],
                "coefficient": "j" if np.isclose(coeff, 1j) else str(coeff),
                "matched": err <= TOL,
                "max_absolute_error": err,
                "actual": _m(actual[:, None]),
            })
    return _report(rows)


def simulate():
    units = list(_units())
    diag = [(key, m) for key, m in units if m.trace() == 1]
    offdiag = [(key, m) for key, m in units if m.trace() == 0]

    def diag_form(m):
        return np.diag(np.diag(m))

    # Eq. (99) defines the averaging rule for all four lists of rotations.
    results = {
        "source": "quant-ph/9604024v2 (EPP30.tex), Table 4 and Eqs. 99-103",
        "basis_order": list(BELL_LABELS),
        "tolerance": TOL,
        "table4": _check_table4(),
        "eq100": _check_twirl(E100_WORDS, units, werner_form),
        "eq101": _check_twirl(E101_WORDS, units, diag_form),
    }
    results["off_diagonal_diagnostics"] = {}
    for key, words in [("eq102", E102_WORDS), ("eq103", E103_WORDS)]:
        results[key] = _check_twirl(words, diag, werner_form)
        # The two short sequences assume Bell-diagonal inputs.
        extra = _check_twirl(words, offdiag, werner_form)
        results["off_diagonal_diagnostics"][key] = extra
    return results


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
