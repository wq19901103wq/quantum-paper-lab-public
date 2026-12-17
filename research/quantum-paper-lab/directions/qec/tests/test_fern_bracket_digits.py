import unittest

from scripts import fern_bracket_digits as study


class BracketDigitsTests(unittest.TestCase):
    def test_primary_aggregate_is_seven(self):
        data = study.load_inputs()
        rows = study.compare(data)
        self.assertEqual(len(rows), 13)
        self.assertEqual(sum(row["primary_pass"] for row in rows), 7)
        self.assertEqual(
            sum(row["code"] == "five-qubit" and row["primary_pass"] for row in rows), 5
        )
        self.assertEqual(
            sum(row["code"] == "steane" and row["primary_pass"] for row in rows), 2
        )

    def test_next_digit_all_intervals_overlap_three_se(self):
        rows = study.compare(study.load_inputs())
        self.assertTrue(all(row["next_digit_interval_overlaps_3se"] for row in rows))
        self.assertEqual({row["three_se_interval_gap_pp"] for row in rows}, {0.0})
        summary = study.summarize(rows)
        self.assertEqual(summary["all_interval_gaps_zero"], True)
        self.assertIsNone(summary["unique_worst_cell"])
        self.assertGreater(summary["max_point_estimate_distance_over_1se"], 0)

    def test_primary_pass_is_recalculated(self):
        inputs = study.load_inputs()
        inputs[0]["comparisons"][0]["passed"] = False
        with self.assertRaises(ValueError):
            study.compare(inputs)

    def test_primary_by_table(self):
        rows = study.compare(study.load_inputs())
        self.assertEqual(
            [
                sum(r["primary_pass"] for r in rows if (r["table"], r["code"]) == key)
                for key in (
                    ("III", "five-qubit"),
                    ("IV", "five-qubit"),
                    ("IV", "steane"),
                )
            ],
            [3, 2, 2],
        )
        self.assertEqual(
            study.summarize(rows)["point_estimates_inside_rounding_interval"], 5
        )

    def test_writer_produces_relative_input_names(self):
        report = study.build_report()
        self.assertEqual(report["input_files"], study.INPUT_FILES)
        self.assertEqual(report["comparison_count"], 13)


if __name__ == "__main__":
    unittest.main()
