import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from graphqec_bb144_full import HERE, bb


class FullBudgetTest(unittest.TestCase):
    def test_block_coverage_and_rate(self):
        counts = bb.read(HERE / "counts.json")
        early = bb.read(bb.HERE / "counts.json")
        for small, full in zip(early, counts, strict=True):
            self.assertEqual(small["meta"], full["meta"])
            self.assertEqual(small["blocks"], full["blocks"][:1])
        hist = bb.aggregate(counts)
        self.assertEqual(sum(hist), 400000)
        result = bb.compare(hist)
        self.assertEqual(result, bb.read(HERE / "metrics.json")["comparisons"][0])
        q = sum(i * n for i, n in enumerate(hist)) / (12 * 400000)
        self.assertAlmostEqual((1 - (1 - 2 * q) ** (1 / 12)) / 2, result["local"])
        delta = abs(result["difference"])
        self.assertEqual(
            result["verdict"],
            "within"
            if delta < result["narrow_3se"]
            else "outside"
            if delta > result["wide_3se"]
            else "undetermined",
        )

    def test_duplicate_and_missing_blocks(self):
        data = bb.read(HERE / "counts.json")
        data[0]["blocks"].pop()
        with self.assertRaises(ValueError):
            bb.aggregate(data)
        data[0]["blocks"].append(copy.deepcopy(data[0]["blocks"][0]))
        with self.assertRaises(ValueError):
            bb.aggregate(data)
