"""Verify the independent enlarged run without resampling the whole tree forest."""

import json
import math
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_depol_depth as pilot
import fern_depol_resampled as enlarged


class Expanded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sim = enlarged.configured()
        cls.rows = json.loads((enlarged.HERE / "batches.json").read_text())

    def test_independent_budget(self):
        self.assertEqual(self.sim.GROUPS, 24 * pilot.GROUPS)
        self.assertEqual(len(self.rows), 3 * self.sim.GROUPS)
        self.assertEqual(pilot.STEP, 0.00035)
        self.assertEqual(self.sim.STEP, 0.0002)
        self.assertEqual(len({row[0] for row in self.rows}), len(self.rows))
        old = json.loads((pilot.HERE / "batches.json").read_text())
        self.assertFalse({r[0] for r in old} & {r[0] for r in self.rows})
        for j, row in enumerate(self.rows):
            g, k = divmod(j, 3)
            self.assertEqual(row[0], 5610241218000 + 100000 * k + g)
            self.sim.validate(row, k, g)
        self.assertEqual(self.sim.table(1), pilot.table(1))
        self.assertNotEqual(self.sim.table(0), pilot.table(0))

    def test_partial_or_reordered_groups(self):
        with self.assertRaises(ValueError):
            self.sim.stats(self.rows[:-3])
        bad = self.rows.copy()
        bad[0], bad[3] = bad[3], bad[0]
        with self.assertRaises(ValueError):
            self.sim.stats(bad)

    def test_independent_root_and_jackknife(self):
        result = self.sim.stats(self.rows)
        n = self.sim.GROUPS
        by_group = [[row[3] / row[2] for row in self.rows[k::3]] for k in range(3)]
        sums = list(map(math.fsum, by_group))

        def root(values, target):
            j = 0 if values[1] >= target else 1
            return (target - values[j]) / (values[j + 1] - values[j]) + j - 1

        dx = 0.0002
        estimate = dx * root(sums, n)
        deleted = [
            dx * root([s - v for s, v in zip(sums, obs)], n - 1)
            for obs in zip(*by_group, strict=True)
        ]
        se = statistics.stdev(deleted) * (n - 1) / math.sqrt(n)
        alt = dx * ((n - sums[0]) * 2 / (sums[2] - sums[0]) - 1)
        self.assertAlmostEqual(result["delta_pp"], estimate, places=13)
        self.assertAlmostEqual(result["se_pp"], se, places=13)
        self.assertAlmostEqual(result["sensitivity_pp"], abs(estimate - alt), places=13)
        self.assertAlmostEqual(result["outer_pct"], 6.376753 + alt, places=13)
        self.assertAlmostEqual(result["signed_shift_pp"], estimate - alt, places=13)
        self.assertGreater(result["shift_se_pp"], 0)
        self.assertAlmostEqual(result["local_pct"], 6.37675806516, places=10)
        self.assertLess(result["se_pp"], 6e-6)
        self.assertGreater(result["sensitivity_pp"], 6e-6)
        self.assertFalse(result["threshold_passed"])
        self.assertEqual(
            result["threshold_passed"],
            se <= 6e-6
            and abs(alt - estimate) <= 6e-6
            and abs(estimate) <= 3 * math.hypot(se, 6e-6),
        )
        self.assertAlmostEqual(
            result["local_F"], 1 - 0.03 * (6.376753 + estimate), places=13
        )

    def test_replay_noncentral_group(self):
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "sample"
            self.sim.build(exe)
            row = self.sim.draw(exe, 2, 10001)
            self.sim.validate(row, 2, 10001)
            if sys.platform == "darwin":
                archived = self.rows[3 * 10001 + 2]
                for x, y in zip(row[3:], archived[3:]):
                    self.assertAlmostEqual(x, y, places=6)
