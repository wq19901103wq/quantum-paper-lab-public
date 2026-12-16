import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_survival as survival


class SurvivalTests(unittest.TestCase):
    def test_ratio_scores_and_moment_bounds(self):
        # Two overlapping survivor sets with different energies.
        a = (2, [3], [2], (True, True, False), (2, 4, math.nan))
        b = (2, [7], [8], (False, True, True), (math.nan, 5, 9))
        common = [(False, True, False)]
        sa, ca = survival.point_energy([a], 2, 3, common)
        sb, cb = survival.point_energy([b], 2, 7, common)
        self.assertEqual((ca, cb), (4, 5))
        self.assertAlmostEqual(
            survival.cluster_se([y - x for x, y in zip(sa, sb)]), math.sqrt(5.25)
        )
        bound = survival.score_bound((([a], 2, 3, -1), ([b], 2, 7, 1)), 0)
        self.assertLessEqual(math.sqrt(5.25), bound)
        self.assertEqual(survival.common_interval([a], common, 0), (2, 4))
        self.assertEqual(survival.common_interval([b], common, 0), (5, 9))
        # Identical observed score vectors must cancel, including shared survival.
        self.assertEqual(survival.cluster_se([y - x for x, y in zip(sa, sa)]), 0)

    def test_cli_and_reference(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "replay/peters-survival/metrics.json"
            command = [
                sys.executable,
                "-B",
                str(survival.ROOT / "scripts/peters_survival.py"),
                "--output",
                "replay/peters-survival/metrics.json",
            ]
            subprocess.run(command, cwd=work, check=True)
            csv_path = path.with_name("comparison.csv")
            first = (path.read_bytes(), csv_path.read_bytes())
            subprocess.run(command, cwd=work, check=True)
            self.assertEqual(first, (path.read_bytes(), csv_path.read_bytes()))
            self.assertNotIn(str(survival.ROOT).encode(), first[0])
            result = json.loads(first[0])
            with csv_path.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 100)
        self.assertEqual(result["test_clusters"], 1000)
        self.assertEqual(result["original_points_passing"], 97)
        self.assertEqual(result["original_outside_times_ms"], [0.0, 0.0273, 1.2285])
        self.assertEqual(
            (result["author_survivors"], result["trained_survivors"]), (4090, 4015)
        )
        self.assertEqual(
            [int(r["index"]) for r in rows if r["test_se_exact"]], list(range(100))
        )
        self.assertAlmostEqual(float(rows[20]["test_se_exact"]), 3.16082498)
        for i in range(100):
            r = result["points"][i]
            self.assertAlmostEqual(r["common_delta"] + r["composition"], r["delta"])
            self.assertAlmostEqual(
                r["trained_only_shift"] - r["author_only_shift"], r["composition"]
            )
            self.assertLessEqual(r["test_se_exact"], r["test_se_upper"])
            self.assertTrue(r["common_lower"] <= r["common_delta"] <= r["common_upper"])
        self.assertEqual(
            [
                r["index"]
                for r in result["points"]
                if not r["test_low"] <= 0 <= r["test_high"]
            ],
            [0, 1],
        )
        self.assertFalse(
            any(r["test_interval_beyond_original_tolerance"] for r in result["points"])
        )

    def test_reject_partial_or_corrupted_pairs(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "paired.csv"
            lines = (survival.ROOT / survival.PAIRED).read_text().splitlines()
            for altered in (lines[:-1], lines[:1] + ["0,100000,0,0"] + lines[2:]):
                path.write_text("\n".join(altered))
                with self.assertRaises(ValueError):
                    survival.analyze(survival.ROOT, path)


if __name__ == "__main__":
    unittest.main()
