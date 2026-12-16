import csv
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import fern_recovery as fr


def evaluate(polynomial, x):
    return sum((coefficient * x ** power for power, coefficient in enumerate(polynomial)),
               Fraction(0))


class FernRecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fr.calculate()

    def test_table_one_projection_matrices_and_representatives(self):
        matrices = {
            'I': {(0, 0): (1, 0), (3, 3): (1, 0)},
            'X': {(3, 0): (1, 0), (0, 3): (1, 0)},
            'Y': {(3, 0): (0, 1), (0, 3): (0, -1)},
            'Z': {(0, 0): (1, 0), (3, 3): (-1, 0)},
        }
        for logical, matrix in matrices.items():
            for column in range(4):
                expected = {row: phase for (row, col), phase in matrix.items()
                            if col == column}
                self.assertEqual(fr.summed_action(fr.PROJECTORS[logical], column), expected)
                if column in (0, 3):
                    self.assertEqual(
                        fr.summed_action(((fr.REPRESENTATIVES[logical], 2),), column),
                        expected)
        self.assertEqual(len(self.result['table_I_checks']), 24)
        self.assertTrue(all(c['passed'] for c in self.result['table_I_checks']))

    def test_table_two_all_192_ordered_basis_coefficients(self):
        printed = {
            'II': (('II', 'ZZ'), ('XX', 'YY'), ('XY', 'YX'), ('IZ', 'ZI')),
            'XI': (('II', 'ZZ'), ('XX', 'YY'), ('XY', 'YX'), ('IZ', 'ZI')),
            'IX': (('II', 'ZZ'), ('XX', 'YY'), ('YX', 'XY'), ('ZI', 'IZ')),
        }
        for recovery in ('II', 'XI', 'IX'):
            for j, words in enumerate(printed[recovery]):
                signs = (Fraction(1, 2), Fraction(-1, 2) if recovery != 'II'
                         else Fraction(1, 2))
                expected = dict(zip(words, signs))
                for pauli in fr.BASIS2:
                    self.assertEqual(fr.basis_coefficients(recovery, pauli)[j],
                                     expected.get(pauli, Fraction(0)),
                                     (recovery, pauli, fr.LOGICAL[j]))
        self.assertEqual(len(self.result['table_II_basis_enumeration']), 48)
        self.assertTrue(self.result['table_II_reproduced'])

    def test_table_two_bit_flip_values_do_not_hide_recovery_difference(self):
        lambdas = fr.bit_flip_lambdas()
        rows = {r: fr.quasi(r, lambdas) for r in ('II', 'XI', 'IX')}
        a = fr.poly(Fraction(1, 2), 0, Fraction(1, 2))
        b = fr.poly(Fraction(1, 2), 0, Fraction(-1, 2))
        self.assertEqual(rows['II'], (a, a, fr.X, fr.X))
        self.assertEqual(rows['XI'], (b, b, fr.ZERO, fr.ZERO))
        self.assertEqual(rows['IX'], rows['XI'])
        self.assertNotEqual(fr.basis_coefficients('XI', 'YX'),
                            fr.basis_coefficients('IX', 'YX'))
        self.assertNotEqual(fr.basis_coefficients('XI', 'IZ'),
                            fr.basis_coefficients('IX', 'IZ'))

    def test_all_error_strings_and_total_polynomial_coefficients(self):
        one = fr.enumeration(1)
        two = fr.enumeration(2)
        self.assertEqual(len(one), 4)
        self.assertEqual(len(two), 16)
        self.assertEqual({r['bits'] for r in two}, set(itertools.product((0, 1), repeat=4)))
        for records in (one, two):
            groups = {}
            for record in records:
                groups.setdefault(record['syndrome'], []).append(record)
            self.assertTrue(all(len(group) == 2 for group in groups.values()))
        default = (fr.ONE, fr.ONE, fr.X, fr.X)
        f = fr.poly(0, Fraction(3, 2), 0, Fraction(-1, 2))
        self.assertEqual(fr.total_map(one), default)
        self.assertEqual(fr.total_map(one, True), default)
        self.assertEqual(fr.total_map(two), default)
        self.assertEqual(fr.total_map(two, True), (fr.ONE, fr.ONE, f, f))
        self.assertEqual(self.result['total_maps']['level_2_optimized'],
                         ['1', '1', '(3x-x^3)/2', '(3x-x^3)/2'])

    def test_optimized_recovery_maximizes_each_posterior_at_independent_nodes(self):
        for levels in (1, 2):
            records = fr.enumeration(levels)
            groups = {}
            for record in records:
                groups.setdefault(record['syndrome'], []).append(record)
            for group in groups.values():
                for x in (Fraction(1, 5), Fraction(1, 2), Fraction(4, 5)):
                    masses = {0: Fraction(0), 1: Fraction(0)}
                    for record in group:
                        masses[record['optimized_logical']] += evaluate(record['mass'], x)
                    self.assertGreaterEqual(masses[0], masses[1])
                if len({sum(r['bits']) for r in group}) == 1:
                    for record in group:
                        self.assertEqual(record['optimized_recovery'], record['recovery'])

    def test_designated_recovery_labels_and_branch(self):
        group = [r for r in fr.enumeration(2) if r['syndrome'] == (0, 1, 1)]
        self.assertEqual({r['bits'] for r in group}, {(0, 0, 0, 1), (1, 1, 1, 0)})
        self.assertTrue(all(r['recovery'] == 'XXXI' for r in group))
        self.assertTrue(all(r['optimized_recovery'] == 'IIIX' for r in group))
        inner = {r: fr.quasi(r, fr.bit_flip_lambdas()) for r in ('II', 'XI', 'IX')}
        outer_lambdas = {a + b: fr.pmul(inner['II'][fr.PAULIS.index(a)],
                                        inner['XI'][fr.PAULIS.index(b)])
                         for a in fr.PAULIS for b in fr.PAULIS}
        xi = fr.quasi('XI', outer_lambdas)
        ix = fr.quasi('IX', outer_lambdas)
        self.assertEqual(fr.total_map(group), xi)
        self.assertEqual(fr.total_map(group, True), ix)
        denominator = fr.padd(fr.ONE, fr.pmul(fr.X, fr.X))
        for row, sign in ((xi, -1), (ix, 1)):
            self.assertEqual(row[0], row[1])
            for j in (2, 3):
                self.assertEqual(fr.pmul(row[j], denominator),
                                 fr.pscale(fr.pmul(row[0], fr.X), 2 * sign))

    def test_delta_special_case_and_legal_general_counterexample(self):
        delta = self.result['delta']
        expected = ['0', '0', '(x-x^3)/2', '(x-x^3)/2']
        self.assertEqual(delta['printed_special'], expected)
        self.assertEqual(delta['commented_special'], expected)
        self.assertEqual(delta['printed_left'], 'G^II-G^XI')
        self.assertEqual(delta['commented_left'], 'G^IX-G^XI')
        general = delta['general_counterexample']
        self.assertEqual(general['II_minus_XI'], ['0', '1/10', '1/20', '1/4'])
        self.assertEqual(general['IX_minus_XI'], ['0', '0', '-3/20', '1/4'])
        self.assertEqual(general['difference_of_differences'], ['0', '1/10', '1/5', '0'])
        self.assertFalse(self.result['delta_general_labels_consistent'])
        for probabilities in general['probabilities']:
            values = list(map(Fraction, probabilities))
            self.assertEqual(sum(values), 1)
            self.assertTrue(all(0 <= p <= 1 for p in values))

    def test_physical_corrections_on_all_strings(self):
        for levels in (1, 2):
            changed = set()
            for r in fr.enumeration(levels):
                for prefix in ('', 'optimized_'):
                    corrected = [e ^ (p == 'X')
                                 for e, p in zip(r['bits'], r[prefix + 'recovery'])]
                    self.assertEqual(corrected, [r[prefix + 'logical']] * len(corrected))
                if r['recovery'] != r['optimized_recovery']:
                    changed.add(r['syndrome'])
            self.assertEqual(changed, set() if levels == 1 else {(0, 1, 1)})

    def test_astra_identity_counterexample_and_special_case(self):
        identity = {word: fr.ONE for word in fr.BASIS2}
        self.assertEqual(fr.quasi('II', identity), (fr.ONE,) * 4)
        for r in ('XI', 'IX'):
            self.assertEqual(fr.quasi(r, identity), (fr.ZERO,) * 4)
        v = fr.total_map(fr.enumeration(2), True)
        for x in (Fraction(1, 2), Fraction(1)):
            self.assertEqual(evaluate(v[2], x), Fraction(11, 16) if x < 1 else 1)

    def test_every_comparison_is_exact_and_scope_is_not_whole_paper(self):
        for source, n in [('paper', 40), ('source_comment', 4), ('local_baseline', 4)]:
            self.assertEqual(self.result['comparisons_by_source'][source],
                             dict(total=n, passed=n))
        self.assertEqual(self.result['cells_total'], 48)
        self.assertEqual(self.result['cells_passed'], 48)
        self.assertEqual(self.result['tolerance'], 0)
        self.assertTrue(all(r['passed'] and r['delta'] == '+0'
                            for r in self.result['comparisons']))
        self.assertTrue(self.result['table_I_reproduced'])
        self.assertTrue(self.result['table_II_reproduced'])
        self.assertTrue(self.result['total_maps_reproduced'])
        self.assertTrue(self.result['delta_special_case_reproduced'])
        self.assertFalse(self.result['paper_reproduced'])

    def test_nonzero_difference_would_be_retained_as_failure(self):
        row = fr.comparison('deliberate mismatch', 'test', '0', fr.X, fr.ZERO)
        self.assertFalse(row['passed'])
        self.assertEqual(row['delta'], '+x')
        self.assertEqual(row['tolerance'], 0)

    def test_cli_json_csv_and_nested_output(self):
        with tempfile.TemporaryDirectory(prefix='fern-recovery-test-') as directory:
            output = Path(directory) / 'nested' / 'metrics.json'
            subprocess.run([sys.executable, '-B', str(SCRIPTS / 'fern_recovery.py'),
                            '--output', str(output)], check=True,
                           capture_output=True, text=True, timeout=60)
            result = json.loads(output.read_text())
            self.assertEqual(result['cells_passed'], 48)
            self.assertEqual(result['cells_total'], 48)
            self.assertFalse(result['paper_reproduced'])
            self.assertNotIn(str(output.parent), output.read_text())
            with (output.parent / 'comparison.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 48)
            self.assertEqual(list(rows[0]), ['item', 'source', 'paper', 'calculated',
                                             'delta', 'tolerance', 'passed'])
            self.assertEqual([r['item'] for r in rows],
                             [r['item'] for r in result['comparisons']])
            self.assertTrue(all(r['delta'] == '+0' and r['passed'] == 'True'
                                and r['tolerance'] == '0' for r in rows))


if __name__ == '__main__':
    unittest.main()
