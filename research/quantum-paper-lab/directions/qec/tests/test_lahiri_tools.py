"""检查图 3a 的优先级、缺项及配对分母。"""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lahiri_tools as lt
sys.path.pop(0)


class SearchComparisonTests(unittest.TestCase):
    def test_priority_and_missing_values(self):
        a = (0, 1.07, .27, 115)
        self.assertEqual(lt.compare(a, (0, 0, 0, 124)), "undecodable_loss")
        self.assertEqual(lt.compare(a, (238, None, None, None)), "silent1_win")
        self.assertEqual(lt.compare(a, (None, None, None, None)), "unknown")
        self.assertEqual(lt.compare(a, a), "same_visible")
        self.assertEqual(lt.compare((0, 0, .13, 28), (0, 0, 0, 29)), "forfeited_loss")

    def test_do_not_mix_generations(self):
        curves = lt.read_curves(lt.FIGURES / "fig3a.csv")
        self.assertEqual(curves[1, 1, 2], (0, 3.53, .40, 103))
        self.assertEqual(curves[1, 1, 3], (0, 1.07, .27, 115))
        self.assertEqual(curves[0, 1, 9], (0, 0, 0, 213))

    def test_all_pairs_and_control(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "metrics.json"
            data = lt.analyze(path)
            with path.with_name("pairs.csv").open() as f:
                rows = list(csv.DictReader(f))
        keys = {(r["generation"], r["tool_search"], r["no_tool_search"]) for r in rows}
        self.assertEqual(len(keys), 42 * 3 * 4)
        self.assertEqual(len(rows), len(keys))
        self.assertEqual(data["all_generations"]["unknown"], 9)
        self.assertEqual(data["final"], {"depth_win": 9, "undecodable_win": 3})
        self.assertIsNone(data["searches"][4]["first_all_zero"])
        self.assertEqual(data["delta_to_tool_1_final"], [0] * 4)
        self.assertEqual(len(data["figure4"]), 9)
        self.assertTrue(all(abs(r["delta_pp"]) <= .01 for r in data["figure4"]))
        matched = [(int(r["generation"]), int(r["depth_delta_if_all_zero"]))
                   for r in rows if r["depth_delta_if_all_zero"]]
        self.assertEqual(len(matched), 328)
        self.assertEqual([(g, d) for g, d in matched if d >= 0], [(8, 6), (9, 6), (10, 3)])
        self.assertEqual(sum(d < 0 for _, d in matched), 325)
