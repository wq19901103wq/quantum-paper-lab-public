import importlib.util
from itertools import combinations_with_replacement
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("band", Path(__file__).resolve().parents[1]/"scripts/graphqec_band.py")
band = importlib.util.module_from_spec(spec)
spec.loader.exec_module(band)


class BandTests(unittest.TestCase):
    def test_bounds_exhaustive(self):
        for failed in range(6):
            possibilities = {}
            for k in combinations_with_replacement(range(1, 13), failed):
                possibilities.setdefault(sum(k), []).append(sum(i*i for i in k))
            for s, values in possibilities.items():
                self.assertEqual(band.squares(failed, s), (min(values), max(values)))

    def test_high_reference(self):
        row = band.read(band.HIGH/"metrics.json")["records"][0]
        comp = band.compare(row)
        self.assertAlmostEqual(comp["author_per_round"], 0.03594316074349674, places=14)
        self.assertAlmostEqual(comp["local_se"], 0.0002215587, places=10)
        self.assertEqual(comp["verdict"], "within")

    def test_inconsistent_inputs(self):
        for failed, total in [(1, 13), (2, 1), (0, 1), (-1, 0)]:
            with self.assertRaises(ValueError):
                band.squares(failed, total)
        for field in ("failed_shots", "failed_qubits", "author_shots", "author_per_round"):
            row = band.read(band.HIGH/"metrics.json")["records"][0]
            row[field] += 1
            with self.assertRaises(ValueError):
                band.compare(row)
        row = band.read(band.HIGH/"metrics.json")["records"][0]
        row["ranks"][0]["wrong_bits_histogram"][0] -= 1
        with self.assertRaises(ValueError):
            band.compare(row)

    def test_transformation(self):
        # One all-wrong shot and three perfect shots. Perfect bit correlation matters.
        rate, se = band.rate_and_se(4, 12, 144)
        self.assertAlmostEqual(rate, (1-0.5**(1/6))/2)
        self.assertAlmostEqual(se, 0.25*0.5**(-5/6)/6)
        self.assertEqual(band.rate_and_se(7, 0, 0), (0, 0))

    def test_table1(self):
        result = band.calculate()
        self.assertEqual(len(result["records"]), 7)
        point = result["records"][3]
        self.assertEqual(point["p"], 0.005)
        for method, printed in result["table1"]["printed"].items():
            self.assertAlmostEqual(point[method+"_author"], printed, delta=5e-6)
        self.assertEqual(result["records"][4]["stim"], "1.15.0")
        self.assertEqual(result["records"][4]["p"], 0.005)
        self.assertEqual(len(result["table1"]["matching_current_ranks_for_each_locked_rank"]), 8)
        self.assertFalse(result["paper_reproduced"])

    def test_replayed_inputs_and_aggregate_matches(self):
        result = band.calculate()
        matched = [[3], [2], [1], [0], [], [], [], []]
        self.assertEqual(result["table1"]["matching_current_ranks_for_each_locked_rank"], matched)
        self.assertEqual(result["table1"]["input_matches_for_each_locked_rank"], matched)
        self.assertEqual([r["verdict"] for r in result["records"][:5]],
                         ["within"] * 3 + ["undetermined", "outside"])
        self.assertEqual(result["records"][5]["first_seed"], 524242)
        with self.assertRaises(ValueError):
            band.compare(band.read(band.BAND/"alternate"/"metrics.json")["records"][0])
