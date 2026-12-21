"""Regression checks for the five archived AI comparisons."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_ai_conclusions as review


class ReviewTests(unittest.TestCase):
    def test_zen(self):
        a = review.zen()
        self.assertEqual([a["steane_"+m]["both"] for m in ("paper", "sample", "exact")], [14, 18, 20])
        self.assertEqual(a["five_exact"]["lower_error"], 3)
        self.assertEqual(sum(a["steane_search"]["traced_hits"].values()), 7)
        self.assertEqual(a["steane_search"]["selected"], 0)

    def test_hu(self):
        a = review.hu()
        self.assertAlmostEqual(a["bb72_ratio"], 4.58, places=2)
        self.assertAlmostEqual(a["bb144_ratio"], 19.60, places=2)
        full, *others = a["fits"]
        self.assertAlmostEqual(full["graphqec"], .007329307, places=9)
        self.assertEqual(len({r["omitted_p"] for r in others}), 14)
        self.assertTrue(all(r["gap"] < 0 for r in others))

    def test_yan(self):
        a = review.yan()
        self.assertEqual(len(a), 6)
        for v in a.values():
            self.assertEqual(len(v["fixed"]), 3)
            self.assertTrue(all(x > y for x, y in zip(v["extra"], v["fixed"])))
        self.assertAlmostEqual(a["mlp-large-d3_final"]["gap_pp"], (110+92+84)/3/500)

    def test_anteneh(self):
        a = review.anteneh()
        self.assertIsNone(a["feature-260122"])
        self.assertLess(a["label_author"]["omit_one_range"][1], 0)
        for seed in (260121, 260122, 260123):
            self.assertGreater(a[f"label-{seed}"]["omit_one_range"][0], 0)
        self.assertEqual([a[f"label-{i}"]["ensemble_below_sigma"] for i in (260121, 260122, 260123)],
                         [40, 40, 37])
        self.assertLess(a["label-260122"]["variance"], 0)
        self.assertGreater(a["label-260122"]["mse"], 0)

    def test_fujii(self):
        a = review.fujii()
        self.assertAlmostEqual(a["mg17_1"]["all"], .2754744183)
        self.assertGreater(a["mg17_1"]["last200"], .5)
        self.assertEqual(sum(k.startswith("V") for k in a), 6)
        for k, v in a.items():
            if k.startswith("V"):
                self.assertTrue(all(x*y > 0 for x, y in zip(v["paper"], v["local"])))
            if k.startswith("N"):
                for series in v.values():
                    self.assertTrue(all(x > y for x, y in zip(series, series[1:])))
