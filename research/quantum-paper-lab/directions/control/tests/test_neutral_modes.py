"""Analytic mode limits and full eight-point archived comparison."""
import subprocess
import tempfile
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import neutral_modes as modes


class ModesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = modes.compute()

    def test_identical_signed_modes_with_loss(self):
        # Normalised f=(1,1), norms 1 and 1/4: physical loss reweights atoms.
        branches = [dict(t=[0., 1.], incident=[1., 1.], reflected=r,
                         loss=loss, balance=0.)
                    for r, loss in [([-1., -1.], 0.), ([.5, .5], .75)]]
        out = modes.observables(branches, 1)
        self.assertAlmostEqual(out['survival'], .625)
        self.assertAlmostEqual(out['conditional_trace'], .9)
        self.assertAlmostEqual(out['branch_normalized_trace'], 1.)
        self.assertAlmostEqual(out['baseline'], 1.)

    def test_orthogonal_modes(self):
        branches = [dict(t=[0., 1.], incident=[1., 1.], reflected=r,
                         loss=0., balance=0.)
                    for r in ([-2**.5, 0.], [0., 2**.5])]
        out = modes.observables(branches, 1)
        self.assertAlmostEqual(out['conditional_trace'], .5)
        self.assertAlmostEqual(out['normalized_common_mode_limit'], .5)

    def test_all_points_and_limits(self):
        self.assertEqual(len(self.rows), 16)
        for row in self.rows:
            self.assertLessEqual(row['conditional_input'], row['common_mode_limit']+1e-14)
            self.assertLessEqual(row['baseline'], row['normalized_common_mode_limit']+1e-14)
            self.assertLess(row['common_mode_limit'], row['paper']-row['tolerance'])
            self.assertLess(row['normalized_common_mode_limit'], row['paper']-row['tolerance'])
            self.assertAlmostEqual(row['survival']+row['loss']+row['residual'], 1., places=10)
        for value in self.metrics['diagnostics'].values():
            self.assertLess(value, 1e-6)

    def test_cli_deterministic_files(self):
        with tempfile.TemporaryDirectory() as temp:
            def run():
                out = Path(temp) / 'sub' / 'metrics.json'
                subprocess.run([sys.executable, '-B', modes.__file__,
                                '--output', str(out)], check=True)
                data = json.loads(out.read_text())
                self.assertEqual(len(data['comparisons']), 16)
                table = out.with_name('comparison.csv').read_bytes()
                self.assertEqual(len(table.splitlines()), 17)
                return out.read_bytes(), table
            self.assertEqual(run(), run())


if __name__ == '__main__':
    unittest.main()
