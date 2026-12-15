"""Independent small-space checks plus full gross quotient invariants."""
import importlib.util
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import lahiri_logical as m


class LogicalTests(unittest.TestCase):
    def test_kernel_exhaustive(self):
        for rows in ([3, 6], [0, 0], [7, 3, 4], [1, 2, 4]):
            for order in ([0, 1, 2], [2, 1, 0]):
                kernel = m.kernel(rows, order)
                span = {m.combine(i, kernel) for i in range(1 << len(kernel))}
                expected = {x for x in range(8)
                            if all((x & r).bit_count() % 2 == 0 for r in rows)}
                self.assertEqual(span, expected)

    def test_quotient_and_dualization(self):
        # Three-qubit repetition: rank(Hx)=2, rank(Hz)=0, one logical pair.
        xs, zs = [3, 6], []
        x, z = m.canonical(xs, zs, [0, 1, 2], "X")
        self.assertEqual(len(x), 1)
        self.assertEqual(m.pairing(x, z), [1])
        # Deliberately nonsymmetric pairing, distinguishes inverse/transpose.
        xs, zs = [1, 2, 4], [3, 6, 4]
        for keep in ("X", "Z"):
            x, z = m.dualize(xs, zs, keep)
            self.assertEqual(m.pairing(x, z), [1, 2, 4])
            self.assertEqual(x if keep == "X" else z, xs if keep == "X" else zs)

    def test_rref_order_invariance(self):
        order = [2, 0, 1]
        self.assertEqual(m.rref([3, 6, 5], order), m.rref([5, 3, 6, 0], order))

    def test_gross(self):
        result, rows = m.evaluate()
        self.assertEqual(result["bravyi_bits"], "010010000011")
        self.assertEqual(result["bravyi_paper_difference"]["hamming"], 5)
        self.assertEqual(result["candidate_count"], 16)
        self.assertEqual(len({r["candidate"] for r in rows}), 16)
        self.assertEqual([r["candidate"] for r in rows],
                         [name for name, _, _ in m.candidates()])
        for record in result["candidates"]:
            self.assertTrue(all(record["checks"].values()))
            self.assertEqual(len(record["X_rows_hex"]), 12)
            self.assertEqual(record["paper_difference"],
                             m.difference(record["bitstring"], result["target"]))
        self.assertFalse(result["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
