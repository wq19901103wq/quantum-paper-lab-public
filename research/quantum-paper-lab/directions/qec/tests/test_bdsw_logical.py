import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_logical as l


class LogicalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = l.evaluate()

    def test_original_failure_is_retained(self):
        self.assertFalse(self.m["original_fixed_labels_passed"])
        self.assertEqual(self.m["fixed_label_amplitude_error"], 0.25)
        self.assertEqual(self.m["uncorrected_Fe_min"], 0)

    def test_all_branches_and_phases(self):
        self.assertEqual(self.m["nonzero_branches"], 16)
        self.assertEqual(self.m["zero_branches"], 240)
        self.assertEqual(len({r["measurement"] for r in self.m["rows"]}), 16)
        expected = (-1, -1, 1, 1, -1, -1j, -1, -1, 1j, -1, -1, -1j, 1, 1, 1j, -1)
        for row, phase in zip(self.m["rows"], expected):
            matrix = [[complex(*z) for z in r] for r in row["residual"]]
            self.assertLess(l.distance(matrix, l.c.scaled(l.c.X, phase)), l.TOL)

    def test_fixed_recovery_and_reference(self):
        self.assertTrue(self.m["supplemental_fixed_correction_passed"])
        self.assertLess(self.m["corrected_channel_error"], l.TOL)
        self.assertLess(abs(self.m["corrected_Fe_min"] - 1), l.TOL)
        self.assertEqual(self.m["coherent_cross_checks"], 1024)
        self.assertLess(self.m["coherent_cross_error"], l.TOL)

    def test_superposition_sensitive(self):
        # Unequal complex amplitudes expose X; |+> alone would miss it.
        v = (3 / 5, 4j / 5)
        for _, ks in l.branches():
            k = next(
                k for k in ks if sum(abs(z) ** 2 for row in k for z in row) > l.TOL
            )
            h = l.c.mm(l.c.X, k)
            out = [sum(h[i][j] * v[j] for j in range(2)) for i in range(2)]
            self.assertLess(abs(abs(l.c.inner(v, out)) ** 2 - 1), l.TOL)

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "metrics.json"
            l.run(p)
            first = p.read_bytes(), p.with_name("comparison.csv").read_bytes()
            l.run(p)
            self.assertEqual(
                first, (p.read_bytes(), p.with_name("comparison.csv").read_bytes())
            )
            self.assertNotIn(b"\r", first[1])
            self.assertEqual(json.loads(first[0])["branches"], 256)


if __name__ == "__main__":
    unittest.main()
