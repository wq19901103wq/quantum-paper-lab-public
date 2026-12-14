import csv
import math
from pathlib import Path
import sys
import unittest

from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import takeno_opo as to


class OpoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = to.compare(csv.DictReader(to.checked(to.REFERENCE, to.DIGEST)))
        to.diagnostics(cls.rows)

    def counts(self, prefix, model):
        rows = [r for r in self.rows if r["series"].startswith(prefix) and r["model"] == model]
        return sum(r["within"] for r in rows), len(rows)

    def test_physical_limits(self):
        self.assertEqual(to.spectrum(0, 1.5, .0038), (0., 0.))
        for x, eta, ratio in ((1.01, 1, .01), (.5, 1.01, 1), (.5, 1, 0)):
            with self.assertRaises(ValueError):
                to.quadratures(x, eta, ratio)
        self.assertAlmostEqual(math.prod(to.quadratures(.65, 1, .12)), 1.)
        s, a = to.quadratures(.7, to.efficiency(.003), to.frequency(.003, True))
        db = to.spectrum(.7, 3.9, .003, True, 0.)
        self.assertAlmostEqual(sum(10**(d/10) for d in db), s+a)

    def test_optimum(self):
        for angular in (False, True):
            for loss in (0., .0038, .01):
                for theta in (0., .01, .2, 1.5, 5.):
                    x = to.optimal_x(theta, loss, angular)
                    def objective(y):
                        return to.spectrum(y, theta, loss, angular)[0]
                    estimate = minimize_scalar(objective, bounds=(0, 1), method="bounded",
                                               options={"xatol": 1e-12})
                    self.assertAlmostEqual(x, estimate.x, places=6)
                    self.assertLessEqual(objective(x), estimate.fun+1e-12)
            self.assertEqual(to.optimal_x(0., .0038, angular), 1.)
        with self.assertRaises(ValueError):
            to.optimal_x(45., .0038)

    def test_offline(self):
        rows = to.offline()
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(r["within"] for r in rows))
        self.assertTrue(all(r["within_uncertainty"] for r in rows if r["uncertainty"]))
        self.assertAlmostEqual(rows[-1]["calculated"], 1-.998*.988**2*.99*.123/.1268)

    def test_pump(self):
        self.assertEqual(self.counts(("1.5_", "3.9_"), "printed"), (78, 588))
        self.assertEqual(self.counts(("1.5_", "3.9_"), "angular"), (588, 588))
        self.assertEqual(self.counts("100_", "angular"), (1, 2))
        self.assertEqual(self.counts("100_", "angular_gain"), (2, 2))

    def test_optimal_surface(self):
        self.assertEqual(self.counts("level_", "printed"), (5219, 5367))
        self.assertEqual(self.counts("level_", "angular"), (5367, 5367))
        self.assertEqual(len({r["series"] for r in self.rows if r["series"].startswith("level_")}), 30)
        self.assertEqual(self.counts("ridge_outside", "angular"), (0, 1))
        self.assertEqual(self.counts("ridge", "angular"), (126, 201))
        self.assertEqual(self.counts("ridge", "angular_varying_loss"), (200, 200))
        for theta in (0., 1.5, 3.9):
            loss = to.ridge(theta, True)
            self.assertAlmostEqual(loss, to.fitted_loss(to.optimal_x(theta, loss, True)), places=10)


if __name__ == "__main__":
    unittest.main()
