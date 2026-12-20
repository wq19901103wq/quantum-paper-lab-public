"""Checks on the portable statistics without MLflow, PyTorch or the source data."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import numpy as np

path = Path(__file__).resolve().parents[1]/"scripts/ensemble_selection.py"
spec = importlib.util.spec_from_file_location("selection", path)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class SelectionTests(unittest.TestCase):
    def test_recompute_and_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            result = s.evaluate(s.ROOT, out)
            stored = s.read(s.ROOT/"metrics.json")
            self.assertFalse(result["paper_reproduced"])
            for name in ("estimates", "posteriors", "panels"):
                self.assertTrue(out.with_name(name+".csv").is_file())
            self.assertEqual(len(result["budgets"]), 9)
            for key, row in result["primary"].items():
                for m in s.MODELS:
                    expected = np.mean([row[str(seed)][m]["rmse"] for seed in s.SEEDS if row[str(seed)][m]])
                    self.assertAlmostEqual(expected, stored["primary"][key]["across_seeds"][m]["mean"])
            self.assertEqual(result["posterior"]["author"]["first"]["fig9"]["within"], 40)
            self.assertEqual(result["posterior"]["author"]["calibration"]["readable"], 38)

    def test_keep_stopping_point_and_all_members(self):
        study = s.read(s.ROOT/"search.json")["studies"]["clean-260121"]
        self.assertEqual(s.budget(study)["winner"], 16)
        study["winner"] = 1
        with self.assertRaises(AssertionError):
            s.budget(study)
        study["winner"] = 16
        study["members"].pop(0)
        with self.assertRaises(AssertionError):
            s.budget(study)

    def test_failure_is_not_a_nine_member_result(self):
        report = s.read(s.ROOT/"metrics.json")
        f = report["primary"]["feature"]
        self.assertIsNone(f["260122"]["ensemble"])
        self.assertEqual(f["across_seeds"]["ensemble"]["completed"], 2)
        self.assertEqual(f["across_seeds"]["single"]["completed"], 3)
        self.assertEqual(report["budgets"]["feature-260122"]["completed_members"], 9)

    def test_zero_and_occlusion_are_missing(self):
        markers = s.read(s.ROOT/"markers.json")
        with np.load(s.ROOT/"author.npz") as data:
            summary, detail = s.posterior_metrics(data, markers, data["crb"])
            np.testing.assert_array_equal(np.flatnonzero(np.isnan(detail["calibration_fig10_px"])), [0,20])
            self.assertTrue(np.isnan(detail["first_fig10_px"][0]))
            self.assertEqual(summary["first"]["fig10"]["within"], 38)
            self.assertEqual(summary["calibration"]["within"], 36)
            self.assertEqual(summary["calibration_adjacent"]["readable"], 37)
            self.assertAlmostEqual(summary["fig8"], .986933, places=6)
            p = np.linspace(.01, .99, 10)
            self.assertAlmostEqual(detail["calibration"][1],
                                   np.linalg.norm(data["counts"][1]/10000-p)/np.sqrt(10))

    def test_rmse_includes_bias(self):
        log, ref = s.reference("label")
        row, _ = s.model_metrics(ref, log, ref)
        self.assertEqual(row["single"]["below_052"], 39)
        ref["single_rmse"] = np.sqrt(ref["single_variance"])
        with self.assertRaises(AssertionError):
            s.model_metrics(ref, log, ref)

    def test_mass_and_failure(self):
        mass = s.read(s.ROOT/"grid-mass.json")
        self.assertAlmostEqual(mass["author"]["grid_mass"], 1.)
        bad = mass["clean-260121"]
        self.assertAlmostEqual(bad["grid_mass"], .9)
        self.assertAlmostEqual(bad["original_integral"], bad["normalized"]*np.sqrt(.9), places=6)
        self.assertGreater(s.read(s.ROOT/"native-validation.json")["clean-260121"][0]["native_rmse"], 1e6)
        self.assertLess(max(m["max_normalized_difference"] for m in mass.values()), 2e-6)

    def test_version_map(self):
        rgb = s.read(s.ROOT/"markers.json")["rgb_sha256"]
        for old, new in [(6,6), (8,8), (10,10), (12,12), (20,26), (22,28),
                         (24,32), (26,34), (28,36), (30,38)]:
            self.assertEqual(rgb["v3"][str(old)], rgb["v4"][str(new)])
        self.assertNotEqual(rgb["v3"]["4"], rgb["v4"]["4"])


if __name__ == "__main__":
    unittest.main()
