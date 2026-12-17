import csv
import tempfile
import importlib.util
import math
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/cat_envelope.py"
SPEC = importlib.util.spec_from_file_location("cat_envelope", SCRIPT)
ENVELOPE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ENVELOPE)


class CatEnvelopeTests(unittest.TestCase):
    def test_printed_coordinate_round_trip(self):
        fidelity, rate = 0.8123, 0.001
        x, y = ENVELOPE.ps_coordinates(fidelity, rate)
        recovered_f = 0.8095 + (x - 572) * 0.0055 / 1461
        recovered_log_rate = -1 - (y - 601) * 5 / 1744
        self.assertAlmostEqual(recovered_f, fidelity, places=13)
        self.assertAlmostEqual(recovered_log_rate, math.log10(rate), places=13)

    def test_archive_is_figure_8_only_and_fixed_size(self):
        rows = [
            r
            for r in ENVELOPE.read_csv("figures.csv")
            if r["figure"] == "8" and r["method"] in ENVELOPE.METHODS
        ]
        self.assertEqual(len(rows), 1259)
        self.assertEqual(set(r["method"] for r in rows), set(ENVELOPE.METHODS))

    def test_direct_criterion_and_note36_remain_fixed(self):
        source = {r["method"]: r for r in ENVELOPE.read_csv("reference.csv")}
        self.assertEqual(source["cat_3x5"]["paper"], "0.81112")
        self.assertEqual(ENVELOPE.HALF_WIDTH, 2.0)

    def test_geometry_independent_of_theory(self):
        paths = {"a": [(0, 0), (4, 4)], "b": [(0, 3), (4, 3)], "c": [(0, 5), (4, 4)]}
        self.assertEqual(ENVELOPE.observed_envelope(paths), [("a", "b", 3)])
        paths["b"] = [(0, 1), (4, 1)]
        self.assertEqual(ENVELOPE.observed_envelope(paths), [("a", "b", 1)])
        self.assertEqual(ENVELOPE.point_distance((1, 2), [(0, 0), (0, 4)]), 1)

    def test_solid_crossings_and_dashes(self):
        vertices = [r for r in ENVELOPE.read_csv("vertices.csv") if r["figure"] == "8"]
        paths = {
            k: [(float(r["x"]), float(r["y"])) for r in vertices if r["method"] == k]
            for k in ENVELOPE.METHODS[::2]
        }
        changes = ENVELOPE.observed_envelope(paths)
        self.assertEqual(
            [(u, v) for u, v, x in changes], [("cat_5", "cat_3"), ("cat_3", "cat_1")]
        )
        # Intersect the two local PS line equations directly.
        self.assertAlmostEqual(changes[0][2], 705 + 3 / (16 / 3 - 11 / 7))
        self.assertAlmostEqual(changes[1][2], 997 + 1 / (10 / 7 - 12 / 27))
        dash = ENVELOPE.dash_margin(vertices, paths, changes)
        self.assertEqual(dash["unpaired_endpoints"], 4)
        self.assertGreater(dash["min_vertical_gap_ps"], 100)

    def test_report_counts_use_projected_distances(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, path = ENVELOPE.run(Path(tmp) / "metrics.json")
            with path.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(
                [int(r["within_half_width"]) for r in rows[:7]],
                [79, 206, 100, 215, 98, 217, 99],
            )
            self.assertEqual(
                result["figure_8_direct_decision_preserved"]["passed"], 1014
            )
            self.assertTrue(all(r["within_both_strokes"] for r in result["switches"]))
            self.assertAlmostEqual(
                result["note_36_disagreement"]["delta"], -0.001372094978696059
            )


if __name__ == "__main__":
    unittest.main()
