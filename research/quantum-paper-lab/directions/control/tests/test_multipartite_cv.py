import csv
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import multipartite_cv as mcv
import numpy as np


class MultipartiteCV(unittest.TestCase):
    def test_closed_form_and_limits(self):
        for N in (2, 3, 4, 8, 20, 50):
            self.assertAlmostEqual(float(mcv.fidelity_n(N, 0.0)), 0.5, places=14)
            self.assertAlmostEqual(float(mcv.fidelity_n(N, 40.0)), 1.0, places=12)
            self.assertAlmostEqual(float(mcv.fidelity_one(N, 0.0)), 0.5, places=14)
            self.assertAlmostEqual(float(mcv.fidelity_one(N, 40.0)), 1/math.sqrt(2), places=12)
        # Tripartite equal-squeezing formula in the paper equals the N=3 general formula.
        r = np.linspace(0, 3, 101)
        f3 = ((1 + np.exp(-2*r))*(1 + 3/(2*np.exp(2*r) + np.exp(-2*r))))**-0.5
        np.testing.assert_allclose(mcv.fidelity_n(3, r), f3, atol=1e-15)

    def test_extrema_thresholds(self):
        self.assertEqual(mcv.extrema(26), ([], []))
        mx27, mn27 = mcv.extrema(27)
        self.assertEqual(len(mx27), 1)
        self.assertGreater(mn27[0][1], 0.5)
        mx30, mn30 = mcv.extrema(30)
        self.assertEqual(len(mx30), 1)
        self.assertLess(mn30[0][1], 0.5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            r = mcv.run(out)
            self.assertTrue(r["paper_reproduced"])
            self.assertEqual(len(r["curve_stats"]), 12)
            for s in r["curve_stats"]:
                self.assertLess(s["max_abs"], 2e-5)
            with out.with_name("curves.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 357)


if __name__ == "__main__":
    unittest.main()
