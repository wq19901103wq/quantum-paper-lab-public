"""Tests for scripts/qnd_fixed.py.

The independent check of the Fig. 4 fixed-angle (dashed) curve of
Kimble-Levin-Matsko-Thorne-Vyatchanin, PRD 65 022002 (2002)
[arXiv:gr-qc/0008026v2]: is there ANY frequency-independent input
covariance / squeezing angle that reproduces the entire dashed curve within
the 3 % amplitude tolerance ?

The tests assert the quantitative claims of the analysis:
  * the fixed-covariance model is exactly quadratic in K and the two
    implementations agree to machine precision;
  * the implemented Eq. (52) model is a *physical* pure-squeezed covariance
    (determinant exactly 1);
  * two vertices alone exclude a physical covariance at 3 %;
  * numerical candidates are diagnostics only.

Run from the ``control`` directory::

    python3 -B -m unittest discover -s tests -p test_qnd_fixed.py
"""

import csv
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import qnd_fixed as qf

S = 0.1
P = 1.0
TOL = 0.03

RESULTS = Path(__file__).resolve().parents[1] / "results/qnd-optics-20261215"
REFERENCE = RESULTS / "reference.csv"


def _points():
    return qf.load_fixed(REFERENCE)


class TestFixedModelPhysics(unittest.TestCase):
    """The implemented Eq. (52) fixed-angle model."""

    @classmethod
    def setUpClass(cls):
        cls.points = _points()

    def test_101_vertices(self):
        self.assertEqual(len(self.points), 101)

    def test_fixed_amplitude_at_K1_is_sqrt_s(self):
        # at x=1, p=1 -> K=1 and the multiplier collapses to s; Fig. 4
        # amplitude = sqrt(s)/x = sqrt(s).
        self.assertAlmostEqual(qf.amplitude_eq52(1.0, S, P), math.sqrt(S),
                               places=14)
        self.assertAlmostEqual(qf.amplitude_from_cov(1.0, *qf.cov_of_eq52(S)),
                               math.sqrt(S), places=13)

    def test_matches_existing_qnd_optics(self):
        # the new implementation must reproduce the prior comparison model.
        import qnd_optics as q
        for x in (0.4, 0.7, 1.0, 2.0, 5.0, 10.0):
            self.assertAlmostEqual(qf.amplitude_eq52(x, S, P),
                                   q.fig4_curve(x, "fixed"), places=13)

    def test_covariance_is_pure_squeezed(self):
        a, b, g = qf.cov_of_eq52(S)
        self.assertAlmostEqual(a, math.cosh(2.0 * qf.squeeze_R_from_s(S)),
                               places=14)
        self.assertAlmostEqual(b, a, places=14)
        self.assertAlmostEqual(g, math.sinh(2.0 * qf.squeeze_R_from_s(S)),
                               places=14)
        self.assertAlmostEqual(qf.det_cov(a, b, g), 1.0, places=13)

    def test_amplitude2_2Kx2_is_quadratic_in_K(self):
        # A^2 * 2 K x^2 must equal the quadratic Q(K) exactly for any
        # covariance; verify both implementations agree at every vertex.
        a, b, g = qf.cov_of_eq52(S)
        for x, y in qf.load_fixed(REFERENCE):
            K = qf.Kc(x, P)
            A = qf.amplitude_eq52(x, S, P)
            lhs = A * A * 2.0 * K * x * x
            qrhs = qf.W_eq52(K, S) * 2.0 * K
            self.assertAlmostEqual(lhs, qrhs, places=12)
            # and the quadratic parametrisation reproduces the same quadratic
            qb = a * K * K - 2.0 * g * K + b
            self.assertAlmostEqual(qrhs, qb, places=12)

    def test_physical_cov_is_positive_power(self):
        # a b - g^2 = 1, a, b > 0 => W > 0 for all K.
        a, b, g = qf.cov_of_eq52(S)
        for x, _ in self.points:
            self.assertIsNotNone(qf.amplitude_from_cov(x, a, b, g))
        # a physically invalid covariance can give negative power -> None
        self.assertIsNone(qf.amplitude_from_cov(1.0, 1.0, 1.0, 10.0))


class TestCovarianceFeasibility(unittest.TestCase):
    """The central claim: no physical (det >= 1) covariance fits the curve."""

    @classmethod
    def setUpClass(cls):
        cls.points = qf.load_fixed(REFERENCE)

    def test_exact_quadratic_through_anchors_is_unphysical(self):
        n = len(self.points)
        i_lo = min(range(n), key=lambda i: qf.Kc(self.points[i][0]))
        i_hi = max(range(n), key=lambda i: qf.Kc(self.points[i][0]))
        i_mid = min(range(n), key=lambda i: abs(
            qf.Kc(self.points[i][0]) - 1.0))
        imp = qf.implied_quadratic(self.points, [i_lo, i_mid, i_hi])
        # the covariance that reproduces the three anchor targets has det < 1
        self.assertLess(imp["det"], 0.95)
        self.assertLess(imp["det"], 1.0)

    def test_two_point_bound(self):
        bound = qf.pair_bound(self.points)
        self.assertTrue(bound["excluded"])
        self.assertAlmostEqual(bound["upper"], .685831636495474)
        self.assertGreater(bound["necessary_max_error"], .13)
        pair = [(w["x"], w["paper"]) for w in bound["witnesses"]]
        self.assertEqual(bound, qf.pair_bound(pair))

    def test_known_physical_inputs(self):
        for cov in [(1,1,0), (2,3,1), qf.cov_of_eq52()]:
            pts = [(x,qf.amplitude_from_cov(x,*cov)) for x in (0.51,.96,1,1.21,2)]
            bound = qf.pair_bound(pts)
            self.assertFalse(bound["excluded"])
            self.assertGreaterEqual(bound["upper"],qf.det_cov(*cov))

    def test_best_physical_minimax_exceeds_tolerance(self):
        par, err = qf.fit_physical_cov(self.points, TOL, P)
        self.assertGreater(err, TOL)
        self.assertLess(err, 0.2)  # sanity: the number is ~0.135
        a, b, g = par[0], par[2], par[1]
        self.assertGreaterEqual(qf.det_cov(a, b, g), 1.0 - 1e-9)

    def test_best_pure_squeeze_exceeds_tolerance(self):
        par, err = qf.fit_pure_squeeze(self.points, TOL, P)
        self.assertGreater(err, TOL)
        self.assertLess(err, 0.2)

    def test_best_fixed_s_angle_exceeds_tolerance(self):
        par, err = qf.fit_angle_fixed_s(self.points, S, TOL, P)
        self.assertGreater(err, TOL)
        # the optimal angle can not deviate far from the paper's pi/4
        self.assertLess(abs(par - math.pi / 4.0), 0.2)

    def test_best_scale_factor_fails_and_is_unphysical(self):
        f, err = qf.fit_scale_factor(self.points, TOL, P)
        self.assertGreater(err, TOL)
        self.assertLess(f, 1.0)
        # scaling the amplitude by f scales the covariance by f^2; det = f^4
        # of the (det=1) Eq-52 covariance, hence unphysical for f < 1
        self.assertLess(f ** 4.0, 1.0)


class TestFigureVsModelVsNumerics(unittest.TestCase):
    """Distinguishing the three sources of deviation."""

    @classmethod
    def setUpClass(cls):
        cls.points = qf.load_fixed(REFERENCE)

    def test_model_internally_consistent_to_machine_precision(self):
        # the two Eq-52 algorithms differ only by floating rounding
        for x, _ in self.points:
            K = qf.Kc(x)
            m = qf.amplitude_eq52(x, S, P)
            lhs = m * m * 2.0 * K * x * x
            rhs = qf.W_eq52(K, S) * 2.0 * K
            self.assertAlmostEqual(lhs, rhs, places=10)

    def test_reading_baseline_is_small(self):
        # the SQL/vo/sv curves from the same extraction agree to ~2e-4,
        # so the fixed-curve deviations are not a calibration artefact.
        base = qf.reading_baseline(RESULTS / "comparison.csv")
        self.assertLess(base["SQL"], 0.003)
        self.assertLess(base["vo"], 0.003)
        self.assertLess(base["sv"], 0.003)

    def test_fixed_deviation_large_compared_to_baseline(self):
        errs = qf.all_rel_errs(self.points, *qf.cov_of_eq52(S))
        self.assertGreater(errs[0][0], 0.2)
        self.assertGreater(errs[0][0], 0.05)

    def test_paper_curve_is_not_a_quadratic(self):
        # LS quadratic to the targets R_i leaves a residual that is a large
        # fraction of the target scale, i.e. the plotted curve is not a
        # fixed-covariance model at all (beyond the unphysicality argument).
        fit = qf.best_quadratic_fit(self.points, P)
        targets = [abs(2.0 * qf.Kc(x) * y * y * x * x) for x, y in self.points]
        rel = fit["max_abs_residual"] / max(targets)
        self.assertGreater(rel, 0.05)
        self.assertLess(fit["max_abs_residual"], 200.0)


class TestModelHelpers(unittest.TestCase):
    """Small unit checks of the closed forms."""

    def test_Kc_and_arccot(self):
        self.assertAlmostEqual(qf.Kc(1.0, 1.0), 1.0, places=14)
        self.assertAlmostEqual(qf.arccot(1.0), math.pi / 4.0, places=14)
        with self.assertRaises(ValueError):
            qf.Kc(0.0)
        with self.assertRaises(ValueError):
            qf.arccot(0.0)

    def test_cov_from_squeeze_vacuum(self):
        # no squeezing: R=0 -> identity covariance
        a, b, g = qf.cov_from_squeeze(0.0, 0.3)
        self.assertAlmostEqual(a, 1.0, places=14)
        self.assertAlmostEqual(b, 1.0, places=14)
        self.assertAlmostEqual(g, 0.0, places=14)

    def test_cov_from_squeeze_is_pure(self):
        for R in (0.3, 0.8, 1.2, 2.0):
            for lam in (0.0, 0.7, 1.3):
                a, b, g = qf.cov_from_squeeze(R, lam)
                self.assertAlmostEqual(qf.det_cov(a, b, g), 1.0, places=12)

    def test_squeeze_amplitude_case(self):
        # R -> large with lambda = pi/4 reproduces the squeezed factor s.
        s = 0.1
        R = qf.squeeze_R_from_s(s)
        a, b, g = qf.cov_from_squeeze(R, math.pi / 4.0)
        self.assertAlmostEqual(a, math.cosh(2 * R), places=12)
        self.assertAlmostEqual(g, math.sinh(2 * R), places=12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
