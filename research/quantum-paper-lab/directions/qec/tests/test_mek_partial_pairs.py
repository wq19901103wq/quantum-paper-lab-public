import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_partial_pairs as m


class PartialMatchingTests(unittest.TestCase):
    def test_counts_include_zero_and_five_regressions(self):
        expected = [1, 45, 630, 3150, 4725, 945]
        self.assertEqual(
            [
                sum(1 for _ in m.partial_matchings(tuple(range(10)), k))
                for k in range(6)
            ],
            expected,
        )

    def test_partial_assignment_and_unpaired_independence(self):
        got = list(m.partial_matchings(tuple(range(4)), 1))
        self.assertEqual(len(got), 6)
        self.assertEqual(
            len({tuple(sorted(sum((list(e) for e in x), []))) for x in got}), 6
        )

    def test_build_regression(self):
        r = m.build()
        self.assertEqual(
            [c["both_in_rounding_window"] for c in r["categories"]],
            [0, 16, 56, 0, 0, 0],
        )
        self.assertAlmostEqual(
            r["categories"][0]["closest_first"]["full_use"]["cost"], 27.864409762
        )
        self.assertAlmostEqual(r["pure_B"][1][2], 261.742077884)
        for c in r["categories"]:
            v = c["closest_mean"]
            self.assertAlmostEqual(
                v["discard"]["cost"] / v["full_use"]["cost"], (10 - c["pair_count"]) / 5
            )
            self.assertAlmostEqual(
                v["full_use"]["cost"] * v["accept"] * r["first_acceptance"], 25
            )
            self.assertEqual(c["cost_models"]["discard"]["all_hits"], 0)
            self.assertEqual(c["cost_models"]["full_use"]["all_hits"], 0)
            if c["pair_count"] in (1, 2):
                self.assertLess(
                    c["cost_models"]["full_use"]["max_cost_on_error_hits"], 27.85
                )
        self.assertEqual(
            [c["matching_count"] for c in r["categories"]],
            [1, 45, 630, 3150, 4725, 945],
        )
        self.assertAlmostEqual(
            r["categories"][0]["closest_first"]["output1_error"],
            7.873908720042764e-6,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            r["categories"][5]["closest_first"]["output1_error"],
            3.612735e-6,
            delta=2e-9,
        )


if __name__ == "__main__":
    unittest.main()
