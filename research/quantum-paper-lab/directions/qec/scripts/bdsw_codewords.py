"""BDSW v2 Eqs. (79), (89)--(92), using the Fig.18 gate transcription.

Run: python scripts/bdsw_codewords.py (JSON on stdout; no output files).
Qubit 1 is the leftmost bit. U1^T is a transpose, not an adjoint:
reverse the circuit and transpose each local gate. Reference codewords are
used only for comparison, never to construct the circuit output.
"""
import json
import platform

import numpy as np

from bdsw_five import GATES

TOLERANCE = 1e-12
I = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.diag([1., -1.]).astype(complex)
NEGATIVE = '00000 11000 01100 00110 00011 10001'.split()
POSITIVE = '10010 10100 01001 01010 00101 11110 11101 11011 10111 01111'.split()


def paper_codewords():
    """Normalized Eq.(91), then Eq.(92)'s bit complement; columns v0,v1."""
    v0 = np.zeros(32, dtype=complex)
    for words, coefficient in ((NEGATIVE, -.25), (POSITIVE, .25)):
        for word in words:
            v0[int(word, 2)] = coefficient
    return np.column_stack((v0, v0[np.arange(32) ^ 31]))


def local_gate(matrix, qubit):
    result = np.ones((1, 1), dtype=complex)
    for q in range(1, 6):
        result = np.kron(result, matrix if q == qubit else I)
    return result


def gate_matrix(gate, rotation_sign=1, z_on_u1=True):
    kind, source, *target = gate
    if kind == 'Ry':
        return local_gate((I + rotation_sign * 1j * Y) / np.sqrt(2), source)
    if kind == 'Z':
        return local_gate(Z, source) if z_on_u1 else np.eye(32, dtype=complex)
    if kind != 'BXOR':
        raise ValueError('unknown gate: ' + kind)
    # The unilateral half of BXOR is CNOT, with the same control/target.
    columns = np.arange(32)
    rows = columns ^ (((columns >> (5-source)) & 1) << (5-target[0]))
    return np.eye(32, dtype=complex)[:, rows]


def encoding_unitary(rotation_sign=1, z_on_u1=True):
    """Actual Fig.18 U1^T, assembled from bdsw_five.GATES."""
    result = np.eye(32, dtype=complex)
    for gate in reversed(GATES):
        result = gate_matrix(gate, rotation_sign, z_on_u1).T @ result
    return result


def circuit_codewords(ancilla=0, rotation_sign=1, z_on_u1=True):
    if not isinstance(ancilla, int) or not 0 <= ancilla < 16:
        raise ValueError('ancilla must be an integer in [0,16)')
    return encoding_unitary(rotation_sign, z_on_u1)[:, [ancilla, 16+ancilla]]


def error_operators():
    """No error plus all fifteen single-qubit Pauli errors."""
    return [('I', np.eye(32, dtype=complex))] + [
        (f'{name}{q}', local_gate(matrix, q))
        for q in range(1, 6) for name, matrix in (('X', X), ('Y', Y), ('Z', Z))]


def correction_conditions(codewords):
    """All 16x16 ordered pairs; direct inner products, no syndrome shortcut."""
    errors = error_operators()
    e0 = np.column_stack([operator @ codewords[:, 0] for _, operator in errors])
    e1 = np.column_stack([operator @ codewords[:, 1] for _, operator in errors])
    diagonal_difference = e0.conj().T @ e0 - e1.conj().T @ e1
    cross = e1.conj().T @ e0
    rows = []
    for i, (left, _) in enumerate(errors):
        for j, (right, _) in enumerate(errors):
            rows.append(dict(i=left, j=right,
                             eq89_absolute_difference=float(abs(diagonal_difference[i, j])),
                             eq90_absolute_value=float(abs(cross[i, j]))))
    d89 = float(np.max(np.abs(diagonal_difference)))
    d90 = float(np.max(np.abs(cross)))
    return dict(ordered_pairs=len(rows), errors=[label for label, _ in errors],
                eq89_paper=0., eq89_max_absolute_difference=d89,
                eq90_paper=0., eq90_max_absolute_difference=d90,
                eq89_passed=d89 <= TOLERANCE, eq90_passed=d90 <= TOLERANCE,
                rows=rows)


def compare(actual, reference):
    # A single phase for both logical columns; never fit independent phases
    # or rotate the logical basis to force an amplitude match.
    overlap = np.vdot(reference, actual)
    phase = overlap / abs(overlap) if abs(overlap) > TOLERANCE else 1.+0j
    difference = actual - phase * reference
    amplitude = float(np.max(np.abs(difference)))
    projector = float(np.max(np.abs(actual @ actual.conj().T
                                        - reference @ reference.conj().T)))
    return dict(common_global_phase=[float(np.real(phase)), float(np.imag(phase))],
                amplitude_max_absolute_difference=amplitude,
                subspace_projector_max_absolute_difference=projector,
                amplitudes_passed=amplitude <= TOLERANCE,
                subspace_passed=projector <= TOLERANCE,
                amplitudes=[dict(bitstring=f'{i:05b}', logical=k,
                                 paper=[float(reference[i, k].real), float(reference[i, k].imag)],
                                 circuit=[float(actual[i, k].real), float(actual[i, k].imag)],
                                 absolute_difference=float(abs(difference[i, k])))
                            for k in range(2) for i in range(32)])


def evaluate():
    """Return JSON data, including unsuccessful original-condition results.

    No training, baseline optimization, sampling, or best-run selection.
    Z-on-U1 is explicit because the unilateral side cannot be inferred from
    the phase-free Bell-label GATES alone. The other side is diagnostic only.
    """
    reference = paper_codewords()
    actual = circuit_codewords()
    primary = compare(actual, reference)
    # Report basis mixing without applying it: Eq.(91) and Eq.(92) have
    # fixed logical labels, so even swapping columns is not an allowed fit.
    overlap = reference.conj().T @ actual
    primary['paper_basis_overlap'] = [
        [[float(value.real), float(value.imag)] for value in row] for row in overlap]
    primary['conditions'] = dict(ancilla='0000', rotation='(I+iY)/sqrt(2)',
                                 z_on_u1=True, input_order='logical,ancilla',
                                 transformation='U1 transpose')
    primary['correction'] = correction_conditions(actual)
    primary['orthonormality_max_absolute_difference'] = float(
        np.max(np.abs(actual.conj().T @ actual - np.eye(2))))
    diagnostics = []
    for sign in (1, -1):
        for z_on_u1 in (True, False):
            unitary = encoding_unitary(sign, z_on_u1)
            for ancilla in range(16):
                candidate = unitary[:, [ancilla, ancilla+16]]
                comparison = compare(candidate, reference)
                comparison.pop('amplitudes')
                diagnostics.append(dict(ancilla=f'{ancilla:04b}', rotation_sign=sign,
                                        z_on_u1=z_on_u1, **comparison))
    reproduced = all(primary[key] for key in ('amplitudes_passed', 'subspace_passed'))
    reproduced = reproduced and primary['correction']['eq89_passed'] and primary['correction']['eq90_passed']
    return dict(source='quant-ph/9604024v2 EPP30.tex 2904-2932, Eqs.(79),(89)-(92), Fig.18',
                source_url='https://arxiv.org/pdf/quant-ph/9604024v2',
                source_limitations='Checked EPP30.tex and Fig.18 (p.63). The caption does not '
                'specify which party applies Z. Here it is on U1.',
                scope='two codewords and exact single-Pauli correction only',
                target_runtime=dict(python='3.11', numpy='1.26.4'),
                tolerance=TOLERANCE, training_steps=0, selection_rule='fixed original-condition result',
                runtime=dict(python=platform.python_version(), numpy=np.__version__),
                paper_reproduced=bool(reproduced), primary=primary,
                paper_codeword_correction=correction_conditions(reference),
                diagnostics=dict(scope='supplemental; never replaces primary',
                                 candidates=64, rows=diagnostics))


if __name__ == '__main__':
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
