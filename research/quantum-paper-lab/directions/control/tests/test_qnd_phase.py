"""Tests for scripts/qnd_phase.py.

Independent verification of the Fig. 4 fixed-angle (dashed) curve reading of
Kimble-Levin-Matsko-Thorne-Vyatchanin, PRD 65 022002 (2002)
[arXiv:gr-qc/0008026v2]: comparing different *writings of the angle* inside
the Eq. (52) model against the same 101 archived vertices with the same 3 %
amplitude tolerance.

The tests assert the quantitative claims of the analysis without re-running
the qnd-fixed covariance search:

  * the three writings of Eq. (52) (direct / rotated / multiplier) coincide
    to machine precision on every archived vertex and match the qnd-optics
    'fixed' implementation;
  * paper scheme closed forms hold at x = 1 (si -> sqrt(s), vo -> 1/sqrt(2),
    sv -> sqrt(s/2));
  * the fixed-angle curve that best reproduces the paper under the paper's own
    Eq. (52) reaches 27.48 % max deviation (14/101 pass), the beta angle-
    approximation 45.33 % (26/101 pass);
  * the two complementary angle readings (beta and pi/2 - beta) coincide;
  * an end-to-end run writes metrics.json and a 101x15 comparison.csv.

Run from the ``control`` directory::

    python3 -B -m unittest discover -s tests -p test_qnd_phase.py
"""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import qnd_phase as qp


def _points():
    ref = Path(__file__).resolve().parents[1] / \
        "results/qnd-optics-20261215/reference.csv"
    return qp.load_fixed(ref)


class Eq52WritingsTest(unittest.TestCase):
    def test_three_writings_agree_machine_precision(self):
        pts = _points()
        self.assertEqual(len(pts), 101)
        for x, _ in pts:
            K = qp.Kc(x)
            vs = [qp.math.sqrt(w(K)) / x for w in
                  (qp.W_eq52_direct, qp.W_eq52_rotated, qp.W_eq52_multiplier)]
            base = max(vs)
            for v in vs:
                self.assertLessEqual(abs(v - base) / base, 1e-12,
                                     msg="x=%r v=%r base=%r" % (x, v, base))

    def test_eq52_matches_qnd_optics_fixed(self):
        # The qnd-optics implementation (fig4_curve, mode='fixed') is the
        # archived reference implementation of the same Eq. (52) formula.
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                                   "scripts"))
            import qnd_optics as qo
        except Exception:  # pragma: no cover
            self.skipTest("qnd_optics not importable")
        for x in (0.2, 0.5, 1.0, 1.4054441968, 3.0, 10.0):
            with self.subTest(x=x):
                a = qp.math.sqrt(qp.W_eq52_direct(qp.Kc(x))) / x
                b = qo.fig4_curve(x, "fixed", p=1, s=qp.S_DEFAULT)
                self.assertAlmostEqual(a, b, places=12)

    def test_multiplier_matches_direct_closed_form_at_K1(self):
        self.assertAlmostEqual(qp.W_eq52_direct(1.0), qp.S_DEFAULT, places=14)
        self.assertAlmostEqual(qp.W_eq52_multiplier(1.0), qp.S_DEFAULT,
                               places=14)


class PaperSchemeValuesTest(unittest.TestCase):
    def test_x1_amplitude_values(self):
        # At x=1, K=2/(1*2)=1.  Closed forms: si -> sqrt(s), vo -> 1/sqrt(2)
        # and sv -> sqrt(s/2) for the amplitude ratio.
        s = qp.S_DEFAULT
        self.assertEqual(qp.Kc(1.0), 1.0)
        self.assertAlmostEqual(
            qp.math.sqrt(s * (1.0 / qp.Kc(1.0) + qp.Kc(1.0)) / 2.0) / 1.0,
            qp.math.sqrt(s), places=14)
        self.assertAlmostEqual(
            qp.math.sqrt(1.0 / (2.0 * qp.Kc(1.0))) / 1.0,
            1.0 / qp.math.sqrt(2.0), places=14)
        self.assertAlmostEqual(
            qp.math.sqrt(s / (2.0 * qp.Kc(1.0))) / 1.0,
            qp.math.sqrt(s / 2.0), places=14)

    def test_covariance_determinant_pure_squeezed(self):
        for lam in (0.0, qp.math.pi / 4.0, -qp.math.pi / 4.0,
                    qp.math.pi / 2.0, 0.7):
            a, b, g = qp.cov_from_squeeze(lam)
            self.assertAlmostEqual(a * b - g * g, 1.0, places=14, msg=lam)
            self.assertGreater(a, 0.0)
            self.assertGreater(b, 0.0)

    def test_nondefault_noise(self):
        for k in (.3, 1., 4.):
            for s in (.04, .5, 1.):
                direct = qp.W_eq52_direct(k, s=s)
                self.assertAlmostEqual(qp.W_eq52_rotated(k, s=s), direct, places=12)
                self.assertAlmostEqual(qp.W_eq52_multiplier(k, s=s), direct, places=12)

    def test_sign_convention_local_paper(self):
        # Paper SI optimum is printed lambda = -Phi; after lambda_local =
        # -lambda_paper it is local +Phi.  Both give the identical closed form
        # W = s(1/K+K)/2 when handled through the covariance model.
        pts = _points()
        for x, _ in pts:
            K = qp.Kc(x)
            Phi = qp.arccot(K)
            a, b, g = qp.cov_from_squeeze(Phi)
            w = (a * K * K - 2.0 * g * K + b) / (2.0 * K)
            self.assertAlmostEqual(
                w, qp.S_DEFAULT * (1.0 / K + K) / 2.0, places=9, msg=x)


class SchemeStatsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pts = _points()
        cls.results = {}
        for name, basis, model, amp in qp._schemes():
            cls.results[name] = qp.evaluate(cls.pts, amp)

    def test_eq52_baseline_stats(self):
        r = self.results["eq52_direct"]
        self.assertEqual(r["pass_3pct"], 14)
        self.assertAlmostEqual(r["max_rel_error"], 0.274767808503, places=11)
        self.assertAlmostEqual(r["worst_point"]["x"], 1.4054441968, places=6)
        # worst-point values from the archived vertices
        x, y = r["worst_point"]["x"], r["worst_point"]["paper"]
        K = qp.Kc(x)
        mod = qp.math.sqrt(qp.W_eq52_direct(K)) / x
        self.assertAlmostEqual(mod, r["worst_point"]["model"], places=12)
        self.assertAlmostEqual(y, 1.0183809459, places=7)

    def test_rot_angle_beta_stats(self):
        r = self.results["rot_angle_beta"]
        self.assertEqual(r["pass_3pct"], 26)
        self.assertAlmostEqual(r["max_rel_error"], 0.453289088948, places=11)
        r2 = self.results["rot_angle_beta_comp"]
        self.assertEqual(r2["pass_3pct"], r["pass_3pct"])
        self.assertAlmostEqual(r2["max_rel_error"], r["max_rel_error"],
                               places=12)

    def test_complement_angle_identity(self):
        # sin(2Phi) = sin(2(pi/2-Phi)): replacing Phi by beta = arctan x or by
        # pi/2-beta gives the identical curve pointwise.
        amp_a = [a for n, _, _, a in qp._schemes() if n == "rot_angle_beta"][0]
        amp_b = [a for n, _, _, a in qp._schemes() if
                 n == "rot_angle_beta_comp"][0]
        d = qp.max_pair_difference(self.pts, amp_a, amp_b)
        self.assertLessEqual(d, 1e-12)

    def test_none_within_tolerance(self):
        for name, r in self.results.items():
            with self.subTest(scheme=name):
                self.assertGreater(r["max_rel_error"], qp.TOL,
                                   msg="%s passed the 3%% tolerance" % name)


class EndToEndTest(unittest.TestCase):
    def test_run_writes_metrics_and_long_csv(self):
        ref = Path(__file__).resolve().parents[1] / \
            "results/qnd-optics-20261215/reference.csv"
        with tempfile.TemporaryDirectory() as td:
            qp.main(["--outdir", td, "--reference", str(ref)])
            mpath = Path(td) / "metrics.json"
            cpath = Path(td) / "comparison.csv"
            self.assertTrue(mpath.exists())
            self.assertTrue(cpath.exists())
            with open(mpath) as f:
                m = json.load(f)
            self.assertEqual(m["point_count"], 101)
            self.assertEqual(m["schemes"]["eq52_direct"]["pass_3pct"], 14)
            self.assertEqual(len(m["schemes"]), 15)
            self.assertIn("reading_baseline", m)
            self.assertLessEqual(m["eq52_writings"]
                                 ["max_relative_spread_across_writings"], 1e-12)
            with open(cpath) as f:
                rows = list(csv.reader(f))
            self.assertEqual(len(rows), 1 + 101 * 15)
            header = rows[0]
            self.assertIn("key", header)
            self.assertIn("basis", header)
            self.assertIn("model", header)
            # all 15 schemes present for the first vertex
            keys = {r[4] for r in rows[1:101 * 15 + 1]}
            self.assertEqual(len(keys), 15)


if __name__ == "__main__":
    unittest.main()
