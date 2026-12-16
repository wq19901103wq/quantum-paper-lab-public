"""Stdlib tests for the Colmenarez 50M-per-point high-count check."""

import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from colmenarez_highcount import POINTS, SHOTS_PER_POINT
from colmenarez_plus import tolerance


class ColmenarezHighcountTests(unittest.TestCase):
    def test_tolerance_matches_archived_5m_limits(self):
        with (ROOT / "results/colmenarez-plus-20261215/comparison.csv").open() as f:
            archived = {
                (r["layout"], r["scheme"], int(r["d"]), int(r["index"])): r
                for r in csv.DictReader(f)
            }
        for side, key, old_errors, q, h in POINTS:
            if side != "X":
                continue
            row = archived[key]
            self.assertAlmostEqual(tolerance(q, h, 5_000_000), float(row["limit"]), places=18)
            self.assertLess(tolerance(q, h, 55_000_000), tolerance(q, h, 5_000_000))

    def test_archived_highcount_consistency(self):
        out = ROOT / "results/colmenarez-highcount-20261216/metrics.json"
        if not out.exists():
            self.skipTest("high-count run not archived yet")
        data = json.loads(out.read_text())
        self.assertEqual(len(data["points"]), 3)
        for row in data["points"]:
            self.assertEqual(row["new_shots"], SHOTS_PER_POINT)
            self.assertEqual(row["combined_shots"], 55_000_000)
            self.assertEqual(row["combined_errors"], row["old_errors"] + row["new_errors"])
            self.assertEqual(row["outside"], int(abs(row["delta"]) > row["limit"]))


if __name__ == "__main__":
    unittest.main()
