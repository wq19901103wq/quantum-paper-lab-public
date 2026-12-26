from pathlib import Path
import json
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import wolf_fiber as w


class WolfFiber(unittest.TestCase):
    def test_rim_limits(self):
        for ell in (0., .05, .15, .3, .5):
            a = w.fiber(ell, 0, "asymmetric")
            e, pure, residual = w.rim(*a)
            self.assertAlmostEqual(e, w.old.H(np.arctanh(np.exp(-ell)*np.tanh(1))), places=10)
            self.assertAlmostEqual(np.linalg.det(pure), 1., places=10)
            self.assertLess(residual, 1e-10)
        with self.assertRaises(ValueError):
            w.rim(.9,.9,0.,0.)
        self.assertAlmostEqual(w.rim(2.,2.,.2,.1)[0],0.,places=12)

    def test_temperature_and_equalities(self):
        t = 1+2/np.expm1(1.)
        cross = np.log((t-np.exp(-2))/np.sqrt(t*t-1))
        for x in (cross, .5, .55):
            a = w.rim(*w.fiber(x,1,"asymmetric"))[0]
            b = w.rim(*w.fiber(x,1,"symmetric"))[0]
            if x == cross:
                self.assertAlmostEqual(a,b,places=10)
            else:
                self.assertLess(a,1e-10)
                self.assertGreater(b,1e-6)
        self.assertGreater(w.old.H(2.)-w.old.H(1.),2.)

    def test_surface_rejects_wrong_point(self):
        v = json.loads((w.BASE/"vertices.json").read_text())["4"]
        v[13][2] += .005
        rows, calibration = w.surface(v)
        self.assertLess(calibration, .00001)
        self.assertEqual(sum(x["passed"] for x in rows),783)

    def test_joint_mixed_and_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = w.run(Path(tmp)/"metrics.json")
            self.assertTrue(result["paper_reproduced"])
            self.assertEqual(result["raw_lines"],94)
            self.assertGreater(result["min_normal_mode"],1.)
            self.assertEqual(result["mixed_copies"],112)
            self.assertLess(result["highest_errors"]["gap"],1e-9)
            self.assertGreater(result["uncleaned_max"],1e-9)
            self.assertEqual(result["fiber"]["curves"]["2asymmetric"]["passed"],1)
            self.assertEqual(result["fiber"]["curves"]["2asymmetric"]["diagnostic"],31)
            self.assertGreater(result["fiber"]["before"],0)
            self.assertLess(result["fiber"]["after"],0)
