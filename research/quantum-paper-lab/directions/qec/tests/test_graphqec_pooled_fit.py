import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_pooled_fit as g


class PooledFitTests(unittest.TestCase):
    def setUp(self):
        self.raw = g.read(g.EXTRA)
        self.series = g.grids(self.raw)

    def test_counts_and_denominators(self):
        for name, expected in {
            "author": (7101, 80000),
            "original": (7538, 80000),
            "additional": (29184, 320000),
            "pooled": (36722, 400000),
        }.items():
            (point,) = [r for r in self.series[name] if (r["d"], r["p"]) == g.KEY]
            self.assertEqual((point["errors"], point["shots"]), expected)
            self.assertAlmostEqual(
                (1 - (1 - 2 * point["y"]) ** 7) / 2,
                expected[0] / expected[1],
                places=14,
            )
        for name in ("pooled", "additional"):
            self.assertEqual(
                sum(a != b for a, b in zip(self.series[name], self.series["original"])),
                1,
            )

    def test_duplicates_and_corrupted_totals_fail(self):
        self.raw["stream_errors"].append(0)
        with self.assertRaises(ValueError):
            g.grids(self.raw)
        self.raw["stream_errors"].pop()
        self.raw["comparison"]["combined_errors"] += 7538
        with self.assertRaises(ValueError):
            g.grids(self.raw)

    def test_recover_previous_results(self):
        rows = g.compare(self.series, g.read(g.DATA / "author.json"))
        previous = g.read(g.HERE / "author-fit.json")
        self.assertEqual(len(rows), 8)
        for row in rows:
            self.assertLess(abs(row["solver_delta"]), 1e-7)
            if row["series"] in ("author", "original"):
                method = "initial" if row["series"] == "author" else "local"
                window = "legacy" if row["points"] == 40 else "all"
                self.assertAlmostEqual(
                    row["threshold"], previous[window][method]["p_th"], places=10
                )
            self.assertEqual(
                row["within_print"], row["series"] == "author" and row["points"] == 40
            )

    def test_directions_and_untouched_input(self):
        data = self.series["pooled"]
        before = [r.copy() for r in data]
        changes = g.sensitivity(data)
        self.assertEqual(len(changes), 40)
        self.assertEqual(data, before)
        self.assertEqual((changes[0]["d"], changes[0]["p"]), (11, 0.001))
        self.assertTrue(any(r["effect"] < 0 for r in changes))
