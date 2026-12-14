import cmath
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ghz_open_loop as m


class Tests(unittest.TestCase):
    def test_product_unitary(self):
        beta = (0.2, -0.7, 1.1, 5)
        rho = m.rotate(m.initial(), beta)
        a = [
            math.prod(
                math.sin(0.2 * b) if j & (1 << q) else math.cos(0.2 * b) for q, b in enumerate(beta)
            )
            for j in range(16)
        ]
        self.assertLess(
            max(abs(rho[i][j] - a[i] * a[j]) for i in range(16) for j in range(16)), 1e-14
        )
        back = m.rotate(rho, tuple(-b for b in beta))
        self.assertLess(
            max(abs(back[i][j] - m.initial()[i][j]) for i in range(16) for j in range(16)), 1e-14
        )

    def test_random_unitary_integral(self):
        # Independent Gaussian phase quadrature, including complex input coherences.
        a = [cmath.exp(0.3j * j) / 4 for j in range(16)]
        rho = [[x * y.conjugate() for y in a] for x in a]
        alpha = (0.2, -0.3, 0.4, 0.1)
        out = m.measure(rho, alpha)
        c = [
            sum(x * (1 if not j & (1 << q) else -1) for q, x in enumerate(alpha)) for j in range(16)
        ]
        sigma = math.sqrt(2 * m.GAMMA * m.DT)
        for i, j in [(0, 15), (2, 7), (3, 12), (5, 5)]:
            total = 0j
            n, h = 4096, 20 / 4096
            for k in range(n + 1):
                z = -10 + k * h
                w = 1 if k in (0, n) else 4 if k % 2 else 2
                total += (
                    w
                    * math.exp(-z * z / 2)
                    / math.sqrt(2 * math.pi)
                    * cmath.exp(-1j * sigma * z * (c[i] - c[j]))
                )
            self.assertLess(abs(out[i][j] - rho[i][j] * total * h / 3), 1e-13)

    def test_multistep_no_measurement(self):
        schedule = [(tuple(math.sin(t + q) for q in range(4)), (0,) * 4) for t in range(10)]
        rho, _ = m.simulate(schedule)
        direct = m.rotate(m.initial(), tuple(sum(b[q] for b, a in schedule) for q in range(4)))
        self.assertLess(
            max(abs(rho[i][j] - direct[i][j]) for i in range(16) for j in range(16)), 1e-14
        )

    def test_terminal_timing(self):
        schedule = [((0.5,) * 4, (0,) * 4)] * 10
        rho, _ = m.simulate(schedule)
        schedule[-1] = ((0.5,) * 4, (5,) * 4)
        self.assertEqual(rho, m.simulate(schedule)[0])
        self.assertNotEqual(rho, m.measure(rho, (5,) * 4))

    def test_archive_integrals_and_bound(self):
        data = m.run()
        self.assertFalse(data["paper_reproduced"])
        self.assertAlmostEqual(data["cases"]["no_rotation"]["fidelity"], 0.5)
        for row in data["cases"].values():
            for h in row["history"]:
                self.assertLessEqual(h["fidelity"], 0.5 + 1e-12)
            if "archive_error" in row:
                self.assertLess(row["archive_error"], 1e-12)
                self.assertLess(row["integral_error"], 1e-12)

    def test_invalid(self):
        for v in [(6, 0, 0, 0), (float("nan"), 0, 0, 0), (0, 0)]:
            with self.assertRaises(ValueError):
                m.measure(m.initial(), v)
            with self.assertRaises(ValueError):
                m.rotate(m.initial(), v)
        with self.assertRaises(ValueError):
            m.simulate([])


if __name__ == "__main__":
    unittest.main()
