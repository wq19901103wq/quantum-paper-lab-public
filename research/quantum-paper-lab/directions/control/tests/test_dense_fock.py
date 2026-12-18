import csv
import json
import math
import sys
import tempfile
import unittest
from decimal import Decimal as D
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dense_fock as df


class DenseFockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "nested" / "metrics.json"
            df.run(output)
            cls.metrics = json.loads(output.read_text())
            cls.csv = output.with_name("comparison.csv").read_bytes()

    def test_finite_entropy_constraints_and_bound(self):
        for row in self.metrics["rows"]:
            self.assertAlmostEqual(row["normalization"], 1.0, places=12)
            self.assertAlmostEqual(row["mean"], row["estimate"], places=12)
            self.assertGreaterEqual(row["min_probability"], 0)
            self.assertLessEqual(row["finite_entropy_nat"], row["gibbs_upper_nat"] + 1e-12)
            self.assertAlmostEqual(row["finite_capacity_gap_nat"], 0, places=12)

    def test_reflected_distribution_and_edges(self):
        self.assertEqual(df.finite_max_entropy(0, 8)[0], 0)
        self.assertEqual(df.finite_max_entropy(8, 8)[0], 0)
        self.assertAlmostEqual(df.finite_max_entropy(4, 8)[0], math.log(9))
        self.assertAlmostEqual(df.finite_max_entropy(255.99, 256)[0],
                               df.finite_max_entropy(.01, 256)[0], places=11)
        with self.assertRaises(ValueError):
            df.finite_max_entropy(-1, 8)

    def test_certified_crossings(self):
        a, b = map(Q, self.metrics["gibbs_root"]["exact"])
        self.assertLess(df.certified.gap(a)[1], 0)
        self.assertGreater(df.certified.gap(b)[0], 0)
        roots = []
        for row in self.metrics["rows"]:
            bracket = row["bracket"]
            k = row["cutoff"]
            low, gl = df.finite_gap_bounds(Q(bracket["q_lower"]), k)
            high, gh = df.finite_gap_bounds(Q(bracket["q_upper"]), k)
            self.assertLess(gl[1], 0)
            self.assertGreater(gh[0], 0)
            self.assertTrue(low < row["estimate"] < high)
            self.assertLess(high-low, Q(3, 10**12))
            self.assertLess(low, a)
            roots.append(row["estimate"])
        self.assertEqual(roots, sorted(roots))
        self.assertLess(b-low, Q(11, 10**13))
        self.assertLess(b, Q("1.8835"))

    def test_paper_values_are_not_used_as_solutions(self):
        self.assertNotIn(b"\r", self.csv)
        rows = list(csv.DictReader(self.csv.decode().splitlines()))
        self.assertEqual([r["passed"] for r in rows], ["False", "True", "True"])
        self.assertEqual([r["paper_n"] for r in rows], ["1.884", "1.8835", "1.883"])
        for row in rows:
            n = D(row["simulation_n"])
            self.assertTrue(D(self.metrics["gibbs_root"]["lower"]) < n <
                            D(self.metrics["gibbs_root"]["upper"]))
            self.assertAlmostEqual(float(row["at_paper_gap_bit"]) * math.log(2),
                                   float(row["at_paper_gap_nat"]), places=16)
            self.assertEqual(abs(n-D(row["paper_n"])) <= D(row["tolerance"]),
                             row["passed"] == "True")
        changed = df.summarize([], (Q("1.882"), Q("1.8821")))
        self.assertEqual(D(changed["threshold_comparison"][0]["simulation_n"]), D("1.88205"))
        self.assertEqual(changed["display_only"]["direct"], "1.882")

    def test_display_does_not_change_the_comparison(self):
        display = self.metrics["display_only"]
        self.assertEqual(display["direct"], "1.883")
        self.assertEqual(display["via_four_decimals"], "1.884")
        self.assertEqual(display["displayed_r"], "0.7809")
        self.assertEqual(round(D(display["n_from_displayed_r"]), 3), D("1.884"))
        self.assertEqual(D(display["first_grid_above"]), D("1.90"))
        self.assertFalse(self.metrics["threshold_comparison"][0]["passed"])


if __name__ == "__main__":
    unittest.main()
