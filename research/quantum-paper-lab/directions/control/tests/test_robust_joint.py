"""Synthetic-feature and real-archive tests for the Fig.16 joint analysis."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import robust_joint as joint


class JointPropagationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_analytic_and_transfer_identity(self):
        self.assertAlmostEqual(joint.maximum_transfer(joint.propagate([.25, 0], 0)), 1)
        self.assertEqual(joint.maximum_transfer(joint.propagate([0, 0], 0)), 0)
        for f in (-22, 0, 49):
            u = joint.propagate([.1, .7, .3, -.5], f)
            c0, cz = joint.coefficients([.1, .7, .3, -.5], f)
            self.assertLess(abs(joint.maximum_transfer(u) -
                                joint.transfer_from_components(c0, cz)), 1e-12)

    def test_interval_corners(self):
        # No tolerance -> point interval reproduces 4s(1-s) from the components.
        lo, hi = joint.inferred_interval(.7071, 0., 0.)
        self.assertAlmostEqual(lo, 4 * .5 * .5, places=6)
        self.assertAlmostEqual(hi, 4 * .5 * .5, places=6)
        # A box that brackets s=1/2: lo~0.393, hi~0.620 -> concave max is exactly 1.
        self.assertTrue(joint.inferred_interval(.7071, 0., .08)[1] == 1.)
        # A box entirely below s=1/2: upper end is f(hi), hi=(.5+.08)^2+.08^2 ~ 0.3428.
        lo, hi = joint.inferred_interval(0., .5, .08)
        self.assertAlmostEqual(hi, 4 * .3428 * (1 - .3428), places=4)
        self.assertLess(hi, 1.)
        with self.assertRaises(ValueError):
            joint.inferred_interval(1., 1., 0.)  # lo>hi box under SU(2)

    def test_bad_parameters(self):
        for params in ([], [1], [float('nan'), 0]):
            with self.assertRaises(ValueError):
                joint.propagate(params, 0)
        with self.assertRaises(ValueError):
            joint.propagate([.1, .2], float('nan'))


class JointRealDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_real_archive_and_determinism(self):
        output = self.root / 'out/metrics.json'
        m = joint.calculate(output)
        before = output.read_bytes()
        csv_before = (output.parent / 'comparison.csv').read_bytes()
        joint.calculate(output)
        self.assertEqual(before, output.read_bytes())
        self.assertEqual(csv_before, (output.parent / 'comparison.csv').read_bytes())
        self.assertFalse(m['paper_reproduced'])
        self.assertEqual(m['pulse_independent_interval']['3']['internal_compatible'], 41)
        self.assertEqual(m['pulse_independent_interval']['4']['internal_compatible'], 42)
        self.assertEqual(m['pulse_independent_interval']['5']['internal_compatible'], 50)
        self.assertEqual(m['per_scheme']['3']['readable'], 41)
        self.assertEqual(m['per_scheme']['4']['readable'], 42)
        self.assertEqual(m['per_scheme']['5']['readable'], 50)
        self.assertLess(m['verification']['archive_figure16_max_abs_diff'], 1e-9)
        self.assertLess(m['verification']['transfer_identity_max_abs_diff'], 1e-9)
        self.assertLess(m['verification']['training_loss_max_abs_diff'], 1e-9)

    def test_training_loss_matches_saved(self):
        for n in ('3', '4', '5'):
            for seed in (17, 29, 43):
                saved = json.loads((joint.DEFAULT_COMPOSITE /
                                    f'search-n{n}-seed{seed}.json').read_text())
                self.assertAlmostEqual(joint.training_loss(saved['parameters']),
                                       saved['training_loss'], places=12)

    def test_zero_frequency_matches_archive_csv(self):
        output = self.root / 'out/metrics.json'
        m = joint.calculate(output)
        with (output.parent / 'comparison.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        for n, seed in (('3', 17), ('4', 17), ('5', 29)):
            row = next(r for r in rows
                       if r['scheme'] == n and r['seed'] == str(seed) and r['MHz'] == '0')
            saved = json.loads((joint.DEFAULT_COMPOSITE /
                                f'search-n{n}-seed{seed}.json').read_text())
            c0, cz = joint.coefficients(saved['parameters'], 0)
            self.assertAlmostEqual(float(row['c0_local']), c0, places=12)
            self.assertAlmostEqual(float(row['cz_local']), cz, places=12)
        self.assertEqual(m['per_scheme']['3']['selected_seed'], 17)

    def test_missing_reference_error(self):
        result = subprocess.run(
            [sys.executable, '-B', str(Path(joint.__file__)), '--output',
             str(self.root / 'unused/metrics.json'), '--upper',
             str(self.root / 'absent.csv')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / 'unused').exists())


if __name__ == '__main__':
    unittest.main()