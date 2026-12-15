import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import ed8a_correlated as e
import ed8a_vector as vector


class TestED8a(unittest.TestCase):
    def test_paired(self):
        p = e.paired([7, 2, 1, 1], 11)
        self.assertEqual((p["standard"], p["correlated"]), (3, 2))
        self.assertAlmostEqual(p["matched_delta"], -1/11)
        self.assertEqual(e.paired([8, 0, 0, 3], 11)["matched_delta95"], [0, 0])
        for counts in ([2, -1, 9, 1], [1, 1, 9], [2, 1, 10, 0]):
            with self.assertRaises(ValueError):
                e.paired(counts, 11)

    def test_axes(self):
        self.assertAlmostEqual(vector.calibrate(range(6), 4, 1.5)(3), 2.5)
        for ticks in (range(5), [1, 2, 3, 4, 5, 6.1]):
            with self.assertRaises(ValueError):
                vector.calibrate(ticks, 1, 20)

    def test_grid(self):
        record = dict(distance=3, rounds=2)
        for records in ([], [record]*2):
            with self.assertRaises(ValueError):
                e.index(records, {(3, 2)})

    def test_full_table(self):
        metrics, rows = e.compare()
        self.assertEqual(len(rows), 60)
        self.assertLess(metrics["max_center_difference"], .001)
        self.assertEqual(sum(r["window_lo"] is not None for r in rows), 6)
        self.assertEqual(metrics["stats"]["standard"]["hits"], 2)
        self.assertEqual(metrics["shots"], 16_000_000)
        self.assertEqual(metrics["initial_idle"]["shots"], 5_600_000)
        self.assertEqual(sum(x['initial_idle'] is not None for x in rows), 9)
        self.assertEqual(sum(p["november_shots"] for p in metrics["points"]), 25_600_000)
        for mode in e.MODES:
            vals = {}
            for p in metrics["points"]:
                n = p["rounds"]
                prob = p[mode]["errors"]/p[mode]["shots"]
                vals[p["distance"], n] = (1-(1-2*prob)**(1/n))/2
            for r in rows:
                d, n = r["distance"], r["rounds"]
                self.assertAlmostEqual(r[mode], vals[d, n]/vals[d+2, n], places=10)
                self.assertTrue(math.isfinite(r[mode+"_se"]))

    def test_paper_endpoints(self):
        metrics, _ = e.compare()
        self.assertAlmostEqual(metrics["decrease"][2]["paper"], 1-1.633876/2.026664, places=6)
        self.assertLess(metrics["decrease"][0]["paper"], 0)
