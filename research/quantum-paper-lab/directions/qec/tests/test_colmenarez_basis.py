import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "colmenarez_basis.py"
SPEC = importlib.util.spec_from_file_location("basis", SCRIPT)
basis = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(basis)


class BasisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = basis.analyze()
        cls.index = {basis.key(r): r for r in cls.rows}

    def test_all_conditions_and_missing_values(self):
        self.assertEqual(len(self.rows), 450)
        self.assertEqual(self.metrics["paired_readable"], 362)
        self.assertEqual(self.metrics["summary"], {
            "z": {"readable": 370, "outside": 64, "missing": 80},
            "x": {"readable": 362, "outside": 2, "missing": 88}})
        self.assertEqual(sum(r["bridge_extra_x"] is not None for r in self.rows), 75)
        self.assertEqual(self.metrics["bridge"]["readable"], 67)
        self.assertEqual(self.metrics["bridge"]["outside_z"], 0)
        for r in self.rows:
            if r["figure_x_minus_z"] is None:
                self.assertIsNone(r["difference_residual"])

    def test_signed_basis_difference_and_frozen_tolerances(self):
        r = self.index[("rotated", "UEA", 5, 7)]
        self.assertAlmostEqual(r["figure_x_minus_z"], -.0023104548272218435)
        self.assertAlmostEqual(r["recomputed_x_minus_z"], .0000229)
        self.assertAlmostEqual(r["difference_residual"], .0023333548272218433)
        self.assertAlmostEqual(r["z_limit"], .00013463665354843097)
        self.assertAlmostEqual(r["x_limit"], .00008390089609546421)
        self.assertEqual((r["z_outside"], r["x_outside"], r["bridge_outside_z"]), (1, 0, 0))
        self.assertFalse(self.metrics["bridge"]["x_extra_noise_sampled"])

    def test_combined_counts_and_all_rankings(self):
        source = basis.read(basis.ROOT / "results" / basis.INPUTS["x"])
        groups = {}
        for r in source:
            groups.setdefault(basis.key(r), {})[r["sample"]] = r
        for k, parts in groups.items():
            for field in ("shots", "errors"):
                self.assertEqual(self.index[k]["x_"+field],
                                 int(parts["old"][field])+int(parts["new"][field]))
        self.assertEqual(len(self.metrics["rankings"]), 300)
        batches = self.metrics["x_batch_rankings"]
        self.assertEqual([batches[s]["same"] for s in ("old", "new", "combined")], [234, 233, 234])
        self.assertEqual(batches["new"]["exceptions"][0]["low_errors"], 9)
        self.assertEqual(batches["new"]["exceptions"][0]["high_errors"], 7)
        exceptions = [r for r in self.metrics["rankings"]
                      if r["z_figure_gap"] is not None and r["z_recomputed_gap"] <= 0]
        self.assertEqual([(r["layout"], r["d"], r["index"], r["low"]) for r in exceptions],
                         [("rotated", 7, 2, "ME")])
        self.assertEqual(exceptions[0]["z_recomputed_gap"], 0)
        points = self.metrics["outside_points"]["x"]
        self.assertEqual({(r["layout"], r["scheme"], r["d"], r["index"]) for r in points},
                         {("rotated", "UEA", 7, 4), ("unrotated", "ME", 7, 3)})

    def test_reject_duplicates_or_changed_tolerance(self):
        with self.assertRaises(ValueError):
            basis.indexed([self.rows[0], self.rows[0]])
        row = basis.read(basis.ROOT / "results" / basis.INPUTS["z"])[0]
        row["limit"] = "1"
        with self.assertRaises(ValueError):
            basis.validate(row)

    def test_portable_deterministic_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            basis.write(out, self.metrics, self.rows)
            first = out.read_bytes()
            table = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", table)
            self.assertNotIn(str(basis.ROOT).encode(), first)
            self.assertNotIn(b"elapsed", first)
            self.assertEqual(json.loads(first)["new_shots"], 0)
            with out.with_name("comparison.csv").open(newline="") as stream:
                loaded = list(csv.DictReader(stream))
            self.assertEqual(len(loaded), 450)
            basis.write(out, self.metrics, self.rows)
            self.assertEqual(first, out.read_bytes())


if __name__ == "__main__":
    unittest.main()
