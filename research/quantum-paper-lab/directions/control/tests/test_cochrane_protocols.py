import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import cochrane_protocols as c


class ConditionalProtocols(unittest.TestCase):
    def test_stack_path_order(self):
        two = "10 3 20 -4 30 50 3 MP stroke\n"*2
        self.assertEqual(c.eps_curves(two, 3)[0], [[30,50], [50,46], [60,49]])

    def test_gain_and_amplitude(self):
        self.assertAlmostEqual(c.coherent(.5,.5,1.5,False), 1., places=12)
        self.assertLess(c.coherent(.5,.5,3.,False), .11)
        self.assertGreater(c.coherent(.5,.7,2.1,True), c.coherent(.5,1.,3.,True))
        self.assertLess(c.coherent(.5,.7,3.,True), c.coherent(.5,1.,3.,True))
        self.assertAlmostEqual(c.integrate(.5,.7,2.1,True,3.), c.coherent(.5,.7,2.1,True), places=12)

    def test_strict_window(self):
        s = c.quantum_window()
        self.assertLess(s["relative_at"], s["absolute_at"])
        self.assertAlmostEqual(c.coherent(s["left_open"],1.,3.,True),2/3,places=11)
        self.assertAlmostEqual(c.coherent(s["right_closed"],1.,3.,False),2/3,places=11)
        self.assertGreater(c.coherent(s["right_closed"],1.,3.,True),2/3)
        for l in (.1, .3, .5, .8, .99):
            delta = l*(1-l)**2*(1+l)*(l+2)/(4*(1+l*l))
            self.assertAlmostEqual(c.coherent(l,1.,3.,True)-(1+l)/2,delta,places=11)

    def test_cats_and_success_rate(self):
        odd = c.examples()[-2]
        self.assertAlmostEqual(odd["computed"], .64895198, places=7)
        self.assertGreater(odd["diff"], .0036)
        for t in (.01, .001, .00001):
            row = c.herald(.8, t)
            self.assertAlmostEqual(row["subtracted"]/row["added"], .64, places=12)
        self.assertLess(abs(row["added"]-row["limit_added"]), 2e-8)

    def test_mesh_and_ordering(self):
        for lam in [.1,.5,.9]:
            phi = np.linspace(-math.pi, math.pi, 1024, endpoint=False)
            self.assertAlmostEqual(np.mean([c.phase(x,lam) for x in phi]),1.,places=10)
        for k in [0,5]:
            self.assertGreater(c.number(.75,k,"subtracted"),c.number(.75,k,"standard"))
            self.assertLess(c.number(.99,k,"subtracted"),c.number(.99,k,"standard"))
            self.assertLess(c.number(.99,k,"added"),c.number(.99,k,"subtracted"))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as td:
            res = c.run(Path(td)/"metrics.json")
        self.assertEqual(res["examples_pass"],5)
        self.assertLess(max(res["cf_error"],res["convergence"]),1e-9)
        self.assertEqual(res["phase"]["passed"],2601)
        self.assertLess(res["phase"]["finite_sum_error"],1e-9)
        self.assertTrue(res["phase"]["sharpening"])
        for key, value in res["curves"].items():
            if key[0] in "4578":
                self.assertEqual(value["passed"],value["count"])
        self.assertEqual(sum(r["passed"] for k,r in res["curves"].items() if k[0]=="9"),60)
        diag = res["diagnostics"]
        self.assertGreater(min(diag["photon_sums"].values()),1.)
        self.assertGreater(diag["min_entropy_gain"],0.)
        self.assertIn(501,diag["entropy_cutoffs"])
        self.assertEqual(diag["eq63_literal_pass"],18)
        self.assertLess(max(diag["number_error"],diag["integration_error"]),1e-9)
        self.assertEqual(diag["fig7"]["wins"]["added_over_standard"],94)
        self.assertEqual(diag["fig8"]["wins"]["added_over_standard"],86)
        self.assertEqual(res["gains"]["grid_peak"]["g"],.7)
        self.assertGreater(res["gains"]["center_peak"],res["gains"]["grid_peak"]["fidelity"])


if __name__ == "__main__":
    unittest.main()
