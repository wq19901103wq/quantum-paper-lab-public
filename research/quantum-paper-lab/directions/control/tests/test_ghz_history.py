import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ghz_feedback as legacy
import ghz_history as history


class HistoryTests(unittest.TestCase):
    def test_marginal_filter_against_gaussian_quadrature(self):
        # Integrate every missing Kraus factor independently before conditioning
        # on a suffix. This also checks the suffix's offset in the schedule.
        readouts = (0., -6., 1., 3.)
        dt_gamma = legacy.DT * legacy.GAMMA
        width = 0.05
        grid = [-25 + (j + 0.5)*width for j in range(1000)]
        spectra = [legacy.eigenvalues(alpha) for alpha in legacy.SCHEDULE]
        missing = len(spectra) - len(readouts)
        amplitudes = [
            math.prod(math.exp(-2*dt_gamma*(centers[j]-r)**2)
                      for centers, r in zip(spectra[missing:], readouts))
            for j in range(16)
        ]
        likelihood = sum(a*a for a in amplitudes)
        for mask, actual in enumerate(history.suffix_scores(readouts)):
            partner = 15 - mask
            coherence = math.prod(
                width*math.sqrt(4*dt_gamma/math.pi)*sum(
                    math.exp(-2*dt_gamma*((centers[mask]-r)**2 + (centers[partner]-r)**2))
                    for r in grid
                )
                for centers in spectra[:missing]
            )
            a, b = amplitudes[mask], amplitudes[partner]
            expected = (a*a + b*b + 2*(-1)**mask.bit_count()*coherence*a*b)/(2*likelihood)
            self.assertAlmostEqual(actual, expected, places=13)

    def test_identical_suffix_can_hide_distinct_recovery_actions(self):
        # These two computational branches share the final measurement center.
        target_basis = (1, 2)
        records = [
            [legacy.eigenvalues(a)[basis] for a in legacy.SCHEDULE]
            for basis in target_basis
        ]
        self.assertEqual(records[0][-1:], records[1][-1:])
        self.assertNotEqual(*(legacy.history_mask(row) for row in records))
        self.assertEqual(*(history.suffix_mask(row[-1:]) for row in records))
        for row in records:
            self.assertEqual(history.suffix_mask(row), legacy.history_mask(row))

    def test_short_run_replays_old_trajectory_and_pairs_each_policy(self):
        result = history.run(64)
        self.assertEqual(result, history.run(64))
        self.assertEqual(result["legacy_mask_mismatches"], 0)
        self.assertLess(result["max_legacy_fidelity_difference"], 1e-12)
        cases = result["cases"]
        full = cases["last_8"]
        self.assertEqual(full["paired_vs_last_8"]["ci95_pp"], [0., 0.])
        self.assertEqual(cases["fixed_flip"]["mask_counts"], [0, 64, 0, 0, 0, 0, 0, 0])
        for case in cases.values():
            self.assertEqual(sum(case["mask_counts"]), 64)
            self.assertAlmostEqual(case["paired_vs_last_8"]["mean_pp"],
                                   100*(case["fidelity"] - full["fidelity"]))

    def test_paired_interval_uses_rowwise_differences(self):
        traces = [{"mask": 1, "fidelity": x} for x in (0., .25, 1.)]
        full = [{"mask": 0, "fidelity": x} for x in (.25, .5, .75)]
        paired = history.paired_difference(traces, full)
        self.assertAlmostEqual(paired["mean_pp"], -25/3)
        self.assertAlmostEqual(paired["se_pp"], 50/3)
        self.assertAlmostEqual(paired["ci95_pp"][0], (-25-1.96*50)/3)
        self.assertEqual(paired["different_mask_count"], 3)

    def test_invalid_observations(self):
        for records in ((), (0.,)*3, (float("nan"),)):
            with self.subTest(records=records), self.assertRaises(ValueError):
                history.suffix_mask(records)


if __name__ == "__main__":
    unittest.main()
