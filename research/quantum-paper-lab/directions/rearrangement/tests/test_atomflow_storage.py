import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomflow_storage as storage


class TestAtomflowStorage(unittest.TestCase):
    def test_enumeration_scope_and_results(self):
        source = json.loads(storage.RESULT.read_text())
        metrics = storage.analyze(source)
        for layer in ("paper", "author"):
            result = metrics[layer]
            self.assertEqual(result["evaluated_orders"], 40320)
            self.assertEqual(len(result["eligible_rows"]), 5 if layer == "paper" else 4)
            self.assertEqual(
                sum(result["best_row_mismatches"].values()),
                result["best_mismatch_cells"],
            )
        self.assertEqual(metrics["paper"]["best_mismatch_cells"], 4)
        self.assertEqual(metrics["paper"]["best_order_count"], 48)
        self.assertEqual(metrics["author"]["best_mismatch_cells"], 0)
        self.assertEqual(metrics["author"]["best_order_count"], 24)
        self.assertEqual(metrics["prior_full_board_difference_cells"], 27)
        self.assertEqual(metrics["prior_full_board_atom_delta"], 5)
        self.assertFalse(metrics["author_exactly_reproduces_paper"])
        for field in ("paper", "author"):
            result = metrics[field]
            order = result["best_order"]
            self.assertCountEqual(order, storage.SLOTS)
            for row in source["rows"]:
                actual = set(row[field])
                diff = len(actual.symmetric_difference(order[: len(actual)]))
                self.assertEqual(diff, result["best_row_mismatches"].get(row["row"], 0))
        self.assertEqual(
            [metrics[f]["worst_mismatch_cells"] for f in ("paper", "author")], [28, 22]
        )


if __name__ == "__main__":
    unittest.main()
