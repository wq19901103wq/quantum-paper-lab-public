import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/takeno_squares.py'
spec = importlib.util.spec_from_file_location('squares', SCRIPT)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class SquaresTests(unittest.TestCase):
    def test_roots(self):
        self.assertEqual(s.roots([1.], 0, 1), [])
        self.assertEqual(s.roots([-1., 2.], 0, 1), [.5])
        for coeff, expected in (([.25, -1., 1.], [.5]),
                                ([0., -.5, 1.5, -1.], [0., .5, 1.])):
            actual = s.roots(coeff, 0, 1)
            self.assertEqual(len(actual), len(expected))
            for a, b in zip(actual, expected):
                self.assertAlmostEqual(a, b, places=11)

    def test_original_and_domains(self):
        m, rows = s.run()
        self.assertEqual(len(rows), 44)
        self.assertEqual(m['summary']['angular']['common_loss_low_domain_pairs'], 7)
        self.assertEqual(m['summary']['printed']['common_loss_broad_domain_pairs'], 4)
        old = [r for r in rows if r['power_mw'] == 100 and
               r['model'] == 'angular' and r['condition'] == 'measured_L_gain']
        for row, ref in zip(old, (-9.230606, 15.604082)):
            self.assertAlmostEqual(row['calculated_db'], ref, places=5)
        for p in m['points']:
            for name, k in (('printed', 1.), ('angular', 2*s.math.pi)):
                model = p['models'][name]
                for domain, limit in (('low_loss', .01), ('broad_loss', 1.)):
                    for a, b in model[domain]['common']:
                        for lval in (a, (a+b)/2, b):
                            self.assertLessEqual(max(abs(v-r) for v, r in zip(
                                s.spectrum(p['caption_x'], lval, k), p['paper_db'])),
                                s.TOL+1e-7)
                        for outside in (a-1e-7, b+1e-7):
                            if 0 <= outside <= limit:
                                self.assertGreater(max(abs(v-r) for v, r in zip(
                                    s.spectrum(p['caption_x'], outside, k), p['paper_db'])), s.TOL)
                for a, b in model['conditional_gain']['x_intervals']:
                    for x in (a, (a+b)/2, b):
                        self.assertLessEqual(max(abs(v-r) for v, r in zip(
                            s.spectrum(x, p['fitted_loss'], k), p['paper_db'])), s.TOL+1e-7)
                # Independent direct grid membership catches missing root components.
                for i in range(101):
                    loss = i/10000
                    direct = max(abs(v-r) for v, r in zip(
                        s.spectrum(p['caption_x'], loss, k), p['paper_db'])) <= s.TOL
                    interval = any(a-1e-12 <= loss <= b+1e-12 for a, b in model['low_loss']['common'])
                    self.assertEqual(direct, interval)

    def test_cli(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            dest = Path(tmp)/'arbitrary'/'nested'
            subprocess.run([sys.executable, '-B', str(SCRIPT), '--outdir', str(dest)], check=True)
            m, rows = s.run()
            self.assertEqual(json.loads((dest/'metrics.json').read_text()), m)
            with (dest/'comparison.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), len(rows))


if __name__ == '__main__':
    unittest.main()
