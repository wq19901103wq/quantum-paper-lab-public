import tempfile
import json
import subprocess
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_two_depths as f


class FernTwoDepthsTests(unittest.TestCase):
    def test_fixed_grid_grouped_smoke_and_reweight_root(self):
        probe = subprocess.run(["c++", "--version"], capture_output=True, text=True)
        if probe.returncode and "xcode-select" in probe.stderr:
            self.skipTest(
                "Apple C++ toolchain unavailable: xcode-select has no developer directory"
            )
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "fern_two_depths"
            f.build(exe)
            rows = f.sample(3, 4, 12, 71, exe)
        self.assertEqual(len(rows), 4 * 21)
        self.assertEqual({r["group"] for r in rows}, {0, 1, 2, 3})
        self.assertEqual({r["trees"] for r in rows}, {12})
        self.assertEqual(sorted({round(r["p"], 8) for r in rows})[10], round(f.P0, 8))
        f.validate(rows, 4, 12)
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "fern_two_depths"
            f.build(exe)
            # First two complete groups match the stored production run.
            replay = f.sample(3, 2, f.budget(3), 20261221, exe)
        for r, t in zip(replay, json.loads(f.BATCH.read_text())["3"][:42], strict=True):
            for key in t:
                self.assertAlmostEqual(r[key], t[key], delta=1e-8)

    def test_production(self):
        data = f.calculate(archive=json.loads(f.BATCH.read_text()))
        self.assertEqual(len(data["high_levels"]), 5)
        for row in data["high_levels"]:
            self.assertTrue(row["meets_both_0_0005_gates"])
            self.assertEqual(len(row["delete_group_roots"]), 32)
            self.assertGreater(row["effective_sample_size"], 0.98 * row["total_trees"])

    def test_low_level_exact_regression(self):
        from fern_five_two import root

        expected = (0.11354609760950041, 0.11239678546523901, 0.11230649867065434)
        for level, p0 in enumerate(expected):
            _, p, h = root(level)
            self.assertAlmostEqual(p, p0, places=12)
            self.assertAlmostEqual(h, 1, places=9)


if __name__ == "__main__":
    unittest.main()
