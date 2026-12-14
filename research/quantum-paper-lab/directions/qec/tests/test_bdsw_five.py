"""Exhaustive deterministic checks; preserve the published matrix discrepancy."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_five as b


class BDSWFiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = b.evaluate()

    def test_reference_complete_and_single_error_coverage(self):
        refs = b.references()
        self.assertEqual([int(r["i"]) for r in refs], list(range(1, 17)))
        self.assertEqual({r["initial"] for r in refs}, {b.string(x) for x in b.single_errors()})
        self.assertEqual(refs[0], dict(i="1", initial="0000000000",
                                      final="0000000001", measurement="0001"))

    def test_table3_figure18_exact(self):
        for ref in b.references():
            with self.subTest(i=ref["i"]):
                output = b.circuit(ref["initial"])
                self.assertEqual(b.string(output), ref["final"])
                self.assertEqual(b.string(b.measurement(output)), ref["measurement"])

    def test_exhaustive_bijections_and_inverses(self):
        for transform, inverse in ((b.circuit, lambda y: b.circuit(y, inverse=True)),
                                    (b.affine, b.affine_inverse)):
            outputs = [transform(x) for x in range(1024)]
            self.assertEqual(len(set(outputs)), 1024)
            for x, y in enumerate(outputs):
                self.assertEqual(inverse(y), b.bits(x))

    def test_original_discrepancy_preserved(self):
        self.assertEqual(self.metrics["implementations_equal"], 512)
        bad = [r for r in self.rows if not r["final_match"]]
        self.assertEqual([(r["implementation"], r["i"]) for r in bad],
                         [("eq77_78", "2"), ("eq77_78", "4")])
        self.assertEqual(self.metrics["diagnostic_amended_equal"], 1024)
        self.assertEqual(self.metrics["matrix_differences"],
                         [dict(row=8, column=2, paper=0, circuit=1),
                          dict(row=9, column=2, paper=1, circuit=0)])

    def test_single_error_recovery(self):
        lookup = b.recovery_map(b.circuit)
        self.assertEqual(len(lookup), 16)
        for x in b.single_errors():
            self.assertEqual(b.recover(b.circuit(x), lookup), (0, 0))
        broken = b.recovery_map(b.affine)
        self.assertEqual(len(broken), 14)
        self.assertEqual(sum(len(v) > 1 for v in broken.values()), 2)
        self.assertIsNone(b.recover(b.affine(0), broken))

    def test_operation_accounting(self):
        self.assertEqual(len(b.LAYERS), 12)
        self.assertEqual(len(b.GATES), 14)
        self.assertEqual(sum(g[0] == "BXOR" for g in b.GATES), 7)
        self.assertEqual(b.circuit(0), b.OFFSET)
        with self.assertRaises(ValueError):
            b.bits(1024)


if __name__ == "__main__":
    unittest.main()
