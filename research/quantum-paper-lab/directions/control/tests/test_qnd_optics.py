"""Tests for qnd_optics.py.

Kimble-Levin-Matsko-Thorne-Vyatchanin, PRD 65 022002 (2002)
[arXiv:gr-qc/0008026v2].  The tests exercise the callable theory functions
against the paper's closed forms (Eqs. 19, 27, 48, 52, 58, 73, 89, 130) and
cover the physical conditions of Figs. 4, 10, 12-14 and Table II, including
the filter-cavity restored-angle identity (Eq. 81).

Run from the ``control`` directory::

    python3 -B -m unittest discover -s tests -p test_qnd_optics.py
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import qnd_optics as q

S = 0.1       # s = e^{-2R}
EPS = 0.01    # epsilon*
TOL_MODPI = 1e-11  # required accuracy of the Fig. 10 restored-angle identity


class TestNoiseLossless(unittest.TestCase):
    """Lossless (loss=0) amplitudes used by Fig. 4."""

    def test_convolutional_at_sql(self):
        # At x=1, p=1, K=1 and the conventional curve equals the SQL.
        self.assertAlmostEqual(q.noise(1.0, 1.0, "conv", loss=0.0), 1.0, places=14)

    def test_si_is_sqrt_s_conventional(self):
        # Eq. (48): Sh/hSQL^2 = s (1/K + K)/2 -> amplitude sqrt(s) at K=1.
        for x in (0.5, 1.0, 2.0):
            self.assertAlmostEqual(
                q.noise(x, 1.0, "si", loss=0.0),
                math.sqrt(q.noise(x, 1.0, "conv", loss=0.0) ** 2 * S),
                places=14,
            )
        self.assertAlmostEqual(
            q.noise(1.0, 1.0, "si", loss=0.0), math.sqrt(S), places=14
        )

    def test_vo_lossless_shot_noise(self):
        # Eq. (58): Sh/hSQL^2 = 1/(2K).  At x=1, p=10 -> K=10.
        self.assertAlmostEqual(
            q.noise(1.0, 10.0, "vo", loss=0.0), 1.0 / math.sqrt(20.0), places=14
        )

    def test_sv_lossless_shot_noise(self):
        # Eq. (73): Sh/hSQL^2 = s/(2K).  At x=1, p=10 -> K=10.
        self.assertAlmostEqual(
            q.noise(1.0, 10.0, "sv", loss=0.0), math.sqrt(S / 20.0), places=14
        )

    def test_fixed_eq52_multiplier_includes_s_q(self):
        # lambda = -pi/4 (Eq. 52).  At K=1, Phi=pi/4 and the multiplier
        # (cosh R cosPhi - sinh R sinPhi)^2 + (...) reduces to s, so the
        # amplitude equals sqrt(s) just like the SI scheme at K=1.
        self.assertAlmostEqual(
            q.noise(1.0, 1.0, "fixed", loss=0.0), math.sqrt(S), places=14
        )

    def test_fixed_matches_explicit_eq52_factor(self):
        # Direct independent evaluation of the Eq. (52) multiplier.
        x, p = 0.7, 2.0
        K = q.Kc(x, p)
        R = -0.5 * math.log(S)
        Phi = math.atan(1.0 / K)
        ch, sh = math.cosh(R), math.sinh(R)
        m = (ch * math.cos(Phi) - sh * math.sin(Phi)) ** 2 + (
            ch * math.sin(Phi) - sh * math.cos(Phi)
        ) ** 2
        expected = math.sqrt(m * (1.0 / K + K) / 2.0)
        self.assertAlmostEqual(q.noise(x, p, "fixed", loss=0.0), expected, places=14)

    def test_amplitude_is_square_root(self):
        # The convention: noise() returns sqrt(Sh/h_SQL^2), so its square is
        # the spectral ratio (1/K + K)/2 for the conventional scheme.
        x, p = 0.8, 3.0
        K = q.Kc(x, p)
        self.assertAlmostEqual(
            q.noise(x, p, "conv", loss=0.0) ** 2, (1.0 / K + K) / 2.0, places=14
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            q.noise(0.0, 1.0, "conv")
        with self.assertRaises(ValueError):
            q.noise(1.0, 0.0, "conv")
        with self.assertRaises(ValueError):
            q.noise(1.0, 1.0, "nope")


class TestNoiseLossy(unittest.TestCase):
    """Lossy (loss=epsilon*) amplitudes underlying Figs. 12-14 / Table II."""

    def test_sv_lossy_form(self):
        # Sh/h_SQL^2 ~ (s/K + eps* K)/2 (Eq. 117 simplified).
        x, p = 1.3, 3.2
        K = q.Kc(x, p)
        expected = math.sqrt((S / K + EPS * K) / 2.0)
        self.assertAlmostEqual(q.noise(x, p, "sv"), expected, places=14)

    def test_vo_lossy_corresponds_to_s_1(self):
        # VO is the SV formula at s=1 (note: "VO corresponds to s=1").
        x, p = 1.1, 5.0
        K = q.Kc(x, p)
        expected = math.sqrt((1.0 / K + EPS * K) / 2.0)
        self.assertAlmostEqual(q.noise(x, p, "vo"), expected, places=14)

    def test_lossless_limit_recovers_fig4(self):
        for mode, p in (("vo", 10.0), ("sv", 10.0), ("conv", 1.0)):
            self.assertAlmostEqual(
                q.noise(1.0, p, mode, loss=0.0),
                q.noise(1.0, p, mode, loss=1e-14),
                places=12,
            )


class TestFig4Curves(unittest.TestCase):
    """Fig. 4 conventions: separate /x and p=10 only for vo and sv."""

    def test_powers_selected_per_mode(self):
        self.assertEqual(q.fig4_curve(1.0, "conv", p=None) is not None, True)
        for mode, p in (("conv", 1.0), ("si", 1.0), ("fixed", 1.0), ("vo", 10.0), ("sv", 10.0)):
            x = 1.0
            self.assertAlmostEqual(
                q.fig4_curve(x, mode),
                q.noise(x, p, mode, loss=0.0) / x,
                places=14,
            )

    def test_fig4_is_amplitude_divided_by_x(self):
        # For vo/sv at p=10 and x=1 the Fig. 4 value is exactly 1/sqrt(20)/1.
        self.assertAlmostEqual(
            q.fig4_curve(1.0, "vo"), 1.0 / math.sqrt(20.0), places=14
        )
        self.assertAlmostEqual(
            q.fig4_curve(1.0, "sv"), math.sqrt(S / 20.0), places=14
        )


class TestFiltersAndAngles(unittest.TestCase):
    """Fig. 10 filter design (Eq. 89) and the restored-angle identity (Eq. 81)."""

    def test_parameter_signs_and_range(self):
        for z in (0.3, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0):
            xi1, xi2, d1, d2 = q.filters(z)
            self.assertGreater(xi1, 0.0)
            self.assertLess(xi2, 0.0)
            self.assertGreater(d1, 0.0)
            self.assertGreater(d2, 0.0)
        with self.assertRaises(ValueError):
            q.filters(0.29)
        with self.assertRaises(ValueError):
            q.filters(31.0)

    def test_restored_angle_equals_arccot_K_modpi(self):
        # theta - sum(all four sideband phases)/2 == arccot K mod pi,
        # with theta = pi/2.  Below we use restored_angle = theta - phase_sum,
        # which absorbs the /2 in Eq. (81) (alpha± are the two-cavity sums).
        for z in (0.3, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0):
            p = z / 2.0
            for x in (0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0):
                K = q.Kc(x, p)
                err = q.modpi_error(q.restored_angle(z, x), q.arccot(K))
                self.assertLessEqual(err, TOL_MODPI, msg="z=%g x=%g" % (z, x))

    def test_filters_identity_all_x_in_mesh(self):
        # A denser frequency mesh for a representative z to verify the 1e-11
        # tolerance is met everywhere, not only on the sparse grid.
        z = 2.0
        p = z / 2.0
        for i in range(1, 201):
            x = 0.05 * i  # 0.05 .. 10.0
            K = q.Kc(x, p)
            err = q.modpi_error(q.restored_angle(z, x), q.arccot(K))
            self.assertLessEqual(err, TOL_MODPI, msg="x=%g" % x)


class TestUniversalCurves(unittest.TestCase):
    """Figs. 12-14: universal locus and the scaled-freq substitutions."""

    def test_universal_fundamental_points(self):
        self.assertAlmostEqual(q.universal(1.0), 1.0, places=14)
        # u=2 -> sqrt((4+1/4)/2) = sqrt(17/8).
        self.assertAlmostEqual(q.universal(2.0), math.sqrt(17.0 / 8.0), places=14)
        # symmetric under u -> 1/u.
        for u in (0.2, 0.5, 2.0, 5.0):
            self.assertAlmostEqual(q.universal(u), q.universal(1.0 / u), places=14)

    def test_universal_is_minimal_at_one(self):
        for u in (0.7, 0.9, 1.1, 1.5):
            self.assertGreaterEqual(q.universal(u), 1.0)

    def test_scaled_substitution(self):
        # scaled(x) = x sqrt((1+x^2)/2), Eq. (130).
        self.assertAlmostEqual(q.scaled(1.0), 1.0, places=14)
        self.assertAlmostEqual(q.scaled(math.sqrt(3.0)), math.sqrt(6.0), places=14)

    def test_fig13_sigma_set(self):
        # For each prescribed sigma the Fig. 13 minimum is 1, located where
        # scaled(x) = sigma (u = Omega*/sigma = 1).
        for sigma in (0.32, 1.0, 3.2):
            xstar = _scaled_inv(sigma)
            self.assertAlmostEqual(q.fig13_curve(xstar, sigma), 1.0, places=12)
            self.assertAlmostEqual(q.scaled(xstar), sigma, places=12)
            # away from the minimum the curve is strictly above 1
            self.assertGreater(q.fig13_curve(xstar * 1.4, sigma), 1.0)

    def test_fig14_includes_018_over_sqrt_x(self):
        # Fig. 14 multiplies the Fig. 13 curve by 0.18/sqrt(x); sigma adds 0.56.
        for sigma in (0.32, 0.56, 1.0, 3.2):
            x = 1.3
            self.assertAlmostEqual(
                q.fig14_curve(x, sigma),
                q.fig13_curve(x, sigma) * 0.18 / math.sqrt(x),
                places=14,
            )
        # At x=1, sigma=1, Fig. 14 = 0.18 exactly.
        self.assertAlmostEqual(q.fig14_curve(1.0, 1.0), 0.18, places=14)

    def test_loss_curves_match_universal_shape(self):
        # At the optimal powers, the lossy SV/VO/conv curves equal mu times the
        # universal curve with sigma=1 (u = scaled(x)).
        cases = (
            ("sv", q.minimum("sv"), (S * EPS) ** 0.25),
            ("vo", q.minimum("vo"), EPS ** 0.25),
            ("conv", q.minimum("conv"), 1.0),
        )
        for mode, (mu, p), mu_ana in cases:
            self.assertAlmostEqual(mu, mu_ana, delta=0.005)
            # mu comes from the numerically optimized p; the exact analytic
            # mean mu_ana reproduces the shape to ~1e-9 (bisection precision).
            for x in (0.2, 0.5, 1.0, 2.0, 5.0):
                self.assertAlmostEqual(
                    q.noise(x, p, mode), mu_ana * q.fig13_curve(x, 1.0), delta=2e-6
                )


class TestMinimumTableII(unittest.TestCase):
    """Table II: numerically optimized mu and power vs the closed forms.

    Tolerances requested: mu within 0.005, p within 0.05.  The results at a
    fixed x=1 are listed separately (see ``fixed_x_one``).
    """

    CASES = {
        "conv": (1.0, 1.0),
        "si": (math.sqrt(S), 1.0),
        "vo": (EPS ** 0.25, 1.0 / math.sqrt(EPS)),
        "sv": ((S * EPS) ** 0.25, math.sqrt(S / EPS)),
    }

    def fixed_x_one(self, mode, p):
        """Fixed x=1 value, reported separately from the optimized minimum."""
        return q.noise(1.0, p, mode)

    def test_mu_and_p_vs_analytic(self):
        for mode, (mu_ana, p_ana) in self.CASES.items():
            mu, p = q.minimum(mode)
            self.assertAlmostEqual(mu, mu_ana, delta=0.005, msg=mode)
            self.assertAlmostEqual(p, p_ana, delta=0.05, msg=mode)

    def test_minimum_sits_at_x_equal_one(self):
        for mode in self.CASES:
            _, p = q.minimum(mode)
            xstar, _ = q._minimize_noise_over_x(p, mode, S, EPS)
            self.assertAlmostEqual(xstar, 1.0, delta=1e-3, msg=mode)

    def test_fixed_x_one_value_equals_minimum(self):
        # At the Table II power the minimum is placed at x=1, so the curve
        # value there coincides with mu (the optimized minimum).
        for mode in self.CASES:
            mu, p = q.minimum(mode)
            self.assertAlmostEqual(self.fixed_x_one(mode, p), mu, delta=1e-3, msg=mode)

    def test_table2_numeric_values(self):
        self.assertAlmostEqual(q.minimum("conv")[0], 1.0, delta=0.005)
        self.assertAlmostEqual(q.minimum("si")[0], math.sqrt(0.1), delta=0.005)
        self.assertAlmostEqual(q.minimum("vo")[0], 0.32, delta=0.005)
        self.assertAlmostEqual(q.minimum("sv")[0], 0.18, delta=0.005)

    def test_minimum_rejects_non_table2(self):
        with self.assertRaises(ValueError):
            q.minimum("fixed")
        with self.assertRaises(ValueError):
            q.minimum("conv", loss=0.0)


def _scaled_inv(sigma):
    """x such that scaled(x) = sigma (unique, monotone increasing)."""
    if sigma <= 0.0:
        raise ValueError(sigma)
    # scaled(x)^2 = x^2 (1 + x^2)/2 = t(1+t)/2 with t = x^2.
    t = (math.sqrt(1.0 + 8.0 * sigma * sigma) - 1.0) / 2.0
    return math.sqrt(t)


if __name__ == "__main__":
    unittest.main(verbosity=2)