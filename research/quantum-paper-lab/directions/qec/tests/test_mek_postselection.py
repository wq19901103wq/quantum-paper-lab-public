import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_postselection as m


class PostselectionTest(unittest.TestCase):
    def test_input_patterns(self):
        for label in ("fig4", "b1", "b2", "b4", "corrected_b3"):
            for error in range(4):
                r, _ = m.run_block(label, error)
                expected = 1 if error in (0, 3) else 0
                self.assertAlmostEqual(r["accept"], expected, places=12)
                self.assertAlmostEqual(r["either"], 1 if error == 3 else 0, places=12)

    def test_printed_b3(self):
        for error in range(4):
            r, _ = m.run_block("b3", error)
            self.assertAlmostEqual(r["ancilla_plus"], 0.5, places=12)
            self.assertAlmostEqual(r["accept"], 0.25, places=12)
            self.assertAlmostEqual(r["first"], 0.25 if error & 1 else 0, places=12)
            self.assertAlmostEqual(r["second"], 0.25 if error & 2 else 0, places=12)

    def test_code_projector(self):
        for j in range(4):
            for k in range(4):
                self.assertAlmostEqual(
                    sum(row[j].conjugate() * row[k] for row in m.V),
                    int(j == k),
                    places=12,
                )
        # Independent stabilizers on each encoded column.
        for j in range(4):
            state = [row[j] for row in m.V]
            for name in ("X", "Z"):
                other = state[:]
                for q in range(4):
                    m.gate(other, m.G[name], q)
                self.assertLess(max(abs(a - b) for a, b in zip(state, other)), m.TOL)

    def test_all_ten_input_patterns_and_paper(self):
        sums = m.enumerate_block("fig4", 10)
        for label in ("b1", "b2", "b4", "corrected_b3"):
            for error in range(1024):
                a, _ = m.run_block("fig4", error)
                b, _ = m.run_block(label, error)
                for key in a:
                    self.assertAlmostEqual(a[key], b[key], places=12)
        # All power coefficients, not just selected p values.
        for metric, coeff in m.PAPER.items():
            actual = [
                sum(
                    sums[w][metric] * math.comb(10 - w, k - w) * (-1) ** (k - w)
                    for w in range(k + 1)
                )
                for k in range(11)
            ]
            for k, value in enumerate(actual):
                self.assertAlmostEqual(
                    value, coeff[k] if k < len(coeff) else 0, delta=1e-10
                )
        for p in (0, 0.001, 0.01, 0.05):
            r = m.evaluate(sums, 10, p)
            a = m.polynomial(m.PAPER["accept"], p)
            self.assertAlmostEqual(r["accept"], a, places=12)
            self.assertAlmostEqual(
                r["first"], m.polynomial(m.PAPER["first"], p) / a, places=12
            )

    def test_two_input_closed_form(self):
        for p in (0, 0.01, 0.05):
            r = m.evaluate(m.enumerate_block("fig4", 2), 2, p)
            a = (1 - p) ** 2 + p * p
            self.assertAlmostEqual(r["accept"], a, places=12)
            self.assertAlmostEqual(r["first"], p * p / a, places=12)
            bad = m.evaluate(m.enumerate_block("b3", 2), 2, p)
            self.assertAlmostEqual(bad["first"], p, places=12)


if __name__ == "__main__":
    unittest.main()
