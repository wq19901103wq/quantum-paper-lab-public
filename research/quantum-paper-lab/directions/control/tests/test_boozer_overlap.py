import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/boozer_overlap.py"
SPEC = importlib.util.spec_from_file_location("boozer_overlap", SCRIPT)
boozer_overlap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(boozer_overlap)


class IntervalTests(unittest.TestCase):
    def test_intersection_keeps_vertical_segment_extent(self):
        self.assertEqual(boozer_overlap.intersect(((0.2, 0.5), (0.3, 0.6))), (0.3, 0.5))
        self.assertEqual(
            boozer_overlap.intersect(((0.2, 0.3), (0.4, 0.5))), (None, None)
        )

    def test_even_cap_counts_only_observations_sharing_one_value(self):
        self.assertEqual(
            boozer_overlap.max_satisfied(
                ((0.0, 0.4), (0.2, 0.5), (0.7, 0.8), (0.75, 0.9))
            ),
            2,
        )

    def test_minimum_tolerance_for_common_even_value(self):
        self.assertAlmostEqual(
            boozer_overlap.required_tolerance(((0.0, 0.2), (0.4, 0.6))), 0.1
        )

    def test_archives_cover_both_pumps_and_keep_all_overlap_points(self):
        metrics, rows = boozer_overlap.calculate()
        self.assertEqual(len(rows), 402)
        self.assertEqual(sum(r["tau_ns"] == 0 for r in rows), 2)
        for panel in metrics["panels"]:
            self.assertEqual(panel["max_long_short_prediction_delta"], 0)
            self.assertEqual(
                panel["model_hits_both_windows"],
                panel["model_hits_in_common_intersection"],
            )
        self.assertEqual(
            [p["arbitrary_even_original_point_cap"] for p in metrics["panels"]],
            [355, 321],
        )
        self.assertEqual([p["figure"] for p in metrics["panels"]], [13, 14])
        self.assertEqual([p["signed_points"] for p in metrics["panels"]], [201, 201])


if __name__ == "__main__":
    unittest.main()
