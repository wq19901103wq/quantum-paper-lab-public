import csv
from decimal import Decimal, localcontext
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
import fern_adaptive as adaptive
import fern_unoptimized as fu
import rahn


class FernUnoptimizedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fu.calculate()
        cls.rows = {(row['table'], row['code']): row
                    for row in cls.result['comparisons']}

    def test_channel_axes_reuse_full_pauli_models(self):
        for table, p in (('III', 0.045), ('IV', 0.071)):
            probabilities = adaptive.channel_probs(table, p)
            _, px, py, pz = probabilities
            expected = (1 - 2 * (py + pz), 1 - 2 * (px + pz),
                        1 - 2 * (px + py))
            self.assertEqual(fu.physical_axes(table, p), expected)
        q = Decimal('0.86')
        self.assertEqual(fu.physical_axes('III', Decimal('0.035')), (q, q, q))
        self.assertEqual(fu.physical_axes('IV', Decimal('0.07')),
                         (q, q * q, q))
        # Table IV is not the symmetric depolarizing path.
        state = fu.channel_map('five', fu.physical_axes('IV', Decimal('0.07')))
        self.assertGreater(max(state) - min(state), Decimal('0.02'))

    def test_rahn_polynomials_and_full_maps(self):
        x, y, z = 0.81, 0.73, 0.79
        self.assertAlmostEqual(fu.steane_s(x), rahn.steane_s(x), places=15)
        self.assertAlmostEqual(
            fu.steane_t(x, y, z),
            (7*y**3 + 9*y**7 - 21*(x**4 + z**4)*y**3
             + 42*x**2*y*z**2) / 16,
            places=15,
        )
        self.assertAlmostEqual(
            fu.five_u(x, y, z),
            5*x*(y**2 + z**2)/4 - 5*x*y**2*z**2/4 - x**5/4,
            places=15,
        )
        self.assertAlmostEqual(fu.five_u(x, x, x), rahn.five_qubit_u(x), places=15)
        self.assertEqual(fu.channel_map('steane', (x, y, z)),
                         (fu.steane_s(x), fu.steane_t(x, y, z), fu.steane_s(z)))
        self.assertEqual(fu.channel_map('five', (x, y, z)),
                         (fu.five_u(x, y, z), fu.five_u(y, z, x), fu.five_u(z, x, y)))
        with self.assertRaises(ValueError):
            fu.channel_map('shor', (x, y, z))

    def test_four_cells_and_unrelaxed_tolerance(self):
        self.assertEqual(self.result['cells_total'], 4)
        self.assertEqual(self.result['cells_passed'], 3)
        self.assertFalse(self.result['table_scope_reproduced'])
        self.assertFalse(self.result['paper_reproduced'])
        self.assertEqual(self.result['training_steps'], 0)
        self.assertEqual(self.result['decimal_precision'], 80)
        expected = [
            ('III', 'five', 4.58758548, 4.587585476806849, True),
            ('III', 'steane', 3.22981197, 3.2298119666510514, True),
            ('IV', 'five', 7.14780025, 7.14780026554392, False),
            ('IV', 'steane', 6.45962393, 6.459623933302103, True),
        ]
        for row, (table, code, paper, calculated, passed) in zip(
                self.result['comparisons'], expected):
            self.assertEqual((row['table'], row['code']), (table, code))
            self.assertEqual(row['paper'], paper)
            self.assertEqual(row['calculated'], calculated)
            self.assertEqual(row['tolerance'], 5e-9)
            self.assertAlmostEqual(row['delta'], calculated - paper, places=15)
            self.assertEqual(row['passed'], passed)
            self.assertEqual(row['passed'], abs(row['delta']) <= 5e-9)
        failed = [(r['table'], r['code']) for r in self.result['comparisons']
                  if not r['passed']]
        self.assertEqual(failed, [('IV', 'five')])
        self.assertTrue(self.rows['IV', 'five']['calculated_decimal'].startswith(
            '7.147800265543920589'))

    def test_both_sides_iteration_and_root_precision(self):
        for key, row in self.rows.items():
            with self.subTest(cell=key):
                self.assertLess(row['bracket_width_p'], 1e-30)
                self.assertEqual(row['bisection_steps'], 100)
                self.assertEqual(row['iteration_limit'], 256)
                self.assertEqual(row['below']['state'], [1.0, 1.0, 1.0])
                self.assertEqual(row['above']['state'], [0.0, 0.0, 0.0])
                self.assertLessEqual(row['below']['identity_error'], 1e-12)
                self.assertLessEqual(row['above']['zero_error'], 1e-12)
                self.assertLessEqual(row['below']['steps'], 256)
                self.assertLessEqual(row['above']['steps'], 256)
                check = row['rahn_cross_check']
                self.assertLess(check['fixed_point_residual'], 1e-12)
                self.assertLess(check['critical_trajectory_min_axis_distance'], 1e-12)
        for key in (('III', 'five'), ('III', 'steane'), ('IV', 'steane')):
            self.assertLess(self.rows[key]['rahn_cross_check']['direct_p_abs_difference'], 1e-15)

    def test_five_table_iv_is_a_basin_boundary_not_an_initial_fixed_point(self):
        row = self.rows['IV', 'five']
        self.assertGreater(row['initial_fixed_point_residual'], 0.065)
        self.assertIsNone(row['rahn_cross_check']['direct_p'])
        root = Decimal(row['calculated_decimal']) / 100
        below, _ = fu.iterate('five', 'IV', root - Decimal('1e-9'))
        above, _ = fu.iterate('five', 'IV', root + Decimal('1e-9'))
        self.assertEqual(below, (Decimal(1),) * 3)
        self.assertEqual(above, (Decimal(0),) * 3)
        rahn_root = rahn.interior_fixed_point(rahn.five_qubit_u)
        self.assertAlmostEqual(rahn_root, math.sqrt(2 / 3), places=15)
        # Treating this channel as depolarizing would give a different answer.
        wrong_depolarizing = (1 - rahn_root) / 2 * 100
        self.assertGreater(abs(wrong_depolarizing - row['calculated']), 1.0)

    def test_cli_writes_reproducible_json_and_signed_csv(self):
        with tempfile.TemporaryDirectory(prefix='fern-unoptimized-test-') as directory:
            output = Path(directory) / 'nested' / 'metrics.json'
            completed = subprocess.run(
                [sys.executable, '-B', str(SCRIPTS / 'fern_unoptimized.py'),
                 '--output', str(output)],
                cwd=QEC, check=False, capture_output=True, text=True, timeout=180)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            text = output.read_text(encoding='utf-8')
            payload = json.loads(text)
            self.assertNotIn(str(output.parent), text)
            self.assertEqual(payload['comparisons'], self.result['comparisons'])
            with (output.parent / 'comparison.csv').open(encoding='utf-8', newline='') as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, fu.CSV_FIELDS)
                rows = list(reader)
            self.assertEqual(len(rows), 4)
            for csv_row, metric_row in zip(rows, payload['comparisons']):
                self.assertEqual(float(csv_row['calculated']), metric_row['calculated'])
                delta = float(csv_row['delta'])
                self.assertTrue(csv_row['delta'].startswith(('+', '-')))
                self.assertAlmostEqual(delta, float(csv_row['calculated'])
                                       - float(csv_row['paper']), delta=1e-20)
                self.assertEqual(csv_row['passed'], str(metric_row['passed']))
            self.assertEqual([row['passed'] for row in rows],
                             ['True', 'True', 'False', 'True'])

    def test_five_table_iv_printed_interval(self):
        # The upper rounding endpoint still converges to the identity.
        with localcontext() as ctx:
            ctx.prec = 80
            for pct in ('7.147800245', '7.14780025', '7.147800255', '7.14780026554390'):
                state, _ = fu.iterate('five', 'IV', Decimal(pct)/100)
                self.assertLess(max(abs(1-v) for v in state), Decimal('1e-30'))
            state, _ = fu.iterate('five', 'IV', Decimal('7.14780026554394')/100)
            self.assertLess(max(abs(v) for v in state), Decimal('1e-30'))

    def test_input_validation(self):
        for table, p in (('III', -0.01), ('III', 0.34), ('IV', 0.51)):
            with self.assertRaises(ValueError):
                fu.physical_axes(table, p)
        with self.assertRaises(ValueError):
            fu.physical_axes('V', 0.1)


if __name__ == '__main__':
    unittest.main()
