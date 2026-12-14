"""Enumerate BDSW quant-ph/9604024v2, Tables 1 and 2 (EPP30.tex).

Computational order is source A,B; target A,B. No training or fitting.
The supplied tables are the fixed reference, including any discrepancies.
"""
from itertools import product

import numpy as np

from bbpssw import BXOR, I, PHIM, PHIP, PSIP, ROTATIONS, SINGLET, X, Y, Z

TOLERANCE = 1e-12
BELL = dict(zip(('00', '01', '10', '11'), (PHIP, PSIP, PHIM, SINGLET)))
ORDER = ('11', '10', '00', '01')


def _identify(ket, basis):
    label = max(basis, key=lambda key: abs(np.vdot(basis[key], ket)))
    reference = basis[label]
    overlap = np.vdot(reference, ket)
    phase = overlap / abs(overlap) if abs(overlap) else 1
    error = float(np.max(np.abs(ket - phase * reference)))
    return label, error


def _summary(rows):
    return {'denominator': len(rows),
            'matched': sum(row['matches'] for row in rows),
            'max_absolute_error': max(row['max_absolute_error'] for row in rows),
            'rows': rows}


def _single(gates, references):
    rows = []
    for (name, gate), expected in zip(gates, references):
        for source, paper in zip(ORDER, expected):
            actual, error = _identify(gate @ BELL[source], BELL)
            rows.append({'gate': name, 'input': source, 'paper': paper,
                         'actual': actual, 'max_absolute_error': error,
                         'matches': actual == paper and error <= TOLERANCE})
    return _summary(rows)


def simulate():
    """Return all 64 reference comparisons as a JSON-serializable dictionary.

    Each table-2 probability is the formal monomial of an independent
    Bell-diagonal source and target; no particular distribution is assumed.
    P means parallel target Z measurements (outcomes 00 or 11).
    """
    unilateral = _single(
        [(name, np.kron(gate, I)) for name, gate in zip(('I', 'X', 'Y', 'Z'), (I, X, Y, Z))],
        (ORDER, ('10', '11', '01', '00'), ('00', '01', '11', '10'),
         ('01', '00', '10', '11')))
    bilateral = _single(
        [('I', np.eye(4))] + list(zip(('Bx', 'By', 'Bz'), ROTATIONS)),
        (ORDER, ('11', '10', '01', '00'), ('11', '01', '00', '10'),
         ('11', '00', '10', '01')))
    joint_basis = {(s, t): np.kron(BELL[s], BELL[t]) for s, t in product(BELL, repeat=2)}
    # Table 1: rows are targets, columns are sources, in ORDER.
    source_rows = (('01', '00', '10', '11'),) * 2 + (ORDER,) * 2
    target_rows = (('10', '11', '11', '10'), ('11', '10', '10', '11'),
                   ('01', '00', '00', '01'), ('00', '01', '01', '00'))
    bxor_rows = []
    outputs = {}
    for target, sources, targets in zip(ORDER, source_rows, target_rows):
        for source, out_s, out_t in zip(ORDER, sources, targets):
            ket = joint_basis[source, target][BXOR]
            actual, error = _identify(ket, joint_basis)
            outputs[source, target] = (ket, actual, error)
            paper = [out_s, out_t]
            bxor_rows.append({'input': [source, target], 'paper': paper,
                              'actual': list(actual), 'max_absolute_error': error,
                              'matches': list(actual) == paper and error <= TOLERANCE})
    # Table 2, independently transcribed in binary-label order.
    reference = (
        ('00', '00', 'P'), ('00', '01', 'F'), ('10', '10', 'P'), ('10', '11', 'F'),
        ('01', '01', 'F'), ('01', '00', 'P'), ('11', '11', 'F'), ('11', '10', 'P'),
        ('10', '00', 'P'), ('10', '01', 'F'), ('00', '10', 'P'), ('00', '11', 'F'),
        ('11', '01', 'F'), ('11', '00', 'P'), ('01', '11', 'F'), ('01', '10', 'P'))
    probability_reference = (
        (2, 0, 0, 0), (1, 1, 0, 0), (1, 0, 1, 0), (1, 0, 0, 1),
        (1, 1, 0, 0), (0, 2, 0, 0), (0, 1, 1, 0), (0, 1, 0, 1),
        (1, 0, 1, 0), (0, 1, 1, 0), (0, 0, 2, 0), (0, 0, 1, 1),
        (1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1), (0, 0, 0, 2))
    rows = []
    for (s, t), (out_s, out_t, flag), powers in zip(
            product(BELL, repeat=2), reference, probability_reference):
        ket, actual, state_error = outputs[s, t]
        parallel = float(np.sum(np.abs(ket.reshape(4, 4)[:, [0, 3]]) ** 2))
        expected_parallel = float(flag == 'P')
        actual_powers = [int(s == label) + int(t == label) for label in BELL]
        error = max(state_error, abs(parallel - expected_parallel),
                    float(max(abs(a-b) for a, b in zip(actual_powers, powers))))
        actual_flag = 'P' if parallel > 0.5 else 'F'
        rows.append({'input': [s, t], 'paper': [out_s, out_t], 'actual': list(actual),
                     'paper_flag': flag, 'actual_flag': actual_flag,
                     'paper_parallel_probability': expected_parallel,
                     'actual_parallel_probability': parallel,
                     'parallel_probability_difference': parallel - expected_parallel,
                     'paper_probability_powers': list(powers),
                     'actual_probability_powers': actual_powers,
                     'max_absolute_error': error,
                     'matches': list(actual) == [out_s, out_t] and actual_flag == flag
                     and error <= TOLERANCE})
    return {'source': 'quant-ph/9604024v2 EPP30.tex Tables 1 and 2',
            'tolerance': TOLERANCE, 'probability_variable_order': list(BELL),
            'table1_unilateral': unilateral, 'table1_bilateral': bilateral,
            'table1_bxor': _summary(bxor_rows), 'table2': _summary(rows)}
