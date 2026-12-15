import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_ellipses as q


class EllipsesTests(unittest.TestCase):
    def test_closed_form_and_stable_limits(self):
        self.assertAlmostEqual(q.k_of_x(1.0), 1.0)
        expected = {"fig5": 1.0, "fig6": 0.1, "fig7": 0.5, "fig8": 0.5, "fig9": 0.05}
        for name, value in expected.items():
            ev = q.evaluate(name, 1.0)
            self.assertAlmostEqual(ev["spec"], value, places=14)
            self.assertAlmostEqual(ev["spec_sample"], value, places=13)
            self.assertAlmostEqual(ev["lmin"] * ev["lmax"], 1.0, places=13)
        for k in (1e-6, 1e-3, 1.0, 1e2, 1e6):
            self.assertGreater(q.arccot(k), q.minor_axis_angle(k))
        lmin, lmax, _ = q.principal((1.0, -1e6, 1.0 + 1e12), 1.0)
        self.assertGreater(lmin, 0.0)
        self.assertAlmostEqual(lmin * lmax, 1.0, places=12)

    def test_run_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "replay" / "qnd-ellipses" / "metrics.json"
            result = q.main(out)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_name("comparison.csv").exists())
            with out.with_name("comparison.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 7)
        self.assertEqual(result["scope"]["vertices"], 117)
        self.assertEqual(set(result["schemes"]), set(q.FIGURES))
        for name, s in result["schemes"].items():
            self.assertEqual(s["formula"], q.FORMULAS[name])
            for key in (
                "max_cov_formula",
                "max_sample_formula",
                "max_paths_spectrum",
                "max_paths_frob",
                "max_eig_min",
                "max_eig_max",
                "max_axis",
            ):
                self.assertLess(s[key], 1e-9, (name, key, s[key]))
            self.assertLess(abs(s["ref"]["delta"]), 1e-9)
            self.assertGreater(s["ref"]["spectrum"], 0.0)
        geo = result["fig7_geometry"]
        self.assertTrue(geo["all_positive"])
        self.assertGreater(geo["min_gap"], 0.0)
        self.assertLess(geo["minor_axis_vs_phi_max_rad"], 1e-9)
        gaps = [x["gap"] for x in geo["large_K"]]
        self.assertEqual(gaps, sorted(gaps, reverse=True))
        limits = [row["k3_gap"] for row in geo["large_K"]]
        self.assertTrue(0.95 < limits[0] < 1.0)
        self.assertTrue(0.999 < limits[1] < 1.0)
        self.assertTrue(0.99999 < limits[2] < 1.0)
        iis = result["iis_vs_fig7"]
        self.assertLess(iis["same_spectrum_max_rel"], 1e-9)
        self.assertGreater(iis["ellipse_ref_frobenius"], 1.0)
        self.assertEqual(iis["ref_fig8_lambda"], [1.0, 1.0])
        self.assertGreater(iis["ref_fig7_lambda"][1], 2.0)
        for c in result["negative_controls"].values():
            self.assertEqual(c["within_tol"], 0)
            self.assertGreater(c["max_rel_to_fig7"], 1.0)
        hp = result["high_precision"]
        self.assertLess(hp["max_rel_eigenvalue"], 1e-9)
        self.assertLess(hp["max_rel_spectrum"], 1e-9)

    def test_fig7_geometry_identity(self):
        # Exact comparison tan(Phi)=1/K > tan(phi)=2/(sqrt(K^2+4)+K).
        for x in (0.4043525329557452, 0.8, 1.0, 2.5, 10.070501630441523):
            k = q.k_of_x(x)
            phi = q.minor_axis_angle(k)
            self.assertAlmostEqual(
                math.tan(phi), 2.0 / (math.hypot(k, 2.0) + k), places=12
            )
            self.assertGreater(1.0 / k, math.tan(phi))
        self.assertAlmostEqual(
            q.arccot(1000.0) - q.minor_axis_angle(1000.0), 1e-9, places=12
        )


if __name__ == "__main__":
    unittest.main()
