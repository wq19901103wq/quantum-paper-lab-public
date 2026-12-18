"""Independent checks of shared-p inversion and Fig. 7 switch coordinates."""

import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import mek_prefix_cost as m


class PrefixCostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.build()

    def test_twenty_table_bands_have_reproducible_monotone_inverse(self):
        self.assertEqual(len(self.data["table"]), 20)
        for row in self.data["table"]:
            lo, hi = row["p_interval"]
            self.assertLessEqual(lo, hi)
            self.assertAlmostEqual(
                float(
                    m.model.schedule(row["sequence"], (Fraction(str(lo)), Fraction(1)))[
                        0 if row["axis"] == "error" else 1
                    ]
                ),
                row["output_lo"],
                delta=row["output_lo"] * 1e-10,
            )

    def test_joint_intersection_and_minimum_conflict(self):
        sets = self.data["minimum_incompatible_sets"]
        self.assertTrue(sets)
        self.assertTrue(all(len(x["constraints"]) == 2 for x in sets))
        shared = self.data["shared_p"]
        self.assertFalse(shared["p_0_01_in_all"])
        self.assertGreater(
            shared["all_20_constraints"][0], shared["all_20_constraints"][1]
        )

    def test_fig7_switch_coordinates_and_uncertainty_are_separate(self):
        switches = self.data["fig7_switches"]
        self.assertEqual(len(switches), 13)
        for r in switches:
            seq = r["left_sequence"]
            actual = float(m.model.schedule(seq)[0])
            lo, hi = r["target_sensitivity"]
            self.assertEqual(lo <= actual <= hi, r["p_0_01_in_sensitivity"])
            self.assertTrue(r["p_0_01_in_sensitivity"])
        self.assertEqual(sum(x["menu"] == "pure_B" for x in switches), 3)
        self.assertTrue(
            all(
                x["p_fixed_calibration"][0] <= x["p_fixed_calibration"][1]
                for x in switches
            )
        )
        self.assertTrue(all(x["gap_pt"] > 0 for x in switches))

    def test_cli_json_csv_are_portable_and_lf(self):
        with tempfile.TemporaryDirectory(
            dir=Path(__file__).resolve().parents[1]
        ) as temp:
            path = Path(temp) / "result" / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "mek_prefix_cost.py"),
                    "--output",
                    str(path),
                ],
                check=True,
            )
            raw = path.read_bytes()
            self.assertNotIn(temp.encode(), raw)
            csv_data = (path.parent / "comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv_data)
            with (path.parent / "comparison.csv").open(newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 20)
            self.assertEqual(json.loads(raw), self.data)


if __name__ == "__main__":
    unittest.main()
