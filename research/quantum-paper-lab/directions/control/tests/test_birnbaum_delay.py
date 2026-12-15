import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import birnbaum_delay as bd
from read_birnbaum_delay import X0, X1, HALF, read_eps


class Delay(unittest.TestCase):
    def test_time_and_geometry(self):
        with bd.REFERENCE.open() as f:
            refs = list(csv.DictReader(f))
        self.assertEqual(len(refs),501)
        self.assertLessEqual(max(abs(float(r['x_pt'])-X0-i*(X1-X0)/500)
                                 for i,r in enumerate(refs)), .2001)
        self.assertAlmostEqual(HALF,3/997)
        self.assertAlmostEqual(bd.crossing([.7,.25,.5,1.5,1]),5)
        with self.assertRaises(ValueError):
            bd.crossing([1,.9])
        with self.assertRaises(ValueError):
            list(read_eps(b'not the source file'))

    def test_fock_space(self):
        h,jumps,a,keep,z = bd.system()
        self.assertEqual(h.shape,(20*3*2,)*2)
        self.assertTrue(h.isherm)
        self.assertEqual(len(jumps),5)
        np.testing.assert_allclose((a.dag()*a).diag(), z)
        np.testing.assert_equal(np.bincount(z),[40,40,40])
        # m+e gives 11 even and 9 odd states. Including z and y yields 62 and 58.
        self.assertEqual(len(keep),62**2 + 58**2)
        full = bd.qt.liouvillian(h,jumps).to("csr").data.as_scipy()
        other = np.setdiff1d(np.arange(full.shape[0]),keep)
        self.assertEqual(full[other][:,keep].count_nonzero(),0)

    def test_full_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/'metrics.json'
            bd.run(f)
            m = json.loads(f.read_text())
            self.assertLess(m['checks']['qutip_max_error'],1e-5)
            self.assertLess(m['checks']['factorial_error'],1e-8)
            self.assertTrue(m['text_pass'])
            self.assertFalse(m['paper_reproduced'])
            self.assertEqual((m['within_halfwidth'],m['inside_ink']),(450,490))
            self.assertAlmostEqual(m['simulated_ns'],79.99336,places=4)
            with f.with_name('comparison.csv').open() as fp:
                rows = list(csv.DictReader(fp))
            self.assertEqual(len(rows),501)
            for r in rows:
                delta = float(r['computed'])-float(r['paper'])
                self.assertAlmostEqual(float(r['difference']),delta)
                self.assertEqual(abs(delta)<=HALF,bool(int(r['within_halfwidth'])))
