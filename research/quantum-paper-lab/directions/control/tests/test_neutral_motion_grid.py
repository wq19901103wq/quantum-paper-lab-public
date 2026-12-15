"""Independent checks for the Fig. 3D phase-grid comparison."""
import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("grid", ROOT / "scripts/neutral_motion_grid.py")
grid = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grid)

TOL = 0.00022184300341296929


class PhaseGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "metrics.json"
        cls.result = grid.run(cls.out, dt=0.05, skip_equal=True, step_halving=False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reference_and_tolerance(self):
        self.assertEqual(self.result["tolerance"], TOL)
        self.assertEqual(self.result["reference"]["moving"],
                         {2: 0.07515358361774743, 3: 0.0726962457337884,
                          4: 0.0636518771331058, 5: 0.052969283276450514})

    def test_archived_random_baseline(self):
        base = self.result["baseline_archived_random_mean"]
        for n in (2, 3, 4, 5):
            self.assertAlmostEqual(base["printed"][n],
                                   [0.14084577720356328, 0.13567053277878824,
                                    0.12016079887162054, 0.10302313251364917][n - 2],
                                   places=12)
            self.assertAlmostEqual(base["half"][n],
                                   [0.07535061247813622, 0.07201085127868702,
                                    0.0632922321823064, 0.053876092605952074][n - 2],
                                   places=12)

    def test_printed_grid_all_fail_half_static_passes(self):
        c = self.result["common_phase"]
        self.assertFalse(any(c["moving_mean_quarter"]["printed"][n]["passed"]
                             for n in (2, 3, 4, 5)))
        self.assertFalse(any(c["moving_mean_quarter"]["half"][n]["passed"]
                             for n in (2, 3, 4, 5)))
        self.assertTrue(all(c["static"]["half"][n]["passed"] for n in (2, 3, 4, 5)))
        self.assertFalse(any(c["static"]["printed"][n]["passed"]
                             for n in (2, 3, 4, 5)))
        # Quarter and eighth means agree because the grid adds four more phases
        # around the same circle (exact to ~1e-8 at this dt).
        for n in (2, 3, 4, 5):
            self.assertAlmostEqual(c["moving_mean_eighth"]["half"][n]["value"],
                                   c["moving_mean_quarter"]["half"][n]["value"],
                                   places=6)


class BrightReductionTests(unittest.TestCase):
    def test_bright_matches_full_for_inphase(self):
        # Reduced bright-state rows equal the full branch solver per subset size
        # and the equal-weight N-atom average equals the binomial combination.
        for a in (1.0, 0.5):
            y = grid.branch_system(a, 0.05, [0.0] * 5, 32)
            for m in range(1, 6):
                loss, balance = grid.bright_run(a, 0.05, m, 0.0)
                for mask in range(1, 32):
                    if mask.bit_count() == m:
                        self.assertAlmostEqual(loss, y[mask][6], places=11)
                self.assertLess(abs(balance), 1e-6)
            for n in (2, 3, 4, 5):
                combo = math.fsum(math.comb(n, m) * grid.bright_run(a, 0.05, m, 0.0)[0]
                                  for m in range(1, n + 1)) / (1 << n)
                avg = math.fsum(row[6] for row in y[:1 << n]) / (1 << n)
                self.assertAlmostEqual(combo, avg, places=11)

    def test_driven_stages_agree_with_original_vector_solver(self):
        # Independently evaluated with neutral_motion._evolve at dt=0.05.
        # Freezing the incident pulse or coupling within a step fails this test.
        for a, in_phase, spaced in [(1., .05142331399804859, .10059202363473588),
                                    (.5, .026130267067003714, .05258416038398417)]:
            self.assertAlmostEqual(grid.bright_run(a, .05, 5, 0.)[0], in_phase, places=12)
            self.assertAlmostEqual(grid.equal_spaced(a, .05, 0., 5)[0], spaced, places=12)

    def test_static_reference_anchor(self):
        # Static g=3 losses reproduced independently (archived neutral-gates run).
        for a, expected in ((0.5, (0.06611102907976159, 0.06426237549742918,
                                  0.05737012483146391, 0.049657708163940266)),
                            (1.0, (0.12603156794359444, 0.12317320970514081,
                                   0.11054365712396111, 0.09615742844309802))):
            vals = grid.common_loss(a, 0.05, 0.0, static=True)
            for n, exp in zip((2, 3, 4, 5), expected):
                self.assertAlmostEqual(vals[n], exp, places=6)

    def test_equal_spaced_offset_independence(self):
        for a in (1.0, 0.5):
            v0 = grid.equal_spaced(a, 0.05, 0.0, 5)[0]
            v1 = grid.equal_spaced(a, 0.05, math.pi / 2, 5)[0]
            self.assertLess(abs(v0 - v1), 1e-6)

    def test_step_halving_convergence(self):
        for a in (1.0, 0.5):
            for n in (2, 5):
                coarse = grid.equal_spaced(a, 0.05, 0.0, n)[0]
                fine = grid.equal_spaced(a, 0.025, 0.0, n)[0]
                self.assertLess(abs(coarse - fine), 1e-6)
        for a in (1.0, 0.5):
            coarse = grid.common_loss(a, 0.05, math.pi / 2)
            fine = grid.common_loss(a, 0.025, math.pi / 2)
            for n in (2, 3, 4, 5):
                self.assertLess(abs(coarse[n] - fine[n]), 1e-6)


class CliFormatTests(unittest.TestCase):
    def test_cli_determinism_rectangular_lf(self):
        with tempfile.TemporaryDirectory() as td:
            one = Path(td) / "a/metrics.json"
            two = Path(td) / "b/metrics.json"
            cmd = [sys.executable, "-B", str(ROOT / "scripts/neutral_motion_grid.py"),
                   "--output", str(one), "--dt", "0.05", "--skip-equal",
                   "--no-step-halving"]
            subprocess.run(cmd, check=True, cwd=ROOT)
            subprocess.run(cmd + ["--output", str(two)], check=True, cwd=ROOT)
            for name in ("metrics.json", "comparison.csv"):
                a = (one.parent / name).read_bytes()
                b = (two.parent / name).read_bytes()
                self.assertEqual(a, b)
                self.assertNotIn(b"\r", a)
            data = json.loads(two.read_text())
            json.dumps(data, allow_nan=False)          # no NaN/Infinity
            text = two.read_text()
            self.assertNotIn("elapsed", text)
            self.assertNotIn("/private", text)          # no absolute system paths
            self.assertNotIn("neutral-gates-20261214", text)
            with (two.parent / "comparison.csv").open(newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0],
                             ["model", "kind", "grid", "phase", "N", "paper",
                              "value", "difference", "tolerance", "passed"])
            self.assertEqual(len(rows), 73)            # 1 header + 64 moving + 8 static
            self.assertEqual({len(r) for r in rows}, {10})


if __name__ == "__main__":
    unittest.main()
