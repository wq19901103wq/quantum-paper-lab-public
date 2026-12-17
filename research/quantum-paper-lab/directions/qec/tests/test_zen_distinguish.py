import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "zen_distinguish.py"


sys.path.insert(0, str(SCRIPT.parent))
import zen_distinguish as zd


class DistinguishTests(unittest.TestCase):
    def test_effective_shots_and_pairwise_z(self):
        q, A, n = 0.01, 0.8, 10_000_000
        se = zd.sigma(q,A)
        self.assertAlmostEqual(se, math.sqrt(0.0099/8_000_000))

    def test_both_tails(self):
        for n, z in [(20, zd.Z_FAMILY), (280, zd.Z_ALL)]:
            self.assertAlmostEqual(math.erfc(z/math.sqrt(2))*n, .05, places=12)

    def test_reproducible_saved_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                           check=True, capture_output=True, text=True)
            data = json.loads(output.read_text())
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(data["curve_count"], 16)
            self.assertEqual(len(data["all_pairs"]), 120)
            self.assertEqual(data["points_passed"]["0"], 13)
            self.assertEqual(data["points_passed"]["msmt"], 20)
            self.assertEqual(data["global_flag_pass"], [1,3,4,10,14])
            self.assertEqual(len(output.with_name("comparison.csv").read_text().splitlines()), 321)
            pairs = [r for r in data["all_pairs"] if r["over_280"] is not None]
            self.assertEqual(len(pairs), 14)
            self.assertEqual([r["right"] for r in pairs if not r["over_20"]], [6])
            self.assertEqual([r["right"] for r in pairs if not r["over_280"]], [2,6])
            for r in pairs:
                self.assertEqual(r["max_z"],max(r["z"]))
            self.assertEqual(output.with_name("comparison.csv").read_text().splitlines()[0].count(","), 12)


if __name__ == "__main__":
    unittest.main()
