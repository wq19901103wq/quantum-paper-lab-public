import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from colmenarez_best import analyze, write_csv


class BestChoiceTests(unittest.TestCase):
    def fixture(self):
        pre, journal, local, layout = [], [], [], []
        rates = {"ME": 0.03, "UE": 0.01, "UEA": 0.02}
        for scheme, q in rates.items():
            common = {
                "layout": "rotated",
                "scheme": scheme,
                "d": "3",
                "index": "0",
                "p": "0.001",
            }
            pre.append({**common, "figure": str(q), "half_bar": "0.00001"})
            journal.append({**common, "journal": str(q)})
            local.append(
                {
                    **common,
                    "local_grid_shots": "1000000",
                    "local_grid_errors": str(
                        round((q if scheme != "UE" else 0.04) * 1000000)
                    ),
                }
            )
            layout.append(
                {
                    "version": "preprint_fig5",
                    "scheme": scheme,
                    "d": "3",
                    "index": "0",
                    "p": "0.001",
                    "paper_rotated": str(q),
                    "paper_unrotated": "",
                    "rotated_shots": "1000000",
                    "rotated_errors": str(
                        round((q if scheme != "UE" else 0.04) * 1000000)
                    ),
                    "unrotated_shots": "",
                    "unrotated_errors": "",
                }
            )
        return layout, pre, journal, local

    def test_best_and_reversal_are_pointwise(self):
        result = analyze(*self.fixture())
        self.assertEqual(len(result["rows"]), 2)
        row = next(r for r in result["rows"] if r["version"] == "preprint")
        self.assertEqual(row["paper_best"], "UE")
        self.assertEqual(row["local_best"], "UEA")
        self.assertTrue(row["reversal"])
        self.assertAlmostEqual(row["best_rate_difference"], 0.01)
        self.assertAlmostEqual(row["local_second_best_gap"], 0.01)

    def test_ties_are_preserved_and_not_robust(self):
        layout, pre, journal, local = self.fixture()
        for rows, column in ((pre, "figure"), (journal, "journal")):
            for row in rows:
                if row["scheme"] in ("UE", "UEA"):
                    row[column] = "0.01"
        for row in layout:
            if row["scheme"] in ("UE", "UEA"):
                row["paper_rotated"] = "0.01"
                row["rotated_errors"] = "10000"
        for row in local:
            if row["scheme"] in ("UE", "UEA"):
                row["local_grid_errors"] = "10000"
        result = analyze(layout, pre, journal, local)
        row = next(r for r in result["rows"] if r["version"] == "preprint")
        self.assertEqual(row["paper_best"], "UE;UEA")
        self.assertEqual(row["local_best"], "UE;UEA")
        self.assertEqual(row["robust_best"], "")

    def test_missing_scheme_is_reported_and_excluded(self):
        layout, pre, journal, local = self.fixture()
        pre[-1]["figure"] = ""
        layout.pop()
        result = analyze(layout, pre, journal, local)
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["incomplete_group_count"], 1)
        self.assertIn("UEA", result["incomplete_groups"][0]["missing_schemes"])

    def test_empty_and_conflicting_points(self):
        layout, pre, journal, local = self.fixture()
        for row in pre:
            row["figure"] = ""
        result = analyze([], pre, [], [])
        self.assertEqual(result["incomplete_group_count"], 1)
        self.assertEqual(len(result["incomplete_groups"][0]["missing_schemes"]), 3)
        layout[0]["p"] = "0.003"
        with self.assertRaises(ValueError):
            analyze(layout, pre, journal, local)

    def test_archived_grid(self):
        from colmenarez_best import _read, INPUTS

        root = Path(__file__).resolve().parents[1]
        result = analyze(*[_read(root / path) for path in INPUTS.values()])
        self.assertEqual(result["incomplete_group_count"], 41)
        self.assertEqual(
            sum(len(r["missing_schemes"]) == 3 for r in result["incomplete_groups"]), 22
        )
        for v in result["summaries"].values():
            self.assertEqual(v["complete_groups"], 109)
            self.assertEqual(v["robust_selections"], {"UE": 109})
            self.assertEqual(v["reversals"], 0)

    def test_csv_has_lf_and_point_values(self):
        result = analyze(*self.fixture())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.csv"
            write_csv(path, result)
            data = path.read_bytes()
            self.assertNotIn(b"\r", data)
            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["local_best"], "UEA")
            self.assertIn("delta_ME", rows[0])


if __name__ == "__main__":
    unittest.main()
