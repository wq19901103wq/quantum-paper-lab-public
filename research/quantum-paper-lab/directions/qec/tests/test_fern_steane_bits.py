import importlib.util
import itertools
import json
import math
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "fern_steane_bits.py"
SPEC = importlib.util.spec_from_file_location("fern_steane_bits", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SteaneBitsTests(unittest.TestCase):
    def test_exact_classes_and_low_thresholds(self):
        for p in (0.109595, 0.1096, 0.109605):
            classes = MODULE.channels(p, 2)
            self.assertEqual(len(classes), 28)
            self.assertAlmostEqual(math.fsum(w for w, q in classes), 1)
        for level in range(3):
            value, width = MODULE.root(level)
            self.assertLess(abs(value-MODULE.PAPER[level])+width, MODULE.LOW_TOL)

    def test_orbits_against_uncompressed_branches(self):
        classes = ((0.13, 0.00001), (0.5, 0.21), (0.37, 0.49))
        direct = math.fsum(
            (a+b)*MODULE.entropy(a/(a+b))
            for indices in itertools.product(range(3), repeat=7)
            for a, b in MODULE.branch(classes, indices))
        with MODULE.kernel() as exe:
            result = MODULE.orbit_sum(exe, classes)
            self.assertAlmostEqual(result["entropy_bits"], direct, places=13)
            self.assertEqual(result["ordered_tuples"], 3**7)
            for q, h in [(0, 0), (0.5, 1)]:
                self.assertEqual(MODULE.orbit_sum(exe, [(1, q)])["entropy_bits"], h)

    def test_recorded_third_bracket(self):
        path = SCRIPT.parents[1]/"results/fern-steane-bits-20261217/metrics.json"
        row = json.loads(path.read_text())["comparisons"][3]
        lo, hi = row["root_interval_percent"]
        points = {p["p_percent"]: p for p in row["evaluations"]}
        self.assertTrue(10.9595 <= lo < hi <= 10.9605)
        self.assertLess(points[lo]["entropy_bits"], 0.5-row["entropy_guard_bits"])
        self.assertGreater(points[hi]["entropy_bits"], 0.5+row["entropy_guard_bits"])
        self.assertEqual(row["calculated_percent"], (lo+hi)/2)
        for point in points.values():
            self.assertEqual(point["ordered_tuples"], 28**7)
            self.assertEqual(point["orbits"], 82479160)
            self.assertAlmostEqual(point["mass"], 1, places=10)

    def test_fano_automorphisms(self):
        self.assertEqual(len(MODULE.FANO_PERMS), 168)
        self.assertEqual(len(set(MODULE.FANO_PERMS)), 168)

    def test_base_channel_normalizes_and_corrects_known_logical_flip(self):
        classes = MODULE.base_channel(0.03)
        self.assertAlmostEqual(sum(w for w, _ in classes), 1.0, places=13)
        self.assertTrue(all(0 <= q <= 0.5 for _, q in classes))
        self.assertEqual(len(MODULE.base_channel(0.0)), 1)

    def test_branch_probability_and_syndrome_rows(self):
        classes = ((1.0, 0.1),)
        rows = MODULE.branch(classes, (0,)*7)
        self.assertAlmostEqual(sum(a+b for a, b in rows), 1.0, places=13)
        self.assertEqual(len(rows), 8)

    def test_result_writer_uses_requested_directory(self):
        data = {"comparisons": [{"level": 0, "paper_percent": 1.0,
                "calculated_percent": 1.0, "delta_percentage_points": 0.0,
                "root_bracket_width_percentage_points": 0.0,
                "tolerance_percentage_points": 1e-9, "passed": True, "status": "test"}]}
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / "metrics.json"
            MODULE.write_results(target, data)
            self.assertTrue(target.is_file())
            self.assertTrue(target.with_name("comparison.csv").is_file())


if __name__ == "__main__":
    unittest.main()
