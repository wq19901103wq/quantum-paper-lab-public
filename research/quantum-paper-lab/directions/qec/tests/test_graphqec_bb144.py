import copy
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bb144 as bb


class Table1Test(unittest.TestCase):
    def test_committed_counts(self):
        data = bb.read(bb.HERE / "counts.json")
        h = bb.aggregate(data)
        row = bb.compare(h)
        self.assertEqual(row["shots"], 4000)
        self.assertEqual(row["verdict"], "incomplete")
        self.assertIsNone(row["narrow_3se"])
        self.assertAlmostEqual(row["author"], 9.55e-5, delta=5e-8)
        q = row["local_bits"] / (12 * sum(h))
        self.assertAlmostEqual(1 - (1 - 2 * row["local"]) ** 12, 2 * q)

    def test_full_synthetic_and_cluster_errors(self):
        # 5497 errors on 1273 shots, split between 4 and 5 per shot.
        h = [400000 - 1273, 0, 0, 0, 868, 405] + [0] * 7
        row = bb.compare(h)
        self.assertEqual(row["local_bits"], 5497)
        self.assertEqual(row["verdict"], "within")
        self.assertAlmostEqual(row["narrow_3se"], 3 * math.sqrt(2) * row["local_se"])
        self.assertEqual(bb.compare([400000] + [0] * 12)["verdict"], "outside")
        with self.assertRaises(ValueError):
            bb.compare([1000] + [0] * 12)

    def test_corrupt_stream(self):
        data = bb.read(bb.HERE / "counts.json")
        for key, value in [
            ("seed", 424242),
            ("input", data[0]["meta"]["input"]),
            ("params", 0),
        ]:
            bad = copy.deepcopy(data)
            bad[1]["meta"][key] = value
            with self.assertRaises(ValueError):
                bb.aggregate(bad)
        for key, value in [
            ("prediction", data[0]["blocks"][0]["prediction"]),
            ("block", 1),
            ("histogram", [249] + [0] * 12),
        ]:
            bad = copy.deepcopy(data)
            bad[1]["blocks"][0][key] = value
            with self.assertRaises(ValueError):
                bb.aggregate(bad)
        with self.assertRaises(ValueError):
            bb.aggregate(data[:-1])


if __name__ == "__main__":
    unittest.main()
