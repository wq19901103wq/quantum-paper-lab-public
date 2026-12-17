import json
import math
from pathlib import Path
import statistics
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_five_cells as replay
import fern_five_precision as fp


class PrecisionTests(unittest.TestCase):
    def test_fixed_budgets_and_disjoint_streams(self):
        plans = [fp.plan(*key) for key in fp.FACTORS]
        self.assertEqual(
            sum(p["trees_per_group"] * len(p["seeds"]) for p in plans), 404750336
        )
        streams = {seed for p in plans for seed in p["seeds"]}
        self.assertEqual(len(streams), 9 * 128)
        self.assertTrue(
            streams.isdisjoint(
                fp.first.seed(t, l, g) for t, l in fp.FACTORS for g in range(64)
            )
        )

    def test_jackknife_and_direct_bracket(self):
        cfg = fp.plan("III", 4)
        n = cfg["trees_per_group"]
        offsets = [(i - 63.5) * 1e-6 for i in range(128)]
        center = cfg["ref_pct"]

        def measure(grid):
            return dict(
                grid=grid,
                sums=[[[n * (p - center - d), n, n] for p in grid] for d in offsets],
            )

        result = fp.evaluate(cfg, measure)
        self.assertAlmostEqual(result["local_pct"], center, places=9)
        self.assertAlmostEqual(
            result["se_pp"], statistics.stdev(offsets) / math.sqrt(128), delta=2e-9
        )
        self.assertTrue(result["passed"])
        self.assertEqual(result["min_effective_trees"], 128 * n)

    def test_invalid_sampling(self):
        for kind in ("bad seed", "missing batch", "changed weight", "missing grid"):
            batches = json.loads((replay.HERE / "batches.json").read_text())[:1]
            d = batches[0]
            if kind == "bad seed":
                d["config"]["seeds"][0] += 1
            elif kind == "missing batch":
                d["measurements"][0]["sums"].pop()
            elif kind == "changed weight":
                d["measurements"][0]["sums"][0][4][1] *= 0.5
            else:
                d["measurements"].pop(0)
            with self.assertRaises(ValueError):
                replay.reproduce(batches)

    def test_every_completed_cell(self):
        data = json.loads((replay.HERE / "batches.json").read_text())
        m = replay.reproduce(data)
        for entry, row in zip(data, m["comparisons"], strict=True):
            self.assertEqual(row["trees"], 128 * entry["config"]["trees_per_group"])
            if not row["assessed"]:
                self.assertFalse(row["passed"])
                continue
            self.assertLessEqual(row["bracket_hi"] - row["bracket_lo"], 1e-10)
            self.assertEqual(
                row["passed"], max(abs(row["delta_pp"]), 3 * row["se_pp"]) <= 0.0005
            )
            self.assertAlmostEqual(
                row["local_pct"] - row["ref_pct"], row["delta_pp"], places=12
            )
