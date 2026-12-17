import sys
import unittest
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import fern_syndrome as fs


class FernSyndromeTest(unittest.TestCase):
    def test_supplied_recovery_syndromes_are_executed(self):
        r = fs.recovery_example(fs.recovery_table())
        self.assertEqual(r["inner_recovery"], "IIIXIX")
        self.assertEqual(r["outer_recovery"], "IIZ")
        self.assertEqual(r["lifted_outer"], "IIIIIZ")
        self.assertEqual(r["combined"], "IIIXIY")
        self.assertEqual(fs.syndrome(r["combined"]), (0, 1, 1, 0, 1))
        self.assertEqual(fs.syndrome(r["lifted_outer"]), (0, 0, 0, 0, 1))

    def test_all_4096_syndromes_and_recovery_products(self):
        table = fs.recovery_table()
        self.assertEqual(len(table), 32)
        matches = 0
        for e in fs.strings(6):
            a = fs.layered(e)
            b = fs.direct(e, table)
            self.assertEqual(tuple(b["syndrome"][:3]), a["inner_syndrome"])
            self.assertEqual(tuple(b["syndrome"][3:]), a["outer_syndrome"])
            r = fs.mul(
                a["inner_recovery"], "".join("I" + c for c in a["outer_recovery"])
            )
            self.assertEqual(r, b["recovery"])
            residual = fs.mul(e, b["recovery"])
            self.assertTrue(all(not fs.anti(residual, g) for g in fs.STABILIZERS))
            matches += a["logical"] == b["logical"]
        self.assertEqual(matches, 4096)

    def test_all_sixteen_two_bit_error_clusters(self):
        c = fs.pair_clusters()
        self.assertEqual(len(c), 8)
        self.assertEqual(c["0,0,0"], [1, -6, 10])
        self.assertEqual(c["1,0,0"], [0, 1, -2])
        for x in (0, 1):
            for z in (0, 1):
                self.assertEqual(c[f"1,{x},{z}"], [0, 1, -2])
        self.assertEqual([sum(v[i] for v in c.values()) for i in range(3)], [1, 0, 0])

    def test_lsigma_l_and_weighted_entropy_at_fixed_points(self):
        c = fs.pair_clusters()
        for p in fs.PROBES:
            sigma = p - 2 * p * p
            self.assertAlmostEqual(fs.val(c["1,0,0"], p), sigma, delta=fs.TOLERANCE)
            l = sum(fs.val(c[f"1,{x},{z}"], p) for x in (0, 1) for z in (0, 1))
            self.assertAlmostEqual(l, 4 * p - 8 * p * p, delta=fs.TOLERANCE)
            h = fs.weighted_entropy(p, c, 1)
            self.assertAlmostEqual(h, 8 * p - 16 * p * p, delta=fs.TOLERANCE)

    def test_pauli_product_ignores_global_phase(self):
        self.assertEqual(fs.mul("IIIIIZ", "IIIXIX"), "IIIXIY")


if __name__ == "__main__":
    unittest.main()
