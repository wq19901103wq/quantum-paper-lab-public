import csv
import math
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.special import ndtr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_background as db


class TestBackground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (db.BASE / "detection-background-20261216/comparison.csv").open() as f:
            cls.rows = list(csv.DictReader(f))

    def test_units(self):
        self.assertAlmostEqual(db.background(5, "fixed", 14.407), 0.017)
        self.assertAlmostEqual(db.background(5, "rate", 14.407), 0.00108)
        self.assertAlmostEqual(
            db.background(80, "fixed_dose", db.OPTICAL_RATE / 5), 0.056
        )
        with self.assertRaises(ValueError):
            db.background(80, "unknown", 230.0)

    def test_empty_nn_without_tabulation(self):
        with np.load(db.PSF, allow_pickle=False) as f:
            design = db.psf_design(f["psf81"])
        # With no sources all pixels have the same scalar information.
        c = np.linalg.inv(design.T @ design)[12, 12]
        for row in self.rows:
            if row["group"] != "NN":
                continue
            b = db.background(int(row["ms"]), row["mode"], float(row["photons"]))
            direct = c / db.scalar_information(b, epsilon=float(row["epsilon"]))[0]
            self.assertLess(abs(direct / float(row["empty_var"]) - 1), 1e-4)

    def test_gaussian_optimum(self):
        for r in self.rows:
            k, t, u, v = [
                float(r[x])
                for x in ("photons", "threshold", "empty_var", "occupied_var")
            ]
            self.assertTrue(0 < t < k)
            self.assertAlmostEqual(
                t * t / u + math.log(u), (k - t) ** 2 / v + math.log(v), places=8
            )
            self.assertAlmostEqual(
                float(r["fp"]) / ndtr(-t / math.sqrt(u)), 1.0, places=10
            )
            self.assertAlmostEqual(
                float(r["fn"]) / ndtr((t - k) / math.sqrt(v)), 1.0, places=10
            )

    def test_coverage(self):
        keys = {(r["epsilon"], r["mode"], r["group"], r["ms"]) for r in self.rows}
        self.assertEqual(len(keys), 2 * 4 * 3 * 12)
        self.assertEqual(len(self.rows), len(keys))
        for r in self.rows:
            if float(r["epsilon"]) == 1e-8 and r["mode"] == "fixed":
                for k in ("empty_var", "occupied_var"):
                    self.assertLess(
                        abs(float(r[k]) / float(r[k + "_paper"]) - 1), 0.001
                    )
                if int(r["ms"]) <= 40:
                    for kind in ("fp", "fn"):
                        dist = db.DECADE_PT * math.log10(
                            float(r[kind]) / float(r[kind + "_paper"])
                        )
                        self.assertLess(abs(dist), db.HALF_WIDTH_PT)

    def test_dose_conversion_and_precision(self):
        for eps in (1e-8, 1e-12):
            predicted = [
                r
                for r in self.rows
                if r["mode"] == "fixed_dose" and float(r["epsilon"]) == eps
            ]
            self.assertEqual(len(predicted), 36)
            for r in predicted:
                for k in ("empty_var", "occupied_var"):
                    self.assertLess(abs(float(r[k]) - float(r[k + "_paper"])), 0.005)
                if int(r["ms"]) <= 40:
                    for k in ("fp", "fn"):
                        self.assertLess(abs(float(r[k + "_pt"])), db.HALF_WIDTH_PT)
