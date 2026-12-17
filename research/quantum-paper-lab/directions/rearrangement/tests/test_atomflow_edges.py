import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atomflow_edges as edges
import atomflow_grid as grid


class EdgesReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(
            (ROOT / "results/atomflow-grid-20261216/reference.json").read_text()
        )
        cls.inner = json.loads(
            (ROOT / "results/atomflow-packets-20261217/inner.json").read_text()
        )
        cls.report = edges.analyze(cls.data, cls.inner)

    def test_both_sequences_conserve_atoms_with_recorded_removals(self):
        for name, seq in self.report["sequences"].items():
            self.assertEqual(
                len(seq["state"]),
                self.report["initial_count"]
                - sum(x["removed"] for x in seq["history"]),
                name,
            )
            self.assertTrue(
                all(
                    x["count_after"] == x["count_before"] - x["removed"]
                    for x in seq["history"]
                )
            )

    def test_replay_starts_from_shared_initial_and_matches_saved_execution(self):
        start = grid.occupied(self.data["start"])
        self.assertEqual(len(start), 289)
        self.assertEqual(len(self.report["sequences"]["author"]["state"]), 252)
        self.assertEqual(
            len(self.report["sequences"]["inner_priority_local"]["state"]), 252
        )

    def test_report_has_all_rows_and_exact_cellwise_deltas(self):
        self.assertEqual(len(self.report["rows"]), 48)
        author = self.report["sequences"]["author"]["state"]
        paper = grid.occupied(self.data["paper"])
        self.assertEqual(len(author ^ paper), 27)
        self.assertEqual(self.report["outer_author_diff"], 27)
        self.assertEqual(self.report["center_author_diff"], 0)
        inner = self.report["sequences"]["inner_priority_local"]["state"]
        self.assertEqual(len(inner ^ paper), 7)
        self.assertEqual(self.report["outer_inner_diff"], 7)
        self.assertEqual(self.report["center_inner_diff"], 0)

    def test_balanced_policy(self):
        rows = [
            r for r in self.report["rows"] if r["sequence"] == "inner_priority_local"
        ]
        self.assertEqual(sum(r["net_surplus"] for r in rows), 5)
        self.assertEqual(sum(r["min_relocations_if_preserving_row"] for r in rows), 1)
        self.assertEqual(rows[19]["balanced_left_diff"], 0)
        self.assertEqual(rows[3]["balanced_left_diff"], 2)

    def test_per_row_lower_bounds_are_nonnegative(self):
        for row in self.report["rows"]:
            self.assertGreaterEqual(row["net_surplus"], 0)
            self.assertGreaterEqual(
                row["min_replacements_for_exact_row"],
                max(row["paper_only"], row["run_only"]),
            )


if __name__ == "__main__":
    unittest.main()
