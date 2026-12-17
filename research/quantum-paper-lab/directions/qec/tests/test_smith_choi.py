import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_choi


class SmithChoiTests(unittest.TestCase):
    def test_shapes_grid_and_printed_entries(self):
        r = smith_choi.calculate()
        self.assertEqual([x["p"] for x in r["rows"]], list(smith_choi.GRID))
        self.assertEqual(
            len(r["printed_entry_comparisons"]), 6 * (16 + 36 + 36 + 36) + 16 + 36
        )
        for x in r["rows"]:
            self.assertEqual([len(x[k]) for k in ("N", "Nc")], [4, 4])
            self.assertTrue(all(len(row) == 9 for k in ("Nc",) for row in x[k]))
            if x["p"] == 0.5:
                self.assertIsNone(x["D"])
                self.assertIsNone(x["C"])
            else:
                self.assertEqual([len(x[k]) for k in ("D", "C")], [4, 6])
                self.assertTrue(all(len(row) == 9 for row in x["D"]))

    def test_singular_witness(self):
        w = smith_choi.calculate()["singular_witness"]
        self.assertEqual(w["input"], "Y")
        self.assertTrue(w["valid"])

    def test_degradability_equation(self):
        for p in smith_choi.GRID:
            n, nc, d, _, _ = smith_choi.build(p)
            if p == 0.5:
                self.assertIsNone(d)
                continue
            product = [
                [sum(n[i][k] * d[k][j] for k in range(4)) for j in range(9)]
                for i in range(4)
            ]
            self.assertLess(
                max(abs(product[i][j] - nc[i][j]) for i in range(4) for j in range(9)),
                1e-12,
            )

    def test_formula_and_printed_entries(self):
        r = smith_choi.calculate()
        fails = [
            x for x in r["printed_entry_comparisons"] if abs(x["difference"]) > 1e-12
        ]
        self.assertEqual(len(fails), 12)
        self.assertEqual(
            {(m["matrix"], m["row"], m["column"]) for m in fails},
            {("D", 2, 2), ("D", 2, 3)},
        )
        for row in r["rows"]:
            p = row["p"]
            if p == 0.5:
                self.assertEqual(row["rank_N"], 3)
                self.assertEqual(len(r["singular_witness"]["Nc_Y_imag"]), 9)
                self.assertAlmostEqual(r["singular_witness"]["Nc_Y_max_abs"], 0.5)
                continue
            self.assertGreater(row["printed_residual"], 1e-12)
            self.assertAlmostEqual(
                row["choi_block_min_eigenvalue"],
                p / 2 - abs(p / (2 - 4 * p)),
                places=12,
            )
            self.assertLess(row["choi_block_min_eigenvalue"], -1e-12)


if __name__ == "__main__":
    unittest.main()
