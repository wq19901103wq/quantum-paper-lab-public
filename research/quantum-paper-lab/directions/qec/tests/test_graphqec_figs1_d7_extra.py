"""Stdlib tests for the GraphQEC Fig. S1 d=7 p=0.0045 high-count comparison."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from graphqec_d5 import estimate


class GraphQECFigs1D7Tests(unittest.TestCase):
    def test_archived_rates(self):
        author, _ = estimate(7101, 80_000, 7)
        local, _ = estimate(7538, 80_000, 7)
        self.assertAlmostEqual(author, 0.013766724455800017, places=15)
        self.assertAlmostEqual(local, 0.014694688400834266, places=15)
        self.assertAlmostEqual(local - author, 0.0009279639450342492, places=15)

    def test_archived_extra_run(self):
        out = ROOT / "results/graphqec-figs1-d7-20261216/metrics.json"
        if not out.exists():
            self.skipTest("Fig. S1 d7 extra run not archived yet")
        data = json.loads(out.read_text())
        comp = data["comparison"]
        self.assertEqual(comp["shots"], 400_000)
        self.assertEqual(comp["combined_errors"], 7538 + data["comparison"]["extra_320k_errors"])
        self.assertEqual(len(data["stream_errors"]), 32)
        self.assertAlmostEqual(comp["local_per_round"], estimate(comp["combined_errors"], 400_000, 7)[0], places=15)


if __name__ == "__main__":
    unittest.main()
