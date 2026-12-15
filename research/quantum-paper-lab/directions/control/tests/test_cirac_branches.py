"""标准库分支模型与 150 点入口测试。"""
import csv, json, math, os, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import cirac_branches as b
import cirac_inputs as old


class BranchTests(unittest.TestCase):
    def test_conservation_and_moments(self):
        rows, _, rem, total = b.load()
        self.assertEqual(len(rows), 150)
        self.assertLess(rem, 1e-12)
        self.assertLess(total, 1e-12)
        for row in rows[::37]:
            p, rev = row['probability'], row['real_amplitude']
            alpha = complex(rev, math.sqrt(max(0., p-rev*rev)))
            q, w1, w2 = .3, .2, .7
            m, n = q*w1+(1-q)*w2, q*w1*w1+(1-q)*w2*w2
            direct = q*abs(1-w1+w1*alpha)**2+(1-q)*abs(1-w2+w2*alpha)**2
            for r in ((0., 0., 0.), (1., 1., 1.), (.2, .5, .9)):
                extra = sum(r[k]*row['loss'][k] for k in range(3))*(m-n)
                self.assertAlmostEqual(b.fidelity(row, r, m, n), direct+extra)

    def test_endpoint_degeneracy(self):
        metrics, rows = b.analyze()
        self.assertLess(metrics['degeneracy']['no_return_vs_old_no_jump_max_gap'], 1e-14)
        self.assertLess(metrics['degeneracy']['full_return_vs_old_channel_max_gap'], 2e-14)
        self.assertEqual(metrics['baselines']['no_return']['models']['equal'][0]['within'], 50)
        self.assertEqual(metrics['baselines']['full_return']['models']['equal'][0]['within'], 1)
        for name in ('no_return', 'full_return'):
            self.assertEqual([x['within'] for x in
                              metrics['baselines'][name]['models']['worst']], [1, 1, 1])
        for row in rows[::20]:
            p, r = row['probability'], row['real_amplitude']
            self.assertAlmostEqual(row['no_return_equal'], old.projection(p, r, .5, .25))
            self.assertAlmostEqual(row['full_return_equal'], 1+(2*r-1-p)/2+2*(p-r)/4, places=13)

    def test_exclusion_certificate(self):
        metrics, _ = b.analyze()
        self.assertEqual(metrics['status'], 'excluded')
        self.assertIsNone(metrics['witness'])
        ex = metrics['exclusion']
        self.assertEqual((ex['excluded'], ex['processed'], ex['unresolved']), (True, 1, 0))
        self.assertLess(ex['root_physical_max'], -0.1)
        self.assertGreater(ex['envelope_minimax_lower_bound'], 10*metrics['tolerance'])
        cert = ex['pair_certificate']
        self.assertEqual((cert['allow_row'], cert['need_row']), (100, 49))
        a, bb, c = cert['allow_coefficients']
        A, B, C = cert['need_coefficients']
        m = cert['m_lower']
        self.assertAlmostEqual(a*m, c, places=12)
        self.assertAlmostEqual(A*m+B*m*m, cert['lhs'], places=12)
        self.assertAlmostEqual(cert['lhs']-C, cert['excess'], places=12)
        self.assertGreater(cert['excess'], 0.1)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            outputs = []
            for name in ('one', 'two'):
                target = Path(tmp)/name/'metrics.json'
                subprocess.run([sys.executable, '-B', str(SCRIPTS/'cirac_branches.py'),
                                '--output', str(target)], check=True)
                metrics = json.loads(target.read_text(encoding='utf-8'))
                raw = target.with_name('comparison.csv').read_bytes()
                with target.with_name('comparison.csv').open(encoding='utf-8') as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual((len(rows), metrics['points']), (150, 150))
                self.assertFalse(target.with_name('run.json').exists())
                self.assertNotIn(b'/private/', target.read_bytes()+raw)
                outputs.append((target.read_bytes(), raw))
            self.assertEqual(outputs[0], outputs[1])


if __name__ == '__main__':
    unittest.main()
