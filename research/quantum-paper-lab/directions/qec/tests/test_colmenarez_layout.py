import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/colmenarez_layout.py"
SPEC = importlib.util.spec_from_file_location("colmenarez_layout", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LayoutComparisonTests(unittest.TestCase):
    def test_fixed_grid_pairs_and_versions(self):
        rows, missing = MODULE.compare()
        self.assertEqual(len(rows), 356)
        self.assertEqual(
            [missing[k] for k in ("rotated", "unrotated", "pair")], [41, 47, 47]
        )
        self.assertEqual(sum(len(r["missing"]) == 2 for r in missing["conditions"]), 41)
        old = {
            MODULE.key(r): float(r["original_limit"]) for r in MODULE.read(MODULE.S4)
        }
        for r in rows:
            k = (r["scheme"], r["d"], r["index"])
            self.assertEqual(
                r["original_gap_allowance"],
                sum(old[(side, *k)] for side in ("rotated", "unrotated")),
            )
        self.assertEqual({r["version"] for r in rows}, {"preprint_fig5", "journal_s4"})
        groups = {(r["scheme"], r["d"], r["index"]) for r in rows}
        self.assertEqual(len(groups), 178)
        for r in rows:
            self.assertEqual(
                r["local_difference_rotated_minus_unrotated"],
                r["local_rotated"] - r["local_unrotated"],
            )
            self.assertEqual(
                r["paper_difference_rotated_minus_unrotated"],
                r["paper_rotated"] - r["paper_unrotated"],
            )

    def test_direction_summary_and_conservative_reversal(self):
        rows, _ = MODULE.compare()
        summary = MODULE.summarize(rows)
        for version in ("preprint_fig5", "journal_s4"):
            item = summary[version]
            self.assertEqual(
                (
                    item["paired_rows"],
                    item["same_order"],
                    item["opposite_order"],
                    item["ties"],
                ),
                (178, 174, 3, 1),
            )
            self.assertEqual(
                item[
                    "reversals_confirmed_after_calibration_and_conservative_allowance"
                ],
                0,
            )
            for row in (r for r in rows if r["version"] == version):
                self.assertEqual(
                    row["confirmed_reversal"],
                    row["comparison"] == "opposite"
                    and abs(row["gap_residual"]) > row["conservative_gap_allowance"],
                )

    def test_repeated_source_marks_must_agree(self):
        rows = MODULE.read(MODULE.S4)
        duplicated = [rows[0], dict(rows[0], journal="0")]
        with self.assertRaises(ValueError):
            MODULE.unique_readings(duplicated)


if __name__ == "__main__":
    unittest.main()
