"""Offline acceptance tests; only temporary directories are written."""

import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "queue_replay", ROOT / "scripts/atomflow_queue.py"
)
q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(q)


class QueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(q.INPUT.read_text())
        cls.metrics, cls.rows = q.calculate(cls.source)

    def test_full_figure(self):
        self.assertEqual(self.metrics["input_count"], 22)
        self.assertEqual(self.metrics["distance_um"], 668)
        for name, n in (("generation", 22), ("slow", 44), ("fast", 44)):
            s = self.metrics["series"][name]
            self.assertEqual((s["boundaries"], s["passed_1px"]), (n, n))
            self.assertLessEqual(s["max_error_px"], 1)
            if name != "generation":
                self.assertTrue(s["figure_idle_pattern_matches"])
        self.assertEqual(self.metrics["series"]["slow"]["idle_count"], 0)
        self.assertEqual(self.metrics["series"]["fast"]["idle_count"], 21)

    def test_closed_form_independent_random_and_suffix(self):
        rng = random.Random(20261216)
        for _ in range(100):
            a, d = [], []
            time = 3.0
            for i in range(rng.randint(2, 30)):
                time += rng.uniform(0.01, 2)
                a.append(time)
                d.append(rng.uniform(0.01, 3))
            starts, finishes, gaps = q.fifo(a, d)
            ps, pf, idle = q.prefix_queue(a, d)
            for i in range(len(a)):
                # Explicit maximum of all suffix sums, no running peak.
                suffix_finish = max(a[j] + sum(d[j : i + 1]) for j in range(i + 1))
                self.assertAlmostEqual(finishes[i], suffix_finish, places=10)
                self.assertAlmostEqual(finishes[i], pf[i], places=10)
                self.assertAlmostEqual(starts[i], ps[i], places=10)
            self.assertAlmostEqual(sum(gaps), idle, places=10)

    def test_threshold_boundary_and_limiting_move(self):
        for name, limiting in (("slow", 1), ("fast", 6)):
            s = self.metrics["series"][name]
            self.assertEqual(s["critical"]["limiting_move_index"], limiting)
            self.assertLessEqual(s["critical_idle_ms"], q.EPS)
            self.assertLessEqual(s["below_critical_idle_ms"], q.EPS)
            self.assertGreater(s["above_critical_idle_ms"], q.EPS)
            self.assertGreater(
                s["average_estimate"]["actual_idle_ms_at_estimated_boundary"], 0.1
            )
        self.assertAlmostEqual(
            self.metrics["series"]["fast"]["critical"]["rate_multiplier"],
            6.46040076335878,
        )
        self.assertAlmostEqual(
            self.metrics["series"]["slow"]["min_no_idle_slack_ms"], 0.11007407407407488
        )
        # Translation must not change a fixed-first threshold.
        a = [m[0] for m in self.source["moves"]]
        d = [(0.12 + m[1] / 550) for m in self.source["moves"]]
        self.assertAlmostEqual(
            q.threshold(a, d)["interval_multiplier"],
            q.threshold([x + 100 for x in a], d)["interval_multiplier"],
        )

    def test_hand_computable_queue_and_prefix_trap(self):
        self.assertEqual(
            q.fifo([4, 5, 10], [2, 2, 1]), ([4, 6, 10], [6, 8, 11], [0, 0, 2])
        )
        # Average throughput can pass even though an early arrival causes idle.
        a, d = [4, 6, 7], [1, 10, 1]
        self.assertGreater(sum(d) / 3, (a[-1] - a[0]) / 2)
        self.assertEqual(q.threshold(a, d)["interval_multiplier"], 0.5)
        self.assertEqual(sum(q.fifo(a, d)[2]), 1)

    def test_public_subset_and_denominators(self):
        p = self.metrics["public_table"]
        self.assertEqual((p["runs"], p["paper_runs"]), (5, 10))
        self.assertEqual(p["before_cleaning_moves"], 29)
        self.assertAlmostEqual(p["total_ms"]["mean"], 25.44)
        self.assertAlmostEqual(p["total_ms"]["population_std"], 0.25768197453450176)
        self.assertAlmostEqual(p["total_ms"]["delta_mean"], 0.14)
        self.assertAlmostEqual(p["image_subtracted_residual_ms"]["mean"], 23.04)
        conditional = p["conditional_rearrangement_assuming_interface_0p6_ms"]
        self.assertAlmostEqual(conditional["mean"], 22.44)
        self.assertAlmostEqual(conditional["delta_mean"], 0.14)
        self.assertIsNone(p["interface_ms"]["measured"])
        self.assertAlmostEqual(p["adjacent_21_ms"]["mean"], 1.02)
        self.assertAlmostEqual(p["first_sequence_adjacent_mean_ms"], 21.8 / 21)
        self.assertEqual(round(p["first_sequence_adjacent_mean_ms"], 2), 1.04)
        self.assertNotAlmostEqual(
            p["first_sequence_total_divide_22_ms"], 1.04, places=2
        )

    def test_cli_reproducible_in_new_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new" / "metrics.json"
            command = [
                sys.executable,
                "-B",
                str(ROOT / "scripts/atomflow_queue.py"),
                "--output",
                str(out),
            ]
            subprocess.run(command, cwd=tmp, check=True)
            first = (out.read_bytes(), out.with_name("comparison.csv").read_bytes())
            subprocess.run(command, cwd=tmp, check=True)
            self.assertEqual(
                first, (out.read_bytes(), out.with_name("comparison.csv").read_bytes())
            )
            self.assertFalse(json.loads(first[0])["paper_reproduced"])

    def test_bad_input(self):
        broken = json.loads(json.dumps(self.source))
        broken["moves"].pop()
        with self.assertRaises(ValueError):
            q.calculate(broken)


if __name__ == "__main__":
    unittest.main()
