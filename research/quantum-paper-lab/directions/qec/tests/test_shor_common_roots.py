import json
from pathlib import Path
import sys
import unittest
from fractions import Fraction

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_common_roots as study
from cat_capacity import single_rate


class CommonThresholds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = json.loads((study.HERE / "sources.json").read_text())
        cls.data = study.compare(cls.inputs)

    def test_thresholds(self):
        rows = self.data["rows"]
        self.assertEqual([r["k"] for r in rows if r["minimum_gap"]], [6, 8, 9, 11, 13])
        self.assertEqual(
            [r["k"] for r in rows if not r["within_shor"]], [6, 8, 9, 11, 13]
        )
        self.assertEqual(sum(r["within_later"] for r in rows), 14)
        self.assertEqual(study.gaps(Fraction(81, 100), Fraction(810055, 10**6)), 0)
        for r in rows:
            self.assertLess(abs(single_rate(r["k"], r["root"])), 1e-13)

    def test_gain_and_signs(self):
        self.assertEqual(self.data["best_k"], 5)
        for key in ["absolute_pp", "relative_pct"]:
            self.assertLessEqual(abs(self.data[key] - 0.1), 0.05)
        self.assertEqual(
            [r["positive"] for r in self.data["rates"]],
            [False, False, False, True, False, True],
        )
        for row in self.data["rates"]:
            a, b = int(row["lower_scaled"]), int(row["upper_scaled"])
            self.assertLessEqual(a, b)
            self.assertGreater(a * b, 0)
            self.assertAlmostEqual(
                a / 10**80, single_rate(row["k"], float(row["f"])), places=13
            )

    def test_provenance(self):
        self.assertTrue(self.data["same_plot_commands"])
        self.assertEqual(len({r["figure_sha256"] for r in self.inputs}), 3)
        altered = [dict(r) for r in self.inputs]
        altered[0]["lines_105_to_4973_sha256"] = "changed"
        self.assertFalse(study.compare(altered)["same_plot_commands"])
        altered[0]["thresholds"] = ["0"] * 14
        with self.assertRaises(ValueError):
            study.compare(altered)
