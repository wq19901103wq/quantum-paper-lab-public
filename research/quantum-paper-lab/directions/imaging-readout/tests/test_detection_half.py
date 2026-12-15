"""Check the public input tables, alternative totals and two readout stages."""

import math
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_half as h


class TestDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.variance, cls.theory, cls.rows = h.run(h.HERE)

    def test_named_columns(self):
        table = h.read_table()
        self.assertEqual(len(table), 17 * 12)
        self.assertEqual(
            (table[20, "gns"]["fp"], table[20, "gns"]["fn"]), ("0.00878", "0.0130")
        )
        self.assertEqual(
            {r["variant"] for r in self.rows if r["plotted"]},
            {"gn_paper", "roi", "rl2", "sr_npr", "wiener10"},
        )
        self.assertTrue(
            all(
                r["source_fp"] == table[r["exposure_ms"], r["column"]]["fp"]
                for r in self.rows
            )
        )
        self.assertEqual(
            self.data["fill_50"]["source_comparison"]["pdf_within_width"], 80
        )

    def test_rounding_including_half_and_zero(self):
        n = np.array([1, 5, 8, 20, 5000, 79868, 80000, 88000])
        for value in ("0.2", "0.20", "0.0130", "0.000300", "0.0000251"):
            y = Fraction(value)
            half = Fraction(1, 2 * 10 ** len(value.split(".")[1]))
            self.assertEqual(
                h.possible_count(value, n).tolist(),
                [abs(Fraction(round(y * int(k)), int(k)) - y) <= half for k in n],
            )
        self.assertTrue(h.possible_count("0", n).all())
        self.assertTrue(h.possible_count("0.2", 20))
        self.assertFalse(h.possible_count("0.20", 8))

    def test_denominators(self):
        ds = self.data["denominator_check"]
        self.assertTrue(
            all(r["joint_candidates"] <= r["unplotted_candidates"] for r in ds)
        )
        self.assertEqual(
            [r["occupied_ranges"] for r in ds[-3:]],
            [[[80000, 80045]], [[79867, 79870]], [[79679, 79681]]],
        )
        self.assertFalse(ds[-1]["simulated_50"])
        self.assertEqual(self.data["fill_50"]["feasible_points"], 80)
        self.assertEqual(self.data["fill_55"]["feasible_points"], 69)

    def test_all_frames_and_corrupt_order(self):
        src = h.HERE / "frames.csv"
        frames = h.denominators(src)
        self.assertEqual(sum(int(n.sum()) for n in frames.values()), 1920000)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "frames.csv"
            lines = src.read_text().splitlines()
            lines[1], lines[2] = lines[2], lines[1]
            p.write_text("\n".join(lines))
            with self.assertRaisesRegex(ValueError, "ordering"):
                h.denominators(p)

    def test_cut_identity_and_feasibility(self):
        self.assertEqual(len(self.rows), 112)
        for r in self.rows:
            self.assertEqual(
                r["empirical_cut"], r["empty"] - r["fp_count"] + r["fn_count"]
            )
            self.assertEqual(r["empirical_fn"], r["fn_count"] / r["occupied"])
            self.assertEqual(r["empirical_fp"], r["fp_count"] / r["empty"])
            self.assertEqual(r["bound_joint"], int(r["admissible"] > 0))
            self.assertGreaterEqual(
                r["bound_joint"], max(r["gaussian_joint"], r["empirical_joint"])
            )
        self.assertEqual(self.data["fill_50"]["paired"]["gn_minus_sr_errors"], -49)

    def test_variances(self):
        self.assertEqual(len(self.variance), (14 + 7) * 24)
        for fill, expected in ((0.5, 60), (0.55, 46)):
            common = [
                r
                for r in self.variance
                if r["variant"] in h.VARIANTS and r["fill"] == fill
            ]
            self.assertEqual(len(common), 168)
            self.assertEqual(sum(r["within"] for r in common), expected)
        self.assertFalse(self.data["variance"]["complete_curves"])

    def test_conditional_theory(self):
        t, p = h.conditional_rates(2.0, 1.0, 1.0)
        self.assertAlmostEqual(t, 1.0)
        self.assertAlmostEqual(p["fp"], 0.15865525393145707)
        self.assertAlmostEqual(p["fn"], p["fp"])
        for r in self.theory:
            t, k = r["threshold"], r["photons"]
            a, b = r["v0"], r["v1"]
            self.assertAlmostEqual(
                t * t / a + math.log(a), (k - t) ** 2 / b + math.log(b), places=10
            )
            self.assertEqual(r["source_hit"], 1)
        self.assertEqual(len(self.theory), 54)
        self.assertEqual(self.data["figure5"]["visible_hits"], 47)
        self.assertEqual(self.data["figure5"]["camera_hits"], 0)
        self.assertFalse(self.data["paper_reproduced"])
