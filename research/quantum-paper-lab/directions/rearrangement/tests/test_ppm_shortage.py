"""Small exhaustive independent checks; no network or third-party packages."""

import csv
from fractions import Fraction
import importlib.util
import itertools
import json
import math
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "shortage", Path(__file__).resolve().parents[1] / "scripts/ppm_shortage.py"
)
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)


class ShortageTests(unittest.TestCase):
    def test_exhaustive_conditional_moments(self):
        for L in (1, 2, 3):
            M = (5 * L + 1) // 2
            mass = Fraction(0)
            zero = Fraction(0)
            totals = {kind: [Fraction(0)] * 4 for kind in ("D", "J")}
            for counts in itertools.product(range(M + 1), repeat=L):
                if sum(counts) < L * L:
                    continue
                weight = Fraction(
                    math.prod(math.comb(M, x) for x in counts), 2 ** (M * L)
                )
                mass += weight
                D = sum(max(L - x, 0) for x in counts)
                J = sum(x < L for x in counts)
                if D == 0:
                    zero += weight
                for key, value in [("D", D), ("J", J)]:
                    for k in range(4):
                        totals[key][k] += weight * value ** (k + 1)
            result = p.exact(L)
            self.assertAlmostEqual(result["acceptance"], float(mass), places=12)
            self.assertAlmostEqual(result["p_D_zero"], float(zero / mass), places=12)
            for key in totals:
                expected = p.summarize([float(t / mass) for t in totals[key]])
                for stat in expected:
                    self.assertAlmostEqual(result[key][stat], expected[stat], places=10)

    def test_iid_bound_and_integer_correction(self):
        # D mean 2, variance 3; Y mean 1.5, variance .25.
        bound = p.iid_bound(10, dict(mean=2, variance=3), 13, math.sqrt(7.25), 0.05)
        self.assertAlmostEqual(bound["real_min_variance"], 6.75)
        self.assertAlmostEqual(bound["integer_min_variance"], 7.25)
        self.assertAlmostEqual(bound["required_extra_variance"], 0.25)

    def test_population_not_sample_variance(self):
        s = p.summarize([1, 2, 4, 8])  # distribution {0,2}, each half
        self.assertEqual(s["variance"], 1)
        self.assertEqual(s["central_fourth"], 1)

    def test_seed_and_rejection(self):
        a = p.simulate(1, 1000, 9)
        self.assertEqual(a, p.simulate(1, 1000, 9))
        self.assertGreater(a["rejected"], 0)
        self.assertEqual(a["retained"] + a["rejected"], 1000)

    def test_end_to_end_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "fresh/metrics.json"
            result = p.run(output)
            self.assertTrue(result["all_validation_pass"])
            self.assertEqual(len(result["details"]), 10)
            self.assertEqual(json.loads(output.read_text()), result)
            archived = p.ROOT / "results/ppm-shortage-20261216"
            self.assertEqual(
                output.read_bytes(), (archived / "metrics.json").read_bytes()
            )
            self.assertEqual(
                output.with_name("comparison.csv").read_bytes(),
                (archived / "comparison.csv").read_bytes(),
            )
            with output.with_name("comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 20)

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            p.exact(0)


if __name__ == "__main__":
    unittest.main()
