"""Standard-library tests for the offline Fig.5c scale comparison."""

import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "scale", Path(__file__).resolve().parents[1] / "scripts/atommovr_scale.py"
)
scale = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scale)


class ScaleTests(unittest.TestCase):
    def test_fisher_holm_bounds(self):
        self.assertEqual(scale.fisher_two_sided(1000, 1000), 1.0)
        self.assertEqual(scale.fisher_two_sided(999, 1000), 1.0)
        self.assertAlmostEqual(
            scale.fisher_two_sided(95, 63), 0.009984798150139937, places=12
        )
        self.assertEqual(scale.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        flags = [[bool(m & (1 << i)) for i in range(4)] for m in range(16)]
        for x in flags:
            for y in flags:
                t = scale.paired_table(x, y)
                b = scale.pair_bounds(sum(x), sum(y), 4)
                self.assertTrue(all(lo <= t[k] <= hi for k, (lo, hi) in b.items()))
        self.assertEqual(
            scale.pair_bounds(1000, 63),
            {"n11": [63, 63], "n10": [937, 937], "n01": [0, 0], "n00": [0, 0]},
        )

    def test_permutation(self):
        local = {"n11": 95, "n10": 904, "n01": 0, "n00": 1}
        author = {"n11": 63, "n10": 937, "n01": 0, "n00": 0}
        self.assertAlmostEqual(
            scale.permutation_p(
                scale.change_counts(local), scale.change_counts(author)
            ),
            0.007996175100733305,
            places=12,
        )
        self.assertEqual(scale.permutation_p({0: 1000}, {0: 1000}), 1.0)

    def test_patterns(self):
        out = scale.transitions({"101010": 500, "101001": 500})
        self.assertEqual(out["recovered_columns"], 1000)
        self.assertEqual(out["adjacent_recoveries"], [0, 1000, 0, 500, 500])
        with self.assertRaises(ValueError):
            scale.transitions({"1000": 1000})

    def test_archive(self):
        metric, rows = scale.analyze()
        self.assertEqual((len(rows), metric["new_simulation_shots"]), (12, 0))
        self.assertEqual(
            (
                metric["pairing"]["local_columns_verified"],
                metric["pairing"]["author_columns_verified"],
            ),
            (True, False),
        )
        inside = [r for r in rows if r["algorithm"] == "InsideOut"]
        naive = [r for r in rows if r["algorithm"] == "NaiveParHung"]
        self.assertTrue(all(r["fisher_p"] == r["holm_p"] == 1.0 for r in inside))
        self.assertEqual(
            [(r["local_successes"], r["author_successes"]) for r in naive],
            [(999, 1000), (998, 999), (876, 894), (628, 622), (328, 316), (95, 63)],
        )
        self.assertAlmostEqual(naive[-1]["fisher_p"], 0.009984798150139937, places=12)
        self.assertAlmostEqual(naive[-1]["holm_p"], 0.11981757780167923, places=12)
        self.assertFalse(any(r["reject_holm"] for r in rows))
        joint = metric["algorithms"][1]["by_column"]
        self.assertEqual(joint["author"]["recovered_columns"], 205)
        self.assertEqual(joint["local"]["recovered_columns"], 249)
        self.assertEqual(joint["author"]["adjacent_recoveries"], [0, 0, 63, 104, 40])
        self.assertEqual(
            metric["pairing"]["naive_count_disagreements_by_size"], [0] * 6
        )
        ep = metric["algorithms"][1]["endpoint"]
        self.assertEqual(
            ep["local_paired_table"], {"n11": 95, "n10": 904, "n01": 0, "n00": 1}
        )
        self.assertEqual(
            ep["author_paired_table_if_identifiable"],
            {"n11": 63, "n10": 937, "n01": 0, "n00": 0},
        )
        self.assertAlmostEqual(ep["difference_in_differences_pp"], 3.3, places=12)
        self.assertAlmostEqual(
            ep["paired_change_exact_p"], 0.007996175100733305, places=12
        )
        self.assertTrue(ep["reject_endpoint_holm"])


if __name__ == "__main__":
    unittest.main()
