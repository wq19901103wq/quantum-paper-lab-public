import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ed8a_joint.py"
SPEC = importlib.util.spec_from_file_location("ed8a_joint", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class JointTest(unittest.TestCase):
    def test_clopper_pearson_contains_observed_rate_and_known_case(self):
        lo, hi = MODULE.interval(5, 10, alpha=0.05)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)
        self.assertAlmostEqual(
            MODULE.interval(0, 10, 0.05)[1], 1 - 0.025**0.1, places=10
        )
        self.assertEqual(MODULE.interval(0, 10, 0.05)[0], 0)

    def test_round_feasibility_uses_shared_distance_rates(self):
        witness = MODULE._witness([(0.9, 1.1)] * 4, [(0.9, 1.1)] * 3)
        self.assertIsNotNone(witness)
        self.assertTrue(
            all(0.9 <= witness[i] / witness[i + 1] <= 1.1 for i in range(3))
        )
        self.assertIsNone(MODULE._witness([(0.9, 1.0)] * 4, [(2.0, 2.1)] * 3))

    def test_all_sixty_graphical_windows_and_distinct_seeds(self):
        rates, seeds, refs = MODULE.load()
        self.assertEqual(len(refs), 60)
        self.assertEqual(len(set(seeds.values())), 80)
        for r in refs:
            center, half = float(r["ratio"]), float(r["bar_half"])
            self.assertGreater(center - half, 0)
        self.assertEqual(len(rates), 80)

    def test_every_decoder_simultaneous_result_is_explicit(self):
        rows, metrics = MODULE.analyze()
        rates, _, _ = MODULE.load()
        for j, mode in enumerate(MODULE.MODES):
            summary = metrics["simultaneous"][mode]
            self.assertEqual(not summary["rejected_rounds"], j == 2)
            self.assertEqual(
                len(summary["rejected_rounds"]) + len(summary["lepr_witness_by_round"]),
                20,
            )
            self.assertEqual(
                sum(r[mode + "_original_pass"] is not None for r in rows), 6
            )
            for n, witness in summary["lepr_witness_by_round"].items():
                nr = int(n)
                for i, x in enumerate(witness):
                    lo, hi = rates[3 + 2 * i, nr][j][1:]
                    p = (1 - (1 - 2 * x) ** nr) / 2
                    self.assertLessEqual(lo - 1e-13, p)
                    self.assertLessEqual(p, hi + 1e-13)
                for row in rows:
                    if row["rounds"] == nr:
                        i = (row["distance"] - 3) // 2
                        ratio = witness[i] / witness[i + 1]
                        self.assertLessEqual(
                            abs(ratio - row["paper"]), row["bar_half"] + 1e-12
                        )
        self.assertEqual(metrics["binomial_probabilities"], 240)
        self.assertEqual(set(metrics["simultaneous"]), set(MODULE.MODES))
        self.assertFalse(metrics["paper_reproduced"])
        self.assertTrue(
            all(
                "outer_confidence_set_intersects_all_60_windows" in x
                for x in metrics["simultaneous"].values()
            )
        )


if __name__ == "__main__":
    unittest.main()
