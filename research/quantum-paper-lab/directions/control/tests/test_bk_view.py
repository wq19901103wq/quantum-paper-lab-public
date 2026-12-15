"""单特征标定、独立距离参考与输出回归。"""
import csv
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bk_view as view


class ViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        cls.output = Path(cls.work.name)/"metrics.json"
        cls.metrics = view.run(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.work.cleanup()

    def test_synthetic_single_feature(self):
        for s, k in ((0, 1000), (view.S, 1500)):
            target = view.envelope(0, s, k/1174)[1]
            self.assertAlmostEqual(view.calibrate(s, target), k, places=8)
        with self.assertRaises(ValueError):
            view.calibrate(0, -1000)

    def test_distances_and_holdout(self):
        paper = [(-1, 2), (0, 0), (1, 3)]
        calc = [(-1, 1), (0, 4), (1, 2)]
        result = view.score(paper, calc, True)
        for name, a, b in (("paper_to_sim", paper, calc), ("sim_to_paper", calc, paper)):
            ds = [min(math.hypot(x-u, y-v) for u, v in b) for x, y in a if x != 0]
            self.assertEqual(result[name]["n"], 2)
            self.assertAlmostEqual(result[name]["max_px"], max(ds))
            self.assertAlmostEqual(result[name]["p95_px"], min(ds)+.95*(max(ds)-min(ds)))

    def test_printed_ticks(self):
        m = self.metrics
        self.assertLess(m["tick_ratio"], m["necessary_output_over_input_interval"][0])
        for name in ("input", "quantum"):
            top = m["panels"][name]["tick_prediction"]["top"]
            self.assertFalse(all(d["passed"] for d in top.values()))

    def test_model_and_verdicts(self):
        m = self.metrics
        self.assertFalse(m["physical_success"])
        self.assertAlmostEqual(view.wigner(0, 0, 0), -2/math.pi, places=14)
        self.assertFalse(m["panels"]["input"]["heldout_passed"])
        self.assertTrue(m["panels"]["quantum"]["heldout_passed"])
        self.assertGreater(m["panels"]["quantum"]["center"]["delta"], .01)
        for case in ("input", "quantum"):
            panel = m["panels"][case]
            self.assertLess(panel["coarse_max_delta_px"], 1e-8)
            self.assertEqual(panel["heldout"]["bottom"]["paper_to_sim"]["n"], 720)
            self.assertEqual(panel["full"]["bottom"]["paper_to_sim"]["n"], 721)
            self.assertAlmostEqual(panel["anchor"]["paper_px"], panel["anchor"]["predicted_px"], places=8)
        self.assertAlmostEqual(m["output_over_input_scale"], 1.231119434369156, places=8)
        lo, hi = m["necessary_output_over_input_interval"]
        self.assertLess(lo, m["output_over_input_scale"])
        self.assertGreater(hi, m["output_over_input_scale"])
        self.assertGreater(lo, 1)

    def test_deterministic_files(self):
        original = self.output.read_bytes()
        csvpath = self.output.with_name("comparison.csv")
        csvbytes = csvpath.read_bytes()
        view.run(self.output)
        self.assertEqual(original, self.output.read_bytes())
        self.assertEqual(csvbytes, csvpath.read_bytes())
        self.assertNotIn(b"\r", original+csvbytes)
        self.assertNotIn(self.work.name, original.decode())
        json.loads(original)
        with csvpath.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 2884)
        self.assertEqual(sum(r["role"] == "calibration" for r in rows), 2)


if __name__ == "__main__":
    unittest.main()
