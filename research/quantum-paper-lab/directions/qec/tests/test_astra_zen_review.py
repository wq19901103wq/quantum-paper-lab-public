import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import astra_zen_review as review


class ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = review.compute()
        cls.summary = cls.metrics["summary"]
        cls.words = json.loads(review.TABLE.read_text())["code_generators"]["Surface-17"]
        cls.lut = review.lookup(cls.words)
        cls.fig = json.loads(review.FIG.read_text())

    def test_lut(self):
        self.assertEqual(self.lut, [0,1,1,1,1,0,1,0,1,0,0,0,1,0,0,0])

    def test_single_gate_channels(self):
        for labels, powers in [(3, (1, 0)), (15, (0, 1))]:
            # Project onto 2 or 4 independent bits within the 9-bit output.
            spec = [powers if k & labels else (0, 0) for k in range(512)]
            v, = review.distribution(spec, .2)
            self.assertAlmostEqual(v[0], .8)
            for x in v[1:labels+1]:
                self.assertAlmostEqual(x, .2/labels)
            self.assertEqual(sum(v[labels+1:]), 0)

    def test_ideal(self):
        for mode in ("flag", "msmt"):
            spec = review.spectrum(self.fig[mode], self.words, mode == "flag")
            groups = review.distribution(spec, 0.)
            self.assertEqual(groups[0][0], 1)
            self.assertEqual(review.readout(groups, 0, self.lut),
                             (1, dict.fromkeys(review.RULES, 0)))

    def test_mix_before_decision(self):
        groups = [[0.]*512 for _ in range(5)]
        groups[0][0] = groups[1][256] = .5
        a, qs = review.readout(groups, .1, self.lut)
        self.assertAlmostEqual(a, .5*.9**3)
        self.assertAlmostEqual(qs["floor8"], .1)

    def test_fair_coin(self):
        for r in self.rows:
            if r["rate"] == "0.5":
                self.assertAlmostEqual(r["acceptance"], 1/16)

    def test_information(self):
        for r in self.rows:
            self.assertLessEqual(r["floor8"], r["floor4"]+1e-15)
            self.assertLessEqual(r["floor4"], r["fixed"]+1e-15)

    def test_archive(self):
        self.assertLess(self.metrics["max_relative_difference"], 2e-12)
        self.assertFalse(self.metrics["primary_passed"])
        self.assertEqual(self.summary["flag/0/floor4"]["centers_below"], 19)
        self.assertEqual(self.summary["flag/0/fixed"]["missed"], [9,10,11,12,13,14,16])
        self.assertEqual(self.summary["msmt/0/fixed"]["within"], 20)
        self.assertAlmostEqual(self.summary["flag/0/fixed"]["ratio"], 4.302300114)

    def test_eight(self):
        s = self.summary["flag/0/floor8"]
        self.assertEqual(s["missed"], [14])
        self.assertAlmostEqual(s["ratio"], 3.879345387)
        self.assertAlmostEqual(s["fixed_baseline_ratio"], 4.698380152)

    def test_continuous(self):
        bounds = self.metrics["continuous_flag_bounds"]
        self.assertGreater(bounds[14]["gap"], 1.6e-5)
        for r in self.rows:
            if r["mode"] == "flag":
                lo, _ = review.band(r["floor8"], r["acceptance"])
                self.assertLessEqual(bounds[r["index"]]["band_lower_bound"], lo)
                self.assertFalse(self.summary["flag/"+r["rate"]+"/floor8"]["joint_pass"])

    def test_low_noise(self):
        self.assertLess(self.metrics["ratio_ceilings"]["floor8"], 4.5)
        for s in self.summary.values():
            self.assertTrue(math.isclose(s["order"], 2, abs_tol=.05))


if __name__ == "__main__":
    unittest.main()
