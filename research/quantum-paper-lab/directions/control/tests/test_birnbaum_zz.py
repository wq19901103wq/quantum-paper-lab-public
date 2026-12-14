"""Offline standard-library tests; physical checks require the optional solver stack."""
import importlib.util
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import birnbaum_zz as zz


class ReferenceTests(unittest.TestCase):
    def test_filter_calibration_and_seams(self):
        paths = []
        for count in (165, 166, 177, 209, 13):
            # Repeated points intentionally retained, and threshold tested per vertex.
            d = ' '.join('M 668.631562 3131.626909' if i % 2 else
                         'L 668.631562 2630.932551' for i in range(count))
            paths.append('<path stroke="rgb(0%, 0%, 0%)" stroke-width="4.17899" d="'+d+'"/>')
        paths += ['<path stroke="rgb(0%, 0%, 0%)" stroke-width="4.17899" d="M 1 2 L 3 4"/>',
                  '<path stroke="rgb(100%, 0%, 0%)" stroke-width="4.17899" d="M 1 2"/>']
        svg = '<svg xmlns="http://www.w3.org/2000/svg">'+''.join(paths)+'</svg>'
        with patch.object(zz, 'validate_groups') as validate:
            groups = zz.extract_svg(svg)
        validate.assert_called_once_with(groups)
        self.assertEqual(sum(map(len, groups)), 730)
        self.assertTrue(all(point == (0., 0.) for g in groups for point in g))
        with self.assertRaises(ValueError):
            zz.extract_svg(svg.replace('4.17899', '4.0'))

    def test_reference_contract(self):
        # 382+341 unique points sharing 163 x coordinates => 560 total.
        g = [(float(i), 0.) for i in range(382)]
        t = [(float(i), 1.) for i in range(219, 560)]
        groups = [g+g[:4], t+t[:3]]
        zz.validate_groups(groups)
        with self.assertRaises(ValueError):
            zz.validate_groups([g, t])
        groups[0][0] = (math.nan, 0.)
        with self.assertRaises(ValueError):
            zz.validate_groups(groups)

    def test_output_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'reference.csv'
            zz.write_csv(path, [dict(quantity='T', index=0, x=0., paper=1.)])
            self.assertNotIn(b'\r', path.read_bytes())
            self.assertTrue(path.read_bytes().endswith(b'\n'))
            with self.assertRaises(ValueError):
                zz.write_csv(path, [dict(x=math.nan)])

    def test_fingerprint(self):
        self.assertEqual(zz.SHA256, '10c3d35eee45fb9ef037112da97ae66b5eb50cda0b9eb6a358a1c3dda1410d55')


@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ('qutip', 'numpy', 'scipy')),
                     'requires QuTiP, NumPy and SciPy')
class SolverTests(unittest.TestCase):
    def test_small_cutoff_full_space(self):
        from birnbaum_blockade import operators, stationary, valid
        ops = operators(2)
        for mode in ('y', 'z'):
            reduced = stationary(ops, .37, 50., 1., 1., drive_mode=mode)
            full = stationary(ops, .37, 50., 1., 1., drive_mode=mode, full_space=True)
            self.assertTrue(valid(reduced))
            self.assertTrue(valid(full))
            for key in ('n_z', 'factorial2', 'g2', 'transmission'):
                self.assertTrue(math.isclose(reduced[key], full[key], rel_tol=1e-7), key)
        self.assertEqual(stationary(ops, .37, 50., 1., 1.),
                         stationary(ops, .37, 50., 1., 1., drive_mode='y'))

    def test_z_parity_hamiltonian_and_jumps(self):
        import numpy as np
        from birnbaum_blockade import operators
        n, m, e, z, y, v, a, b, ds = operators(2)
        parity = (m+y) % 2
        for op, flip in [(v, 0), (a, 0), (b, 1), (ds[0], 1), (ds[1], 0), (ds[2], 1)]:
            i, j = np.where(abs(op.full()) > 1e-14)
            self.assertTrue(np.all((parity[i]-parity[j]) % 2 == flip))


if __name__ == '__main__':
    unittest.main()
