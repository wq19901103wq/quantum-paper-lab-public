"""Offline tests for interval topology, affine feasibility and archived replay."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "timing", P / "scripts/birnbaum_timing.py"
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TimingTests(unittest.TestCase):
    def test_preimages_keep_disconnected_branches(self):
        self.assertEqual(
            m.inverse([0, 1, 2], [0, 1, 0], 0.5, 0), [[0.5, 0.5], [1.5, 1.5]]
        )
        self.assertEqual(m.inverse([0, 1, 2], [1, 1, 2], 1, 0), [[0, 1]])
        self.assertEqual(m.inverse([0, 2], [0, 2], 1, 0.25, (1, 2)), [[1, 1.25]])

    def test_no_extrapolation(self):
        self.assertEqual(m.inverse([0, 1], [0, 1], 2, 0.1), [])
        with self.assertRaises(ValueError):
            m.interpolate([0, 1], [0, 1], 1.1)

    def test_affine_known_solution_and_contradiction(self):
        out, _ = m.affine([0, 500, 1000], [[[10, 10]], [[410, 410]], [[810, 810]]])
        self.assertTrue(out["feasible"])
        self.assertAlmostEqual(out["scale"], 0.8)
        self.assertAlmostEqual(out["shift_ns"], 10)
        out, _ = m.affine([0, 500, 1000], [[[0, 0]], [[600, 600]], [[1000, 1000]]])
        self.assertFalse(out["feasible"])
        # A convex hull of disconnected bands would incorrectly accept this.
        out, _ = m.affine(
            [0, 500, 1000], [[[0, 0]], [[100, 200], [800, 900]], [[1000, 1000]]]
        )
        self.assertFalse(out["feasible"])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "new" / "metrics.json"
            r = m.run(output)
            self.assertEqual(r["original_within_halfwidth"], 450)
            self.assertEqual(r["original_inside_ink"], 490)
            for key in ("nominal", "exact_eps", "horizontal_ink_only"):
                self.assertFalse(r[key]["affine"]["feasible"])
                lo, hi = r[key]["minimum_vertical_tolerance_bracket"]
                self.assertGreater(lo, m.HALF)
                self.assertLess(hi - lo, 2e-11)
            self.assertEqual(r["exact_eps"]["local_empty_indices"], [492, 493])
            self.assertEqual(
                len((output.parent / "comparison.csv").read_text().splitlines()), 502
            )
            self.assertEqual(json.loads(output.read_text()), r)


if __name__ == "__main__":
    unittest.main()
