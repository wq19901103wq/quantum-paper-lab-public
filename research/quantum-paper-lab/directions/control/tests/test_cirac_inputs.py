import subprocess
import tempfile
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cirac_inputs as c


class InputsTest(unittest.TestCase):
    def test_complex_projection_and_moments(self):
        z = .6+.2j
        weights = (.1, .4, .9)
        m = sum(weights)/3
        n = sum(w*w for w in weights)/3
        direct = sum(abs(1-w+w*z)**2 for w in weights)/3
        self.assertAlmostEqual(c.projection(abs(z)**2, z.real, m, n), direct)
        self.assertTrue(c.physical(m, n))
        self.assertFalse(c.physical(.5, .2))
        self.assertTrue(c.physical(.5, .25))

    def test_all_points_and_independent_contradiction(self):
        metrics, rows = c.analyze()
        self.assertEqual(len(rows), 150)
        self.assertLessEqual(metrics['csv_precision']['max_decimal_distance_ulp'], .5)
        self.assertTrue(metrics['common_distribution_excluded'])
        self.assertTrue(metrics['common_pure_input_excluded'])
        self.assertGreater(metrics['mean_bounds']['contradiction_gap'], .1)
        self.assertGreater(metrics['outer_minimax_lower_bound'], .04)
        self.assertEqual([s['models']['equal']['within'] for s in metrics['summaries']], [50, 0, 0])
        cert = metrics['certificate']
        self.assertTrue(all(cert['a']*m+cert['b']*n > cert['c']
                            for m, n in cert['previous_vertices']))

    def test_feasible_synthetic_and_impossible_data(self):
        rows = [dict(a=-.8, b=.2, paper=.65)]  # m=.5,n=.25
        self.assertTrue(c.feasible(rows, 0)[0])
        self.assertFalse(c.feasible([dict(a=0., b=0., paper=.5)], .01)[0])

    def test_cli_deterministic_files(self):
        with tempfile.TemporaryDirectory() as temp:
            def run():
                out = Path(temp) / 'sub' / 'metrics.json'
                subprocess.run([sys.executable, '-B', c.__file__,
                                '--output', str(out)], check=True)
                data = json.loads(out.read_text())
                self.assertEqual(data['points'], 150)
                table = out.with_name('comparison.csv').read_bytes()
                self.assertEqual(len(table.splitlines()), 151)
                return out.read_bytes(), table
            self.assertEqual(run(), run())


if __name__ == '__main__':
    unittest.main()
