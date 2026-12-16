import csv
import itertools
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import fern_adaptive as fa


def error_state(code, errors):
    state = 0
    for pos, error in enumerate(errors):
        x, z = fa.increments(code)[pos]
        if error == 1:
            state ^= x
        elif error == 2:
            state ^= x ^ z
        elif error == 3:
            state ^= z
    return state


class FernAdaptiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fa.calculate()

    def test_code_structure_and_minimum_distance(self):
        self.assertEqual(len(fa.permutations('five')), 5)
        self.assertEqual(len(fa.permutations('steane')), 168)
        for code in fa.CODE_NAMES:
            n = len(fa.increments(code))
            groups = fa.enumerate_joint(code, (1, 1, 1, 1))
            self.assertEqual(len(groups), 2 ** (n - 1))
            self.assertEqual(groups[0][0], 2 ** (n - 1))  # stabilizer size
            self.assertTrue(all(sum(row) == 2 ** (n + 1) for row in groups))
            logical_weights = []
            for errors in itertools.product(range(4), repeat=n):
                state = error_state(code, errors)
                if state >> 2 == 0 and state & 3:
                    logical_weights.append(sum(error != 0 for error in errors))
            self.assertEqual(min(logical_weights), 3)
            # The logical labels are total physical X and Z parities.
            for pos, (x, z) in enumerate(fa.increments(code)):
                self.assertEqual(x & 3, 1)
                self.assertEqual(z & 3, 2)

    def test_expected_posterior_classes_and_orbits(self):
        expected = {('five', 'III'): (2, 8), ('five', 'IV'): (4, 208),
                    ('steane', 'III'): (5, 930), ('steane', 'IV'): (4, 264)}
        for key, (class_count, orbit_count) in expected.items():
            syndrome_class, _, orbits = fa.layout(*key)
            self.assertEqual(max(syndrome_class) + 1, class_count)
            self.assertEqual(len(orbits), orbit_count)
            self.assertEqual(sum(size for _, size in orbits),
                             class_count ** len(fa.increments(key[0])))

    def test_normalization_and_level_one_against_direct_enumeration(self):
        for code in fa.CODE_NAMES:
            for table, p in (('III', 0.063), ('IV', 0.11)):
                groups = fa.enumerate_joint(code, fa.channel_probs(table, p))
                self.assertAlmostEqual(math.fsum(map(math.fsum, groups)), 1.0, places=13)
                posteriors = fa.class_posteriors(code, table, p)
                self.assertAlmostEqual(math.fsum(w for w, _ in posteriors), 1.0, places=13)
                for weight, row in posteriors:
                    self.assertGreaterEqual(weight, 0.0)
                    if weight:
                        self.assertAlmostEqual(math.fsum(row), 1.0, places=13)
                direct = math.fsum(
                    math.fsum(row) * fa.shannon([v / math.fsum(row) for v in row])
                    for row in groups if math.fsum(row) > 0.0)
                self.assertAlmostEqual(fa.entropy(code, table, 1, p), direct, places=13)
                _, _, orbits = fa.layout(code, table)
                orbit_mass = math.fsum(
                    size * math.prod(posteriors[index][0] for index in item)
                    for item, size in orbits)
                self.assertAlmostEqual(orbit_mass, 1.0, places=12)

    def test_orbit_summation_matches_all_ordered_five_qubit_combinations(self):
        for table, p in (('III', 0.063), ('IV', 0.11)):
            posteriors = fa.class_posteriors('five', table, p)
            direct = math.fsum(
                math.prod(posteriors[index][0] for index in item)
                * fa.outer_orbit_entropy('five', posteriors, item)
                for item in itertools.product(range(len(posteriors)), repeat=5))
            self.assertAlmostEqual(fa.entropy('five', table, 2, p), direct, places=13)

    def test_all_levels_roots_and_precision(self):
        self.assertEqual(self.result['cells_total'], 12)
        self.assertEqual(self.result['cells_passed'], 10)
        self.assertFalse(self.result['paper_reproduced'])
        self.assertEqual(self.result['training_steps'], 0)
        for row in self.result['comparisons']:
            self.assertLess(abs(row['residual']), 1e-10)
            self.assertEqual(row['passed'], abs(row['delta']) <= 5e-9)
            p = row['calculated'] / 100.0
            self.assertAlmostEqual(fa.entropy(row['code'], row['table'], row['level'], p),
                                   1.0, delta=1e-10)
        failed = [(r['table'], r['code'], r['level'])
                  for r in self.result['comparisons'] if not r['passed']]
        self.assertEqual(failed, [('III', 'five', 0), ('III', 'steane', 0)])
        for row in self.result['comparisons']:
            if row['table'] == 'III' and row['level'] == 0:
                self.assertAlmostEqual(row['calculated'], 6.309654163841061, places=10)

    def test_level_two_retains_inner_syndrome_information(self):
        # Averaging inner posteriors before outer decoding is a different calculation.
        code, table, p = 'steane', 'III', 0.062671458
        posteriors = fa.class_posteriors(code, table, p)
        self.assertGreater(len(posteriors), 1)
        averaged = [(1.0, tuple(math.fsum(w * q[j] for w, q in posteriors)
                                for j in range(4)))]
        incorrect = fa.outer_orbit_entropy(code, averaged, (0,) * 7)
        self.assertNotAlmostEqual(fa.entropy(code, table, 2, p), incorrect, places=6)

    def test_cli_metrics_and_signed_comparison(self):
        with tempfile.TemporaryDirectory(prefix='fern-adaptive-test-') as directory:
            output = Path(directory) / 'nested' / 'metrics.json'
            subprocess.run([sys.executable, '-B', str(SCRIPTS / 'fern_adaptive.py'),
                            '--output', str(output)], check=True,
                           capture_output=True, text=True, timeout=180)
            result = json.loads(output.read_text())
            self.assertEqual(result['cells_total'], 12)
            self.assertEqual(result['cells_passed'], 10)
            self.assertNotIn(str(output.parent), output.read_text())
            with (output.parent / 'comparison.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 12)
            self.assertEqual(list(rows[0]), ['table', 'code', 'level', 'condition',
                                             'paper', 'calculated', 'delta',
                                             'tolerance', 'passed'])
            for row in rows:
                delta = float(row['calculated']) - float(row['paper'])
                self.assertAlmostEqual(float(row['delta']), delta, places=12)
                self.assertTrue(row['delta'].startswith(('+', '-')))
                self.assertEqual(row['passed'], str(abs(delta) <= 5e-9))

    def test_outer_pauli_order_with_distinct_channels(self):
        # Independent enumeration, deliberately breaking qubit permutation symmetry.
        probs = [(0.65, 0.02, 0.12, 0.21), (0.87, 0.08, 0.04, 0.01),
                 (0.79, 0.11, 0.02, 0.08), (0.90, 0.08, 0.01, 0.01),
                 (0.51, 0.14, 0.14, 0.21)]
        joint = [0.] * 64
        for errors in itertools.product(range(4), repeat=5):
            joint[error_state('five', errors)] += math.prod(p[i] for p,i in zip(probs,errors))
        outer = fa.outer_orbit_entropy('five', [(1., p) for p in probs], tuple(range(5)))
        self.assertAlmostEqual(outer, fa.row_entropy(joint), places=13)

    def test_input_validation(self):
        for p in (-0.01, 0.34, 0.51):
            with self.assertRaises(ValueError):
                fa.channel_probs('III', p)
        with self.assertRaises(ValueError):
            fa.entropy('five', 'III', 3, 0.1)


if __name__ == '__main__':
    unittest.main()
