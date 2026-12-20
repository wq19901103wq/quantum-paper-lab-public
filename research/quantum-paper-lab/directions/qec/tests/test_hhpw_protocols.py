import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import hhpw_protocols as hhpw
import numpy as np


class HHPW(unittest.TestCase):
    def test_inner_code_weights(self):
        self.assertEqual(hhpw.dual_low_weight(hhpw.STEANE, 7, 3)[3], 7)
        self.assertEqual(hhpw.dual_low_weight(hhpw.COLOR17, 17, 5)[5], 51)
        self.assertEqual(hhpw.dual_low_weight(hhpw.CODE21, 21, 5)[5], 21)
        self.assertEqual(hhpw.golay_23_weight7(), 253)
        info = hhpw.h_code16_prefactors()
        self.assertEqual(info["weight4"], 140)
        self.assertEqual(info["classes"], 35)
        self.assertEqual(info["stages"], [500, 724, 1044])

    def test_steane_zero_noise_and_limit(self):
        rng = np.random.default_rng(7)
        err, acc = hhpw.simulate_steane_batch(0.0, 64, rng)
        np.testing.assert_allclose(err, 0.0, atol=1e-14)
        np.testing.assert_allclose(acc, 1.0, atol=1e-12)
        theta = 0.15
        eps = 0.5 - math.sin(theta)/(2*theta)
        err, _ = hhpw.simulate_steane_batch(theta, 5000, rng)
        ratio = float(np.mean(err)) / (35*eps**3)
        self.assertLess(abs(ratio - 1.0), 0.08)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            r = hhpw.run(out, samples=4000)
            self.assertFalse(r["paper_reproduced"])
            self.assertEqual(r["protocols"][2]["computed_C"], r["inner_codes"]["bk_c3"])
            self.assertIn("paper_d", r["protocols"][0])
            self.assertEqual(len(r["protocols"]), 9)
            for row in r["protocols"]:
                self.assertTrue(row["passed"], row)
                self.assertEqual(row["rounded_C"], float(f"{row['computed_C']:.2g}"))
            self.assertTrue(r["monte_carlo_consistent"])
            with out.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([row["protocol"] for row in rows],
                             ["4", "7", "15", "16", "17", "20", "21", "22", "23"])


if __name__ == "__main__":
    unittest.main()
