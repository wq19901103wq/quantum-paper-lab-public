"""Exact recovery maps for Fern arXiv:quant-ph/0703258v3, Section VIII.

Only Python's standard library is used.  Polynomial coefficients are exact
Fractions; no sampling, fitting, or selection from the printed answers occurs.
"""
import argparse
import csv
import itertools
import json
from fractions import Fraction
from functools import lru_cache, reduce
from math import gcd
from pathlib import Path

PAULIS = ('I', 'X', 'Y', 'Z')
LOGICAL = ('I', 'X', 'Y', 'Z')
BASIS2 = tuple(a + b for a in PAULIS for b in PAULIS)
PROJECTORS = {
    'I': (('II', 1), ('ZZ', 1)),
    'X': (('XX', 1), ('YY', -1)),
    'Y': (('XY', 1), ('YX', 1)),
    'Z': (('IZ', 1), ('ZI', 1)),
}
REPRESENTATIVES = {'I': 'II', 'X': 'XX', 'Y': 'XY', 'Z': 'IZ'}
TOLERANCE = 0


def poly(*coefficients):
    result = list(Fraction(v) for v in coefficients)
    while len(result) > 1 and not result[-1]:
        result.pop()
    return tuple(result or [Fraction(0)])


ZERO, ONE, X = poly(0), poly(1), poly(0, 1)


def padd(a, b):
    n = max(len(a), len(b))
    return poly(*((a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0)
                  for i in range(n)))


def pscale(a, scale):
    return poly(*(Fraction(scale) * v for v in a))


def psub(a, b):
    return padd(a, pscale(b, -1))


def pmul(a, b):
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, u in enumerate(a):
        for j, v in enumerate(b):
            out[i + j] += u * v
    return poly(*out)


def pstr(a):
    """Canonical ascending polynomial with a common positive denominator."""
    denominator = reduce(lambda d, v: d * v.denominator // gcd(d, v.denominator),
                         a, 1)
    integers = [v.numerator * (denominator // v.denominator) for v in a]
    terms = []
    for power, coefficient in enumerate(integers):
        if not coefficient:
            continue
        sign = '-' if coefficient < 0 else '+'
        magnitude = abs(coefficient)
        variable = '' if power == 0 else ('x' if power == 1 else f'x^{power}')
        body = (str(magnitude) if magnitude != 1 or not variable else '') + variable
        terms.append((sign, body))
    if not terms:
        return '0'
    text = ('-' if terms[0][0] == '-' else '') + terms[0][1]
    text += ''.join(sign + body for sign, body in terms[1:])
    if denominator == 1:
        return text
    if len(terms) == 1:
        return f'{text}/{denominator}'
    return f'({text})/{denominator}'


def signed_delta(a):
    text = pstr(a)
    return '+0' if a == ZERO else (text if text.startswith('-') else '+' + text)


def commute(a, b):
    """Symplectic sign of two Pauli strings, without their overall phase."""
    if len(a) != len(b):
        raise ValueError('Pauli strings must have equal lengths')
    sign = 1
    for u, v in zip(a, b):
        if u != 'I' and v != 'I' and u != v:
            sign = -sign
    return sign


def apply_pauli(word, basis_state):
    """Return ((real,imag), output_basis_state) for a computational basis ket."""
    phase = (1, 0)
    output = basis_state
    for position, letter in enumerate(word):
        bit = (basis_state >> (len(word) - 1 - position)) & 1
        mask = 1 << (len(word) - 1 - position)
        if letter == 'X':
            output ^= mask
        elif letter == 'Y':
            output ^= mask
            factor = (0, 1) if bit == 0 else (0, -1)
            phase = (phase[0] * factor[0] - phase[1] * factor[1],
                     phase[0] * factor[1] + phase[1] * factor[0])
        elif letter == 'Z' and bit:
            phase = (-phase[0], -phase[1])
    return phase, output


def summed_action(terms, basis_state):
    result = {}
    for word, coefficient in terms:
        phase, output = apply_pauli(word, basis_state)
        value = (Fraction(coefficient * phase[0], 2),
                 Fraction(coefficient * phase[1], 2))
        old = result.get(output, (Fraction(0), Fraction(0)))
        result[output] = (old[0] + value[0], old[1] + value[1])
    return {k: v for k, v in result.items() if v != (0, 0)}


def table_one_checks():
    checks = []
    for logical in LOGICAL:
        for state in range(4):
            if state in (0, 3):
                phase, output = apply_pauli(logical, 0 if state == 0 else 1)
                expected = {0 if output == 0 else 3: phase}
            else:
                expected = {}
            projected = summed_action(PROJECTORS[logical], state)
            checks.append(dict(logical=logical, object='projection', state=state,
                               passed=projected == expected))
            if state in (0, 3):
                represented = summed_action(((REPRESENTATIVES[logical], 2),), state)
                checks.append(dict(logical=logical, object='representative', state=state,
                                   passed=represented == expected))
    return checks


@lru_cache(maxsize=None)
def error_logical(recovery, error):
    """Logical Pauli of Pi*recovery*error*Pi, including its code action."""
    if commute(error, 'ZZ') != commute(recovery, 'ZZ'):
        return None
    for logical in LOGICAL:
        ratios = []
        for state in (0, 3):
            phase_e, output_e = apply_pauli(error, state)
            phase_r, output = apply_pauli(recovery, output_e)
            phase = (phase_e[0] * phase_r[0] - phase_e[1] * phase_r[1],
                     phase_e[0] * phase_r[1] + phase_e[1] * phase_r[0])
            expected_phase, expected_bit = apply_pauli(logical, 0 if state == 0 else 1)
            expected_output = 0 if expected_bit == 0 else 3
            if output != expected_output:
                break
            conjugate = (expected_phase[0], -expected_phase[1])
            ratios.append((phase[0] * conjugate[0] - phase[1] * conjugate[1],
                           phase[0] * conjugate[1] + phase[1] * conjugate[0]))
        if len(ratios) == 2 and ratios[0] == ratios[1]:
            return logical
    return None


@lru_cache(maxsize=None)
def basis_coefficients(recovery, pauli):
    """Table II row from 16 physical errors and an inverse Pauli transform."""
    coefficients = []
    for logical in LOGICAL:
        value = Fraction(0)
        for error in BASIS2:
            effective = error_logical(recovery, error)
            if effective is not None:
                value += Fraction(commute(effective, logical) * commute(error, pauli), 16)
        coefficients.append(value)
    return tuple(coefficients)


def basis_enumeration():
    return [dict(recovery=recovery, pauli=pauli,
                 coefficients=[str(v) for v in basis_coefficients(recovery, pauli)])
            for recovery in ('II', 'XI', 'IX') for pauli in BASIS2]


def quasi(recovery, lambdas):
    if set(lambdas) != set(BASIS2):
        raise ValueError('exactly 16 ordered two-qubit Pauli eigenvalues are required')
    return tuple(reduce(padd, (pscale(lambdas[pauli], basis_coefficients(recovery, pauli)[j])
                               for pauli in BASIS2), ZERO) for j in range(4))


def formula_coefficients(recovery, logical):
    """Sparse printed Table II formula, used only as the comparison target."""
    words = {'II': {'I': ('II', 'ZZ'), 'X': ('XX', 'YY'),
                    'Y': ('XY', 'YX'), 'Z': ('IZ', 'ZI')},
             'XI': {'I': ('II', 'ZZ'), 'X': ('XX', 'YY'),
                    'Y': ('XY', 'YX'), 'Z': ('IZ', 'ZI')},
             'IX': {'I': ('II', 'ZZ'), 'X': ('XX', 'YY'),
                    'Y': ('YX', 'XY'), 'Z': ('ZI', 'IZ')}}[recovery][logical]
    signs = {'II': (1, 1), 'XI': (1, -1), 'IX': (1, -1)}[recovery]
    return tuple((word, Fraction(sign, 2)) for word, sign in zip(words, signs))


def bit_flip_lambdas():
    powers = (ONE, X, pmul(X, X))
    return {word: powers[sum(v in 'YZ' for v in word)] for word in BASIS2}


def product_lambdas(probabilities):
    transfers = []
    for probs in probabilities:
        if sum(probs) != 1 or min(probs) < 0:
            raise ValueError('not a legal Pauli probability vector')
        transfers.append({b: sum((p * commute(a, b) for a, p in zip(PAULIS, probs)),
                                 Fraction(0)) for b in PAULIS})
    return {a + b: poly(transfers[0][a] * transfers[1][b])
            for a in PAULIS for b in PAULIS}


def flip_mass(bits):
    q, p = poly(Fraction(1, 2), Fraction(1, 2)), poly(Fraction(1, 2), Fraction(-1, 2))
    result = ONE
    for bit in bits:
        result = pmul(result, p if bit else q)
    return result


def recovery_word(bits, levels):
    if levels == 1:
        return 'XI' if bits[0] ^ bits[1] else 'II'
    inner = (bits[0] ^ bits[1], bits[2] ^ bits[3])
    logical = (bits[0] ^ inner[0], bits[2] ^ inner[1])
    recovery = [inner[0], 0, inner[1], 0]
    if logical[0] ^ logical[1]:
        recovery[0] ^= 1
        recovery[1] ^= 1
    return ''.join('X' if bit else 'I' for bit in recovery)


def enumeration(levels):
    """Retain every ordered I/X string and select by exact posterior mass."""
    if levels not in (1, 2):
        raise ValueError("only the one- and two-level codes are supported")
    records = []
    for bits in itertools.product((0, 1), repeat=2 * levels):
        if levels == 1:
            syndrome = (bits[0] ^ bits[1],)
            logical = bits[0] ^ syndrome[0]
        else:
            inner = (bits[0] ^ bits[1], bits[2] ^ bits[3])
            before = (bits[0] ^ inner[0], bits[2] ^ inner[1])
            top = before[0] ^ before[1]
            syndrome = inner + (top,)
            logical = before[0] ^ top
        records.append(dict(bits=bits, syndrome=syndrome, mass=flip_mass(bits),
                            recovery=recovery_word(bits, levels), logical=logical,
                            optimized_recovery=None, optimized_logical=None))
    groups = {}
    for record in records:
        groups.setdefault(record['syndrome'], []).append(record)
    for group in groups.values():
        # On 0<x<1, q>p.  Fewer physical flips therefore has larger mass;
        # equal flip counts are exact polynomial ties and retain the default.
        # At x=1, additional zero-mass ties do not change any output map.
        if sorted(r['logical'] for r in group) != [0, 1]:
            raise ValueError("expected one error string per logical coset")
        weights = {r['logical']: sum(r['bits']) for r in group}
        toggle = weights[1] < weights[0]
        logical_x = 'XX' if levels == 1 else 'XXXX'
        for record in group:
            record['optimized_logical'] = record['logical'] ^ toggle
            record['optimized_recovery'] = (
                ''.join('X' if a != b else 'I'
                        for a, b in zip(record['recovery'], logical_x))
                if toggle else record['recovery'])
    return records


def total_map(records, optimized=False):
    key = 'optimized_logical' if optimized else 'logical'
    result = [ZERO] * 4
    for record in records:
        sign = -1 if record[key] else 1
        contribution = (record['mass'], record['mass'],
                        pscale(record['mass'], sign), pscale(record['mass'], sign))
        result = [padd(a, b) for a, b in zip(result, contribution)]
    return tuple(result)


def comparison(item, source, paper, calculated, expected):
    delta = psub(calculated, expected)
    return dict(item=item, source=source, paper=paper, calculated=pstr(calculated),
                delta=signed_delta(delta), tolerance=TOLERANCE, passed=delta == ZERO)


def vector_comparisons(rows, prefix, source, paper_expressions, calculated, expected):
    for j, logical in enumerate(LOGICAL):
        rows.append(comparison(f'{prefix}.{logical}', source, paper_expressions[j],
                               calculated[j], expected[j]))


def sparse_formula(recovery, logical):
    return sorted(formula_coefficients(recovery, logical), key=lambda item: BASIS2.index(item[0]))


def calculate():
    rows = []
    checks1 = table_one_checks()
    for logical in LOGICAL:
        passed = all(c['passed'] for c in checks1 if c['logical'] == logical)
        rows.append(dict(item=f'table_I.{logical}', source='p.3 Table I',
                         paper=f"{REPRESENTATIVES[logical]}, E=" +
                               ''.join(('+' if s == 1 else '-') + w
                                       for w, s in PROJECTORS[logical]).lstrip('+'),
                         calculated=('matching' if passed else 'different') +
                                    ' logical actions for the representative and E/2',
                         delta='+0' if passed else 'nonzero action mismatch',
                         tolerance=TOLERANCE, passed=passed))

    enumeration2 = basis_enumeration()
    for recovery in ('II', 'XI', 'IX'):
        for j, logical in enumerate(LOGICAL):
            expected = sparse_formula(recovery, logical)
            calculated = sorted(((pauli, basis_coefficients(recovery, pauli)[j])
                                 for pauli in BASIS2
                                 if basis_coefficients(recovery, pauli)[j]),
                                key=lambda item: BASIS2.index(item[0]))
            passed = calculated == expected
            format_sparse = lambda terms: ','.join(f'{p}:{v}' for p, v in terms)
            rows.append(dict(item=f'table_II.{recovery}.{logical}', source='p.3 Table II',
                             paper=format_sparse(expected), calculated=format_sparse(calculated),
                             delta='+0' if passed else 'nonzero coefficient mismatch',
                             tolerance=TOLERANCE, passed=passed))

    lambdas = bit_flip_lambdas()
    inner = {recovery: quasi(recovery, lambdas) for recovery in ('II', 'XI', 'IX')}
    a = pscale(padd(ONE, pmul(X, X)), Fraction(1, 2))
    b = pscale(psub(ONE, pmul(X, X)), Fraction(1, 2))
    expected_inner = {'II': (a, a, X, X), 'XI': (b, b, ZERO, ZERO),
                      'IX': (b, b, ZERO, ZERO)}
    for recovery in inner:
        assert inner[recovery] == expected_inner[recovery]

    expected_default = (ONE, ONE, X, X)
    f = pscale(psub(pscale(X, 3), pmul(pmul(X, X), X)), Fraction(1, 2))
    expected_optimized = (ONE, ONE, f, f)
    enumerations = {levels: enumeration(levels) for levels in (1, 2)}
    totals = {(levels, optimized): total_map(enumerations[levels], optimized)
              for levels in (1, 2) for optimized in (False, True)}
    vector_comparisons(rows, 'default.level1', 'p.3 Section VIII', ['1', '1', 'x', 'x'],
                       totals[1, False], expected_default)
    vector_comparisons(rows, 'optimized.level1', 'local same-syndrome ML baseline',
                       ['1', '1', 'x', 'x'], totals[1, True], expected_default)
    vector_comparisons(rows, 'default.level2', 'p.4 Section VIII', ['1', '1', 'x', 'x'],
                       totals[2, False], expected_default)
    vector_comparisons(rows, 'optimized.level2', 'p.4 Section VIII',
                       ['1', '1', '(3x-x^3)/2', '(3x-x^3)/2'],
                       totals[2, True], expected_optimized)

    outer_lambdas = {u + v: pmul(inner['II'][PAULIS.index(u)],
                                  inner['XI'][PAULIS.index(v)])
                     for u in PAULIS for v in PAULIS}
    outer = {recovery: quasi(recovery, outer_lambdas) for recovery in ('II', 'XI', 'IX')}
    w = pscale(psub(ONE, pmul(pmul(X, X), pmul(X, X))), Fraction(1, 8))
    off = pscale(pmul(X, psub(ONE, pmul(X, X))), Fraction(1, 4))
    vector_comparisons(rows, 'branch.XXXI', 'p.4 inner (0,1), top 1',
                       ['(1-x^4)/8', '(1-x^4)/8', '-x(1-x^2)/4', '-x(1-x^2)/4'],
                       outer['XI'], (w, w, pscale(off, -1), pscale(off, -1)))
    vector_comparisons(rows, 'branch.IIIX', 'p.4 adjusted recovery',
                       ['(1-x^4)/8', '(1-x^4)/8', 'x(1-x^2)/4', 'x(1-x^2)/4'],
                       outer['IX'], (w, w, off, off))
    delta = pscale(pmul(X, psub(ONE, pmul(X, X))), Fraction(1, 2))
    printed_difference = tuple(psub(u, v) for u, v in zip(outer['II'], outer['XI']))
    alternate_difference = tuple(psub(u, v) for u, v in zip(outer['IX'], outer['XI']))
    vector_comparisons(rows, 'delta.printed_II_minus_XI', 'p.4 printed Delta',
                       ['0', '0', 'x(1-x^2)/2', 'x(1-x^2)/2'],
                       printed_difference, (ZERO, ZERO, delta, delta))
    vector_comparisons(rows, 'delta.commented_IX_minus_XI', 'fern.tex commented formula',
                       ['0', '0', 'x(1-x^2)/2', 'x(1-x^2)/2'],
                       alternate_difference, (ZERO, ZERO, delta, delta))

    # Legal non-iid product channel: distinguishes the two printed/commented labels.
    probabilities = (
        tuple(Fraction(v, 8) for v in (4, 2, 1, 1)),
        (Fraction(2, 5), Fraction(1, 5), Fraction(3, 10), Fraction(1, 10)),
    )
    general = {r: quasi(r, product_lambdas(probabilities)) for r in ('II', 'XI', 'IX')}
    general_printed = tuple(psub(u, v) for u, v in zip(general['II'], general['XI']))
    general_alternate = tuple(psub(u, v) for u, v in zip(general['IX'], general['XI']))

    records_json = []
    for levels, records in enumerations.items():
        for record in records:
            records_json.append(dict(
                levels=levels, bits=''.join(map(str, record['bits'])),
                syndrome=record['syndrome'], probability=pstr(record['mass']),
                default_recovery=record['recovery'], default_logical='IX'[record['logical']],
                optimized_recovery=record['optimized_recovery'],
                optimized_logical='IX'[record['optimized_logical']]))
    passed = sum(row['passed'] for row in rows)
    counts = {}
    for group, source in (('paper', 'p.'), ('local_baseline', 'local'),
                          ('source_comment', 'fern.tex')):
        subset = [r for r in rows if r['source'].startswith(source)]
        counts[group] = dict(total=len(subset), passed=sum(r['passed'] for r in subset))
    return dict(
        paper='Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation',
        paper_version='arXiv:quant-ph/0703258v3',
        source_url='https://arxiv.org/pdf/quant-ph/0703258v3#page=3',
        source_pages='Section VIII, Tables I/II pp.3-4',
        model='diagonal Pauli transfer channel; exact Fraction polynomials; iid X flips for concatenation',
        baseline='per layer syndrome 0->II, 1->XI; ties retain default',
        metric='all signed Pauli-transfer components and every polynomial coefficient',
        tolerance=TOLERANCE, training_steps=0, sampling='none; exhaustive enumeration',
        basis_order=BASIS2, cells_total=len(rows), cells_passed=passed,
        comparisons_by_source=counts,
        table_I_reproduced=all(r['passed'] for r in rows if r['item'].startswith('table_I.')),
        table_II_reproduced=all(r['passed'] for r in rows if r['item'].startswith('table_II.')),
        total_maps_reproduced=all(r['passed'] for r in rows if r['item'].startswith(('default.', 'optimized.'))),
        delta_special_case_reproduced=all(r['passed'] for r in rows if r['item'].startswith('delta.')),
        delta_general_labels_consistent=general_printed == general_alternate,
        paper_reproduced=False,
        table_I_checks=checks1, table_II_basis_enumeration=enumeration2,
        table_II_bit_flip={r: list(map(pstr, v)) for r, v in inner.items()},
        total_maps={f'level_{levels}_' + ('optimized' if optimized else 'default'):
                    list(map(pstr, totals[levels, optimized]))
                    for levels in (1, 2) for optimized in (False, True)},
        designated_branch={r: list(map(pstr, v)) for r, v in outer.items()},
        delta=dict(printed_left='G^II-G^XI', commented_left='G^IX-G^XI',
                   printed_special=list(map(pstr, printed_difference)),
                   commented_special=list(map(pstr, alternate_difference)),
                   general_counterexample=dict(
                       probabilities=[[str(v) for v in probs] for probs in probabilities],
                       II_minus_XI=list(map(pstr, general_printed)),
                       IX_minus_XI=list(map(pstr, general_alternate)),
                       difference_of_differences=list(map(pstr, tuple(
                           psub(u, v) for u, v in zip(general_printed, general_alternate)))))),
        error_enumeration=records_json, comparisons=rows)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    fields = ['item', 'source', 'paper', 'calculated', 'delta', 'tolerance', 'passed']
    with (output.parent / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json path; comparison.csv is written beside it')
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == '__main__':
    main()
