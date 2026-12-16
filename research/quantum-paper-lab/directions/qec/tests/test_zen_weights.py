"""Regression checks for the replay and independently reconstructed certificates."""

from fractions import Fraction
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_weights as zen


class ZenWeightsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.comparisons = zen.run()

    def test_replay(self):
        circuits = self.metrics["circuits"]
        self.assertEqual(len(circuits), 8)
        for circuit in circuits.values():
            self.assertEqual([p for p, _, _ in circuit["points"]], zen.GRID)
            self.assertTrue(all(0 < a <= 1 and 0 < q < 1 for _, a, q in circuit["points"]))
        self.assertEqual(circuits["five/grid"]["mode"], "pauli_signature_forward")
        self.assertAlmostEqual(zen.fit(circuits["five/grid"]["points"], "log")[1], 19.19816, places=5)

    def test_expected_groups(self):
        groups = self.metrics["groups"]
        positive = {
            "21a": set(self.metrics["circuits"]) | {"steane_pair"},
            "21b": set(self.metrics["circuits"]) - {"surface/all"},
            "21a+21b": {"five/all", "five/grid"},
        }
        self.assertEqual(len(groups), 16)
        for key, group in groups.items():
            for panel, result in group.items():
                expected = "positive_feasible" if key in positive[panel] else "infeasible"
                self.assertEqual(result["status"], expected, (key, panel))

    def test_certificates(self):
        circuits = self.metrics["circuits"]
        for group in self.metrics["groups"].values():
            for result in group.values():
                rows = [zen.inequalities(circuits[key], panel)[side == "hi"]
                        for key, panel, side in result["rows"]]
                if result["status"] == "infeasible":
                    terms = {int(i): Fraction(y) for i, y in result["multipliers"].items()}
                    self.assertEqual(sum(terms.values()), 1)
                    self.assertTrue(all(y > 0 for y in terms.values()))
                    bound = min(sum(y * (rows[i][j] - zen.PAD) for i, y in terms.items())
                                for j in range(20))
                    self.assertGreater(bound, 0)
                    self.assertEqual(bound / zen.SCALE, Fraction(result["lower_bound"]))
                else:
                    for sample in ("weights", "sparse_weights"):
                        weights = list(map(Fraction, result[sample]))
                        self.assertEqual(sum(weights), 1)
                        self.assertGreaterEqual(min(weights), 0)
                        if sample == "weights":
                            self.assertGreater(min(weights), 0)
                        for row in rows:
                            self.assertLess(sum(w * r for w, r in zip(weights, row)) + 1, 0)
                        for estimate in result["fits"][sample]:
                            self.assertLess(abs(estimate["delta"]),
                                            circuits[estimate["circuit"]]["tolerance"])

    def test_simple_separation(self):
        impossible = zen.certify([[zen.SCALE, -zen.SCALE], [-zen.SCALE, 2 * zen.SCALE]])
        self.assertEqual(impossible["status"], "infeasible")
        self.assertEqual(Fraction(impossible["lower_bound"]), Fraction(1, 5) - Fraction(zen.PAD, zen.SCALE))
        self.assertEqual(zen.certify([[0, 0]])["status"], "unresolved")


if __name__ == "__main__":
    unittest.main()
