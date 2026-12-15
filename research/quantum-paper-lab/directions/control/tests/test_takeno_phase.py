import csv, json, math, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import takeno_phase as t
import takeno_squares as s


class PhaseTests(unittest.TestCase):
    def test_linear_and_invariant(self):
        paper = [-9.376255, 15.611341]
        for value, (lo, hi) in zip(paper, t.bands(paper)):
            for z, sign in ((lo, -1), (hi, 1)):
                self.assertAlmostEqual(
                    10*math.log10((z+s.NOISE)/(1+s.NOISE)),
                    value+sign*s.TOL, places=11)
        x, loss, k = .745, .004, 2*math.pi
        sv, av = t.unmixed(x, .123+loss, k)
        for got, ref in zip(t.mixed_db(x, .123+loss, k, s.Q),
                            s.spectrum(x, loss, k)):
            self.assertAlmostEqual(got, ref, places=11)
        for q in (0., .1, .5, .9, 1.):
            vs, va = (1-q)*sv+q*av, q*sv+(1-q)*av
            self.assertAlmostEqual(vs+va, sv+av, places=12)

    def test_enclosure_and_results(self):
        for k in (1., 2*math.pi):
            for box in ((.3, .32, .123, .133), (.74, .75, .123, .128)):
                sl, sh, al, ah = t.enc(*box, k)
                for i in range(11):
                    for j in range(11):
                        x = box[0]+(box[1]-box[0])*i/10
                        tt = box[2]+(box[3]-box[2])*j/10
                        sv, av = t.unmixed(x, tt, k)
                        self.assertTrue(sl <= sv <= sh and al <= av <= ah)
        m, rows = t.run()
        self.assertEqual(len(rows), 36)
        self.assertEqual(m['summary']['printed']['inevitable_pairs'], 5)
        self.assertEqual(m['summary']['angular']['inevitable_pairs'], 2)
        self.assertEqual(m['summary']['printed']['baseline_pairs_pass'], 3)
        self.assertEqual(m['summary']['angular']['baseline_pairs_pass'], 6)
        for pm in m['points']:
            for name, k in (('printed', 1.), ('angular', 2*math.pi)):
                model = pm['models'][name]
                if model['inevitable_out_of_tolerance']:
                    self.assertTrue(model['phase_independent_sum_empty'])
                    self.assertEqual(model['phase_check']['status'], 'proved_infeasible')
                else:
                    self.assertEqual(model['phase_check']['status'], 'feasible')
                    w = model['phase_check']['witness']
                    self.assertTrue(all(w['within']))
                    self.assertTrue(178 <= w['Pth_mw'] <= 182)
                    self.assertTrue(0 <= w['loss'] <= .01 and 0 <= w['Q'] <= 1)
                    for got, ref in zip(w['db'], t.mixed_db(
                            w['x'], .123+w['loss'], k, w['Q'])):
                        self.assertAlmostEqual(got, ref, places=12)
        for name in ('printed', 'angular'):
            cq = m['common_q'][name]
            self.assertFalse(cq['all_nine_common_q_possible'])
            self.assertTrue(cq['remaining_witness_exists'])

    def test_cli(self):
        script = ROOT/'scripts/takeno_phase.py'
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'a'/'b'/'metrics.json'
            subprocess.run([sys.executable, '-B', str(script),
                            '--output', str(dest)], check=True)
            raw, cbytes = dest.read_bytes(), (dest.parent/'comparison.csv').read_bytes()
            self.assertNotIn(b'\r', raw+cbytes)
            metrics = json.loads(raw.decode('utf-8'))
            self.assertEqual(metrics['summary']['angular']['feasible_pairs'], 7)
            with (dest.parent/'comparison.csv').open(encoding='utf-8') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 36)


if __name__ == '__main__':
    unittest.main()
