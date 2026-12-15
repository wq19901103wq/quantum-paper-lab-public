"""Verify Fig. 4 normalisation, the minimum and the tracking-interval test."""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import qnd_spectrum as qs


def _points():
    ref = Path(__file__).resolve().parents[1] / \
        "results/qnd-optics-20261215/reference.csv"
    return qs.load_fixed(ref)


def _reference():
    return Path(__file__).resolve().parents[1] / \
        "results/qnd-optics-20261215/reference.csv"


class TheoryTest(unittest.TestCase):
    def test_Kc_at_x1(self):
        self.assertAlmostEqual(qs.Kc(1.0), 1.0, places=14)

    def test_W_eq52_at_K1_is_s(self):
        self.assertAlmostEqual(qs.W_eq52(1.0), qs.S_DEFAULT, places=14)

    def test_A_eq52_reference_depth(self):
        self.assertAlmostEqual(qs.A_eq52(1.0), math.sqrt(qs.S_DEFAULT),
                               places=14)

    def test_two_term_expansion(self):
        # (s+1/s)(K+1/K)/4 + (s-1/s)/2 is algebraically Eq. (52).
        for K in (0.3, 1.0, 4.0):
            left = (qs.S_PLUS_1S * (K + 1.0 / K) / 4.0
                    + (qs.S_DEFAULT - 1.0 / qs.S_DEFAULT) / 2.0)
            with self.subTest(K=K):
                self.assertAlmostEqual(left, qs.W_eq52(K), places=12)

    def test_K_power_pole_values(self):
        self.assertAlmostEqual(qs.K_power(1.0, 2, 1), 1.0, places=14)
        self.assertAlmostEqual(qs.K_pole(1.0, 2.0), 1.6, places=14)
        self.assertAlmostEqual(qs.K_pole(1.0, 0.5), 0.4, places=14)


class BaselineStatsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pts = _points()
        cls.results = {}
        for name, basis, model, amp in qs._candidates():
            cls.results[name] = qs.evaluate(cls.pts, amp)

    def test_reference_sha256(self):
        self.assertEqual(qs.sha256_of(_reference()), qs.REFERENCE_SHA256)

    def test_eq52_baseline_stats(self):
        r = self.results["eq52"]
        self.assertEqual(r["pass_3pct"], 14)
        self.assertAlmostEqual(r["max_rel_error"], 0.274767808502711,
                               places=11)
        self.assertAlmostEqual(r["mean_rel_error"], 0.187535249749557,
                               places=11)
        w = r["worst_point"]
        self.assertAlmostEqual(w["x"], 1.40544419675643, places=6)
        self.assertAlmostEqual(w["paper"], 1.0183809458639552, places=7)
        self.assertAlmostEqual(w["model"], 1.298199246579912, places=9)

    def test_eq52_worst_point_is_that_xs_eq52_value(self):
        # The worst point is exactly the closed form at that x, so the model
        # value is recoverable from K and the Eq. (52) writing.
        w = self.results["eq52"]["worst_point"]
        K = qs.Kc(w["x"])
        self.assertAlmostEqual(math.sqrt(qs.W_eq52(K)) / w["x"], w["model"],
                               places=12)

    def test_no_candidate_within_tolerance(self):
        for name, r in self.results.items():
            with self.subTest(candidate=name):
                self.assertGreater(r["max_rel_error"], qs.TOL,
                                   msg="%s passed the 3%% tolerance" % name)


class PowerLawTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pl = qs.analyze(_points())

    def test_paper_slopes(self):
        pl = self.pl
        self.assertAlmostEqual(pl["paper_slope_high"], 1.00972306419995,
                               places=9)
        self.assertAlmostEqual(pl["paper_slope_low"], -2.71105038060626,
                               places=6)
        # Eq. (52) model slopes stay close to the same two-part law.
        self.assertAlmostEqual(pl["eq52_slope_high"], 0.978415242874934,
                               places=9)
        self.assertAlmostEqual(pl["eq52_slope_low"], -2.64036241672904,
                               places=6)
        self.assertEqual(pl["asymptotic_low_power"], -2.0)
        self.assertEqual(pl["asymptotic_high_power"], 1.0)

    def test_minimum_after_normalisation(self):
        pl = self.pl
        self.assertAlmostEqual(pl["paper_minimum"]["x"], 1.01008831669165,
                               places=6)
        self.assertAlmostEqual(pl["paper_minimum"]["amp"], 0.318606859185949,
                               places=9)
        minimum = pl["eq52_minimum_analytic"]
        x = minimum["x"]
        self.assertAlmostEqual(x, 1.004419798022, places=10)
        self.assertLess(minimum["amp"], qs.A_eq52(1.))
        for step in (-1e-5, 1e-5):
            self.assertLess(minimum["amp"], qs.A_eq52(x + step))

    def test_disjoint_tracking_intervals(self):
        constraint = self.pl["tracking_interval"]
        self.assertFalse(constraint["feasible"])
        self.assertGreater(constraint["lower"], constraint["upper"])
        for x,y in _points():
            lo,hi = qs.tracking_interval(x,y)
            for t in (lo,hi,(lo+hi)/2):
                self.assertLessEqual(abs(qs.angle_track(x,t)/y-1), qs.TOL+1e-12)
            if lo > 0:
                self.assertGreater(qs.angle_track(x,lo-1e-6), y*(1+qs.TOL))
            if hi < 1:
                self.assertLess(qs.angle_track(x,hi+1e-6), y*(1-qs.TOL))

    def test_fixed_conv_ratio_shows_reduced_wings(self):
        pl = self.pl
        self.assertAlmostEqual(pl["fixed_conv_ratio_paper_highfreq"],
                               1.88793049229881, places=9)
        self.assertAlmostEqual(pl["fixed_conv_ratio_eq52_highfreq"],
                               2.24679623065034, places=9)
        self.assertAlmostEqual(pl["inferred_effective_s_highfreq"],
                               0.143155570752609, places=9)
        self.assertGreater(pl["inferred_effective_s_highfreq"], qs.S_DEFAULT)


class CrossConstraintsTest(unittest.TestCase):
    def test_sql_curve_is_1_over_x(self):
        self.assertLessEqual(qs.sql_check(), 2.0e-4)

    def test_other_curves_within_tolerance(self):
        base = qs.reading_baseline(_reference().parent / "comparison.csv")
        self.assertIsNotNone(base)
        for curve in ("conv", "si", "vo", "sv"):
            with self.subTest(curve=curve):
                self.assertLessEqual(base[curve], 0.03)
        self.assertLessEqual(base.get("SQL", 1.0), 2.0e-4)


class CandidateStatsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pts = _points()
        cls.results = {}
        for name, basis, model, amp in qs._candidates():
            cls.results[name] = qs.evaluate(cls.pts, amp)

    def test_angle_track_0p225_diagnostic(self):
        r = self.results["angle_track_0p225"]
        self.assertEqual(r["pass_3pct"], 99)
        self.assertAlmostEqual(r["max_rel_error"], 0.0441396732486356,
                               places=9)
        self.assertAlmostEqual(r["worst_point"]["x"], 0.404369484728848,
                               places=6)

    def test_angle_track_0p200_diagnostic(self):
        r = self.results["angle_track_0p200"]
        self.assertEqual(r["pass_3pct"], 77)
        self.assertAlmostEqual(r["max_rel_error"], 0.0474666231781838,
                               places=9)

    def test_tt_asym_s_unphysical_diagnostic(self):
        r = self.results["tt_asym_s"]
        self.assertEqual(r["pass_3pct"], 69)
        self.assertAlmostEqual(r["max_rel_error"], 0.081029021492938,
                               places=9)

    def test_p_1p5(self):
        r = self.results["p_1p5"]
        self.assertEqual(r["pass_3pct"], 70)
        self.assertAlmostEqual(r["max_rel_error"], 1.53804701411689,
                               places=9)


class EndToEndTest(unittest.TestCase):
    def test_run_writes_metrics_and_csv(self):
        with tempfile.TemporaryDirectory() as td:
            qs.main(["--output", td + "/metrics.json"])
            mpath = Path(td) / "metrics.json"
            cpath = Path(td) / "comparison.csv"
            self.assertTrue(mpath.exists())
            self.assertTrue(cpath.exists())

            with open(mpath) as f:
                m = json.load(f)
            self.assertEqual(m["point_count"], 101)
            self.assertEqual(m["candidates"]["eq52"]["pass_3pct"], 14)
            self.assertEqual(len(m["candidates"]), 19)
            self.assertTrue(m["conclusion"]["none_within_tolerance"])
            self.assertIn("power_law", m)
            self.assertIn("protocol", m)
            self.assertIn("rerun", m)

            raw = mpath.read_bytes()
            self.assertNotIn(b"\r\n", raw)        # LF line endings
            self.assertNotIn(b"2026-", raw)       # no timestamps
            self.assertNotIn(b"/private/", raw)   # no system paths
            self.assertNotIn(b"mac-check", raw)

            cbytes = cpath.read_bytes()
            self.assertNotIn(b"\r\n", cbytes)
            with open(cpath, newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(len(rows), 1 + 101 * 19)
            header = rows[0]
            self.assertIn("candidate", header)
            self.assertIn("simulation", header)
            self.assertIn("pass_3pct", header)
            self.assertEqual(len({r[2] for r in rows[1:]}), 19)


if __name__ == "__main__":
    unittest.main()
