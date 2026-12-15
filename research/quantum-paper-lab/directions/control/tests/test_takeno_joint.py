import csv, json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import takeno_joint as tj
import takeno_phase as ph
import takeno_squares as sq

class JointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.rows = tj.run()

    def test_baseline(self):
        m = self.m
        a, b = m['frequency']['common_k']
        self.assertAlmostEqual(a, 6.255703623409064, places=12)
        self.assertAlmostEqual(b, 6.298134024210194, places=12)
        self.assertEqual(m['frequency']['vertices'], 588)
        self.assertTrue(m['frequency']['contains_2pi'])
        self.assertFalse(m['frequency']['contains_1'])
        self.assertEqual(m['summary']['printed'], {'branches_pass': 7, 'pairs_pass': 3})
        self.assertEqual(m['summary']['angular'], {'branches_pass': 15, 'pairs_pass': 6})
        self.assertEqual(len(self.rows), 36)
        for r in self.rows:
            self.assertEqual(r['within'], abs(r['delta_db']) <= sq.TOL)

    def test_joint_and_power(self):
        m = self.m
        self.assertEqual(m['joint'], {'proved_infeasible': [65, 100],
            'feasible': [10, 20, 50, 90, 120, 130, 150], 'undetermined': []})
        self.assertTrue(all(m['monotone_constants'][x] for x in ('a_t_negative',
                                                       's_t_positive', 'S_t_negative')))
        klo, khi = m['frequency']['common_k']
        for q in m['points']:
            fi, po, p, paper = q['frequency_interval'], q['power_offset'], q['power_mw'], q['paper_db']
            if p in (65, 100):
                self.assertTrue(fi['phase_invariant_sum_empty'] and fi['inevitable_out_of_tolerance'])
                self.assertIsNone(fi['witness'])
                self.assertLessEqual(fi['sum_check']['boxes'], tj.BUDGET)
                self.assertGreater(po['lower_bound_mw'], 0.)
                self.assertTrue(po['sufficient'] and po['direction'] == 'increase')
                self.assertGreaterEqual(po['offset_witness_mw'], po['lower_bound_mw'])
                self.assertLess(po['offset_witness_mw']-po['lower_bound_mw'], 1e-9)
            else:
                w = fi['witness']
                self.assertTrue(klo <= w['k'] <= khi and 0 <= w['loss'] <= .01)
                self.assertTrue(178 <= w['Pth_mw'] <= 182 and 0 <= w['Q'] <= 1)
                db = ph.mixed_db(w['x'], tj.T0+w['loss'], w['k'], w['Q'])
                self.assertLessEqual(max(abs(db[j]-paper[j]) for j in range(2)), sq.TOL+1e-10)
                self.assertEqual(po['lower_bound_mw'], 0.)
            w = po['witness']
            self.assertTrue(178 <= w['Pth_mw'] <= 182)
            self.assertAlmostEqual(w['x']**2*w['Pth_mw'], w['actual_power_mw'], places=9)
            self.assertAlmostEqual(w['actual_power_mw']-p, po['offset_witness_mw'], places=9)
            db = ph.mixed_db(w['x'], tj.T0+w['loss'], w['k'], w['Q'])
            self.assertLessEqual(max(abs(db[j]-paper[j]) for j in range(2)), sq.TOL+1e-10)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'a/b/metrics.json'
            subprocess.run([sys.executable, '-B', str(ROOT/'scripts/takeno_joint.py'),
                            '--output', str(out)], check=True)
            raw, cb = out.read_bytes(), out.with_name('comparison.csv').read_bytes()
            self.assertNotIn(b'\r', raw+cb)
            self.assertEqual(json.loads(raw.decode('utf-8')), json.loads(json.dumps(self.m)))
            with out.with_name('comparison.csv').open(encoding='utf-8') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 36)
            self.assertFalse(out.with_name('run.json').exists())

if __name__ == '__main__':
    unittest.main()
