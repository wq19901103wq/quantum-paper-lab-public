import json
from pathlib import Path
import sys
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import fern_levels as levels
from cat_capacity import two_rate


class FernLevelsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((QEC / "results/fern-levels-20261217/metrics.json").read_text())
        cls.rows = cls.data["comparisons"]

    def test_fixed_schedule(self):
        expected = [(level, channel) for level in range(8)
                    for channel in ("depolarizing", "independent", "two_pauli")]
        self.assertEqual([(r["level"], r["channel"]) for r in self.rows], expected)
        for row in self.rows:
            level = row["level"]
            self.assertEqual(row["n1"], 5 if level else 1)
            self.assertEqual(row["n2"], (1, 1, 2, 4, 8, 16, 32, 64)[level])

    def test_archived_and_new(self):
        old = levels.archived()
        self.assertEqual(len(old), 10)
        for i, r in enumerate(self.rows):
            if r["origin"] != "new":
                self.assertEqual(old[r["level"], i % 3], (r["local_percent"], r["origin"]))
        self.assertEqual(sum(r["origin"] == "new" for r in self.rows), 14)

    def test_fixed_tolerance(self):
        failures = []
        for r in self.rows:
            self.assertLessEqual(abs(r["entropy_minus_one_bits"]), 2e-12)
            self.assertEqual(r["delta_pp"], r["local_percent"] - r["paper_percent"])
            self.assertEqual(r["passed"], abs(r["delta_pp"]) <= 5e-9)
            if not r["passed"]:
                failures.append((r["level"], r["channel"]))
        self.assertEqual(failures, [(0, "depolarizing"), (1, "depolarizing")])
        self.assertFalse(self.data["paper_reproduced"])

    def test_direct_small_block_entropy(self):
        for r in self.rows:
            m, p = r["n2"], r["local_percent"] / 100
            if m not in (2, 4):
                continue
            if r["channel"] == "depolarizing":
                residual = -5 * m * two_rate(5, m, 1 - 3 * p)
            elif r["channel"] == "independent":
                residual = levels.independent.finite_entropy(5, m, p) - 1
            else:
                residual = levels.two.finite_entropy(m, p)["entropy"] - 1
            self.assertAlmostEqual(residual, 0, delta=2e-12)

    def test_refined_integral(self):
        for r in self.rows:
            if r["channel"] == "two_pauli" and r["n2"] > 1:
                m, p = r["n2"], r["local_percent"] / 100
                hx = levels.two.x_conditional_entropy
                self.assertAlmostEqual(hx(m, p), hx(m, p, 0.0025, 56), delta=2e-12)
