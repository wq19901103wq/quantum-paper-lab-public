import importlib.util
from pathlib import Path
import unittest
import csv

P = Path(__file__).resolve().parents[1] / "scripts/sivak_transfer.py"
spec = importlib.util.spec_from_file_location("transfer", P)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TransferTests(unittest.TestCase):
    def toy(self):
        return {
            (a, s, d, t): (t + 1, 2 * (t + 1), True)
            for a in m.AXES
            for s in m.SOURCES
            for d in (13, 15)
            for t in range(6)
        }

    def test_arithmetic_minimum(self):
        data = self.toy()
        self.assertEqual(m.slope(data, "caption", "paper", 13, range(6)), 2)
        self.assertIsNone(m.evaluate(data, [0, 1, 2, 3], (13, 15)))
        data["caption", "r2", 15, 5] = (6, 24, True)
        fit = m.evaluate(data, list(range(6)), (13, 15))
        # sum x²=91; extra xy=72; mean of runs adds 24/91.
        self.assertAlmostEqual(fit["caption"][15]["mean"], 2 + 24 / 91)

    def test_boundaries_ties(self):
        data = self.toy()
        self.assertEqual(m.common(data, (13, 15), 5), [0, 1, 2, 3])
        self.assertEqual(m.common(data, (13, 15), 5.1), [0, 1, 2, 3, 4])
        self.assertEqual(list(m.probes([[2, 5]], [2, 3, 3, 5])), [2.5, 3, 4, 5])

    def test_joint_eligibility(self):
        data = self.toy()
        data["caption", "r1", 15, 0] = (1, 2, False)
        self.assertIn(0, m.common(data, (13,)))
        self.assertNotIn(0, m.common(data, (13, 15)))
        self.assertEqual(len(m.common(data, (13, 15))), 5)

    def test_regression(self):
        result, rows = m.analyze()
        self.assertEqual(len(rows), 42)
        for tol in ("0.1", "0.01"):
            e = result["transfer"][tol]["endpoints"]
            self.assertGreaterEqual(e["n"][1], 5)
            if tol == "0.1":
                self.assertEqual(e["n"][0], 3)
                self.assertTrue(e["insufficient"])
            self.assertTrue(e["changes"]["caption"]["all_same_direction"])
        e = result["extended_fixed"]["endpoints"]
        self.assertEqual(e["epoch_sets"], [list(range(220, 340, 10))])
        self.assertAlmostEqual(
            e["changes"]["caption"]["local_change"][0], -0.047797389078770736, places=9
        )
        with (m.BASE / "extended/centres.csv").open() as f:
            a = [
                r
                for r in csv.DictReader(f)
                if r["axis"] == "caption" and r["source"] == "paper" and r["d"] == "13"
            ]
        expected = sum(float(r["x"]) * float(r["y"]) for r in a) / sum(
            float(r["x"]) ** 2 for r in a
        )
        self.assertAlmostEqual(
            e["fits"]["caption"]["13"]["paper"][0], expected, places=9
        )


if __name__ == "__main__":
    unittest.main()
