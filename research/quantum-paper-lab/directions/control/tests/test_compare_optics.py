"""Exercise both comparisons with the bundled, unadjusted paper coordinates."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import boozer_laser
import compare_optics as cmp
import qnd_optics
from read_optics_curves import full_scale, extract


def reference(paper):
    return cmp.read_curves(ROOT / "results" / cmp.FOLDERS[paper] / "reference.csv")


class CurveTests(unittest.TestCase):
    def test_fixed_angle_in_quadrature_basis(self):
        # Rotate the two principal variances directly instead of using cosh/sinh.
        s = .1
        for x, _ in reference("qnd")["4"]["fixed"]:
            k = 2 / (x*x*(1+x*x))
            power = (s*(k+1)**2 + (k-1)**2/s) / (4*k*x*x)
            self.assertAlmostEqual(qnd_optics.fig4_curve(x, "fixed")**2 / power, 1., places=12)

    def test_qnd_table_filters_and_outliers(self):
        with tempfile.TemporaryDirectory() as out:
            m, rows = cmp.compare("qnd", qnd_optics, reference("qnd"), Path(out))
        self.assertEqual((m["table_passed"], m["phase_count"]), (4, 3030))
        self.assertLessEqual(m["max_angle_error_rad"], 1e-11)
        self.assertEqual((m["points_passed"], len(rows)), (1173, 1260))
        self.assertEqual({r[:2] for r in rows if not r[-1]}, {("4", "fixed")})
        for fig, _, _, ref, y, _, _, tol, passed in rows:
            limit = .02 if fig == "10" else .03
            self.assertEqual(tol, limit)
            self.assertEqual(passed, abs(y-ref) <= limit * (1 if fig == "10" else abs(ref)))

    def test_reject_unrecognized_pdf_before_reading_paths(self):
        with self.assertRaises(ValueError):
            list(extract("qnd", Path(__file__)))

    def test_axis_scales(self):
        self.assertAlmostEqual(full_scale("8d"), 20, delta=.2)
        self.assertAlmostEqual(full_scale("10"), .091, delta=.001)


class LaserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as out:
            cls.m, cls.rows = cmp.compare("boozer", boozer_laser, reference("boozer"), Path(out))
            with (Path(out) / "detuning.csv").open() as f:
                cls.scan = list(csv.DictReader(f))

    def test_semiclassical_no_extrapolation(self):
        missing = [(r[0], r[1], r[2]) for r in self.rows if r[3] is None]
        self.assertEqual(missing, [(fig, "semiclassical", i) for fig in ("7a", "8a")
                                   for i in (15, 20, 25, 30, 35, 40, 45, 48)])
        self.assertTrue(all(r[-1] is None for r in self.rows if r[3] is None))

    def test_nominal_and_diagnostic_rates_separate(self):
        self.assertLessEqual(self.m["max_change_8_10"], 1e-6)
        self.assertLess(self.m["max_residual"], 1e-12)
        self.assertEqual((self.m["points_passed"], self.m["point_count"]), (192, 244))
        self.assertEqual(self.m["panels"]["8d"]["passed"], 0)
        self.assertEqual(self.m["post_hoc"], dict(count=244, kappa4_passed=244, printed_n0_passed=193))
        for fig, _, _, ref, y, _, _, tol, passed in self.rows:
            if ref is not None:
                self.assertEqual(tol, .02)
                self.assertEqual(passed, abs(y-ref) <= .02 * full_scale(fig))

    def test_detuning_grid_and_doublet(self):
        self.assertEqual(len(self.scan), 4*3*19)
        for key, count in (("eq1_4.2", 12), ("eq1_4.0", 13),
                           ("co_shift_4.2", 46), ("co_shift_4.0", 57)):
            case = self.m["fig10"][key]
            self.assertEqual((case["passed"], case["count"]), (count, 57))
            self.assertLessEqual(case["max_change_8_10"], 1e-6)
            n = {int(r["pump_MHz"]): float(r["n"]) for r in self.scan
                 if r["I3"] == "1" and r["mode"]+"_"+r["kappa_MHz"] == key}
            for x in range(0, 37, 4):
                self.assertAlmostEqual(n[x], n[-x], places=12)
            if key.startswith("co_shift"):
                self.assertGreater(n[16], max(n[0], n[12], n[20]))


if __name__ == "__main__":
    unittest.main()
