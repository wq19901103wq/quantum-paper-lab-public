import sys, unittest, math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_physical_row as f


def encoded_column(lx, lz):
    # Nonzero words of the Steane simplex code all have weight four.
    words = [
        sum(((a & b).bit_count() % 2) << (b - 1) for b in range(1, 8)) for a in range(8)
    ]
    for u in words:
        for v in words:
            x, z = u ^ (127 * lx), v ^ (127 * lz)
            # Logical Y=i X_L Z_L; XZ=-iY at each physical overlap.
            power = (lx * lz - (x & z).bit_count()) % 4
            assert power in (0, 2)
            paulis = [
                (0, 1, 3, 2)[((x >> j) & 1) + 2 * ((z >> j) & 1)] for j in range(7)
            ]
            yield paulis, 1 - power, (1 - x.bit_count() / 4) * (1 - z.bit_count() / 4)


def direct_step(ptm):
    # Average the signs from I or one X and, independently, I or one Z.
    columns = [list(encoded_column(*bits)) for bits in [(0, 0), (1, 0), (1, 1), (0, 1)]]
    return [
        [
            math.fsum(
                d * sd * se * math.prod(ptm[a][b] for a, b in zip(w, t))
                for w, sd, d in out
                if d
                for t, se, _ in inp
            )
            for inp in columns
        ]
        for out in columns
    ]


class PhysicalFernTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = f.run()
        cls.cases = {x["epsilon"]: x for x in cls.result["cases"]}

    def test_povm_channel_and_choi_physicality(self):
        for e in (0.001, 0.03, 0.05, 0.074):
            self.assertTrue(self.cases[e]["single_row_feasible"])
        for e in (0.075, 0.3):
            self.assertFalse(self.cases[e]["single_row_feasible"])
        for e in (0.001, 0.03, 0.05, 0.074):
            self.assertGreaterEqual(self.cases[e]["choi_min_eigenvalue"], -1e-12)
        for e in (0.075, 0.3):
            self.assertLess(self.cases[e]["choi_min_eigenvalue"], 0)
        self.assertTrue(
            all(0 <= x["average_identity_fidelity"] <= 1 for x in self.cases.values())
        )

    def test_signed_single_step_and_reference_formula(self):
        self.assertEqual(f.step((0.0, 0.0, 1.0, 0.0)), (0.0, 0.0, -1.0, 0.0))
        self.assertAlmostEqual(f.g(0.5, 0.25, 0.0, 0.0), 0.2103271484375, places=15)

    def test_full_ptm_rows_and_each_iteration(self):
        for c in self.cases.values():
            self.assertEqual(c["initial_ptm"][0], [1.0, 0.0, 0.0, 0.0])
            self.assertEqual(
                c["initial_ptm"][2:], [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
            )
            self.assertTrue(c["levels_120"]["other_rows_preserve_zero"])
            self.assertTrue(c["levels_120"]["target_row_converged"])
            self.assertLessEqual(c["levels_120"]["target_row_error"], 1e-12)

    def test_encoded_step(self):
        for c in self.cases.values():
            ptm = c["initial_ptm"]
            direct = direct_step(ptm)
            for i, row in enumerate([ptm[0]] + [f.step(r) for r in ptm[1:]]):
                for x, y in zip(row, direct[i]):
                    self.assertAlmostEqual(x, y, places=13)
            a, b, c1, d = ptm[1]
            self.assertAlmostEqual(
                c["choi_min_eigenvalue"],
                (1 - abs(a) - math.hypot(b, c1, d)) / 4,
                places=14,
            )
            self.assertAlmostEqual(
                c["levels_120"]["average_identity_fidelity"], 0.5, places=12
            )

    def test_fixed_cases_and_scope(self):
        self.assertEqual(
            [x["epsilon"] for x in self.result["cases"]],
            [0.001, 0.03, 0.05, 0.074, 0.075, 0.3],
        )
        self.assertFalse(self.result["paper_reproduced"])
        self.assertTrue(self.result["diagnostic_only"])


if __name__ == "__main__":
    unittest.main()
