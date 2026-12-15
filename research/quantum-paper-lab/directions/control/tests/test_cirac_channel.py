"""标准库通道与150点入口测试。"""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import cirac_channel as c


class ChannelTests(unittest.TestCase):
    def test_cptp(self):
        for p, r in ((1., 1.), (0., 0.), (.4, -.3), (.4, .6)):
            ks = c.kraus(p, r)
            for i in range(2):
                for j in range(2):
                    total = sum(complex(k[a][i]).conjugate()*k[a][j]
                                for k in ks for a in range(2))
                    self.assertAlmostEqual(abs(total-(i == j)), 0.)
            for w in (0., .2, .5, 1.):
                psi = (math.sqrt(1-w), 1j*math.sqrt(w))
                rho = [[a*complex(b).conjugate() for b in psi] for a in psi]
                out = c.evolve(p, r, rho)
                self.assertAlmostEqual((out[0][0]+out[1][1]).real, 1.)
                self.assertAlmostEqual(abs(out[0][1]-out[1][0].conjugate()), 0.)
                self.assertGreaterEqual((out[0][0]*out[1][1]-out[0][1]*out[1][0]).real, -1e-14)

    def test_analytic_limits_and_phase(self):
        for w in (0., .1, .5, 1.):
            self.assertAlmostEqual(c.fidelity(1, 1, w), 1.)
            self.assertAlmostEqual(c.fidelity(0, 0, w), 1-w)
            for phase in (0., .37, 2.):
                self.assertAlmostEqual(c.fidelity(.4, -.3, w, phase),
                                       c.average(.4, -.3, w, w*w))
        # z=-1为相位翻转，最坏输入在内部，不能只比两个端点。
        value, w = c.worst(1., -1.)
        self.assertAlmostEqual(w, .5)
        self.assertAlmostEqual(value, 0.)
        with self.assertRaises(ValueError):
            c.kraus(.2, .8)

    def test_full_archive(self):
        metrics, rows = c.analyze()
        self.assertEqual(len(rows), 150)
        self.assertLess(metrics['kraus_formula_max_gap'], 1e-14)
        self.assertTrue(metrics['common_distribution_excluded'])
        cert = metrics['certificate']
        row = rows[cert['row']]
        violation = min(cert['a']*m+cert['b']*n-cert['c']
                        for m,n in cert['previous_vertices'])
        self.assertAlmostEqual(violation, cert['minimum_violation'])
        self.assertGreater(violation, .01)
        self.assertEqual(cert['a'], cert['sign']*row['a'])
        self.assertGreater(metrics['outer_minimax_lower_bound'], 20*c.TOL)
        for row in rows:
            p, r = row['probability'], row['real_amplitude']
            self.assertAlmostEqual(row['equal'], row['no_jump_equal']+(1-p)/4)
            self.assertAlmostEqual(row['worst'], p)
            for j in range(21):
                self.assertGreaterEqual(c.fidelity(p,r,j/20)+1e-14, row['worst'])
        counts = [[s['models'][k]['within'] for s in metrics['summaries']]
                  for k in ('equal','haar','worst')]
        self.assertEqual(counts, [[1,0,0], [1,0,0], [1,1,1]])

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            outputs = []
            for name in ('one','two'):
                target = Path(tmp)/name/'metrics.json'
                subprocess.run([sys.executable, '-B', str(SCRIPTS/'cirac_channel.py'),
                                '--output', str(target)], check=True)
                metrics = json.loads(target.read_text())
                with target.with_name('comparison.csv').open() as stream:
                    rows = list(csv.DictReader(stream))
                self.assertEqual(metrics['points'], len(rows))
                self.assertEqual(len(rows), 150)
                outputs.append((target.read_bytes(), target.with_name('comparison.csv').read_bytes()))
            self.assertEqual(outputs[0], outputs[1])


if __name__ == '__main__':
    unittest.main()
