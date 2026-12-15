"""Checks for the local Boozer Sec. V dark-state calculation.

Run from control:
python3 -B -m unittest discover -s tests -p test_boozer_dark.py
"""
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import boozer_dark as bd


class BoozerDarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = bd.compute()

    def test_cg_and_nullspace_primitives(self):
        self.assertAlmostEqual(bd._cg(1, 1, 1, -1, 1, 0), 1 / math.sqrt(2), places=12)
        self.assertAlmostEqual(bd._cg(1, 0, 1, 1, 1, 1), -1 / math.sqrt(2), places=12)
        self.assertEqual(bd._cg(3, 0, 1, 0, 3, 1), 0.0)
        self.assertLess(bd._cg_orthogonality_error(), 1e-13)
        basis, rank = bd._nullspace([[1, 1], [1, 1]])
        self.assertEqual((len(basis), rank), (1, 1))
        self.assertAlmostEqual(abs(basis[0][0]), 1 / math.sqrt(2), places=12)
        u = bd._expm([[-1j * math.pi / 2]])
        self.assertAlmostEqual(abs(u[0][0] + 1j), 0.0, places=12)

    def test_metrics_physical_checks(self):
        c = self.metrics['checks']
        self.assertLess(c['cg_orthogonality_error'], 1e-12)
        self.assertEqual(c['selection_rule_violations'], 0)
        self.assertLess(c['fy_hermiticity_error'], 1e-12)
        self.assertLess(c['uy_unitarity_error'], 1e-12)
        self.assertTrue(c['vacuum_compatible'])
        self.assertEqual(c['vacuum_lowering_norm'], 0.0)
        self.assertEqual(c['cavity_cg_3to4_rank'], 7)
        self.assertEqual(c['cavity_cg_3to4_nullity'], 2)
        json.dumps(self.metrics, allow_nan=False)

    def test_dark_states_and_precession(self):
        zero, quarter = self.metrics['angles']
        self.assertEqual(zero['theta_deg'], 0.0)
        self.assertEqual(zero['same_f_global_nullity_32'], 4)
        self.assertEqual(zero['literal_eq16']['global_nullity_32'], 18)
        self.assertEqual(zero['literal_eq16']['operator_nullity'], 2)
        self.assertEqual(quarter['same_f_global_nullity_32'], 4)
        self.assertEqual(quarter['literal_eq16']['global_nullity_32'], 18)
        for F, rank in (('3', 6), ('4', 8)):
            a = zero['same_f'][F]
            self.assertEqual(a['operator_rank'], rank)
            self.assertEqual(a['ground_kernel_dim'], 1)
            self.assertEqual(a['drive_kernel_dim'], 2)
            self.assertLess(a['dark_residual'], 1e-10)
            self.assertTrue(a['permanent_dark'])
            self.assertLess(a['max_bright'], 1e-10)
            self.assertLess(a['fy_dark_norm'], 1e-10)
            b = quarter['same_f'][F]
            self.assertFalse(b['permanent_dark'])
            self.assertLess(b['dark_residual'], 1e-10)
            self.assertGreater(b['max_bright'], 1e-2)
            self.assertAlmostEqual(b['max_bright'], 1 / (2 * math.sqrt(2)), places=10)
            self.assertLess(b['phi0_bright'], 1e-10)
            self.assertLess(b['phi_pi_bright'], 1e-10)
            self.assertGreater(b['fy_dark_norm'], 1.0)
            self.assertAlmostEqual(sum(b['dark_probabilities'].values()), 1.0, places=12)

    def test_rows_and_disclaimer_metadata(self):
        self.assertEqual(len(self.rows), 2 * 2 * 73)
        # A spin projection initially zero along the pump has transverse
        # second moment F(F+1)/2. The normalized pump at pi/2 has norm 1/2.
        for _, theta, _, phi, _, bright in self.rows:
            expected = 0. if theta == 0 else abs(math.sin(phi))/(2*math.sqrt(2))
            self.assertAlmostEqual(bright, expected, places=10)
        self.assertEqual(len(self.metrics['model']['theta_rad']), 2)
        self.assertEqual(self.metrics['model']['states_per_F'], {'3': 7, '4': 9})
        self.assertNotIn('elapsed', json.dumps(self.metrics))


if __name__ == '__main__':
    unittest.main()
