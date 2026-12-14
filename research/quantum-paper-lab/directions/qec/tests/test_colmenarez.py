"""Check saved Fig. 5 counts, reference pairing and the isolation of the two diagnoses."""
import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/colmenarez-fig5-20261213"
sys.path.insert(0, str(ROOT / "scripts"))
from colmenarez_compare import compare, panels, table1


def key(row):
    return row["layout"], row["scheme"], int(row["d"]), int(row["index"])


class ColmenarezTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = json.loads((OUT / "metrics.json").read_text())["points"]
        with (OUT / "comparison.csv").open() as f:
            cls.refs = {key(r): tuple(float(r[k]) for k in ("figure", "half_bar", "journal"))
                        for r in csv.DictReader(f) if r["figure"]}

    def test_grid_and_zeros(self):
        grid = {(l, s, d, i) for l in ("rotated", "unrotated") for s in ("UE", "ME", "UEA")
                for d in range(3, 12, 2) for i in range(15)}
        self.assertCountEqual(map(key, self.main), grid)
        self.assertEqual(sum(r["shots"] for r in self.main), 1_410_000_000)
        for r in self.main:
            self.assertEqual(r["shots"], 5_000_000 if r["index"] <= 7 else 1_000_000)
            self.assertEqual(r["pL"], r["errors"]/r["shots"])
            if not r["errors"]:
                self.assertGreater(r["wilson95"][1], 0)

    def test_table_and_shared_me(self):
        self.assertEqual(table1("unrotated", "UE", 5), (52, 12, False))
        self.assertEqual(table1("rotated", "ME", 5), (40, 4, True))
        rows, designs = compare(self.main, self.refs)
        self.assertEqual(len(designs), 30)
        self.assertEqual(len(self.refs), 370)
        self.assertEqual(sum(k[1] == "ME" for k in self.refs), 126)
        self.assertTrue(all(abs(q-j) <= .002*q for q, _, j in self.refs.values()))
        self.assertEqual(sum("delta" not in r for r in rows), 80)
        groups = panels(rows)
        self.assertEqual([groups[p]["outside"] for p in "abcd"], [63, 1, 0, 0])
        self.assertEqual(sum(groups[p]["paired_local"]["expected"] for p in "cd"), 111)

    def test_diagnostics_use_fresh_seeds_and_unpooled_main(self):
        diag = json.loads((OUT / "diagnostic.json").read_text())
        repeat = diag["unmodified_repeats"]
        self.assertEqual(diag["pooled"]["errors"], sum(r["errors"] for r in repeat))
        self.assertEqual(diag["pooled"]["shots"], sum(r["shots"] for r in repeat))
        self.assertEqual({key(r) for r in repeat}, {("unrotated", "UEA", 9, 3)})
        self.assertCountEqual(map(key, diag["extra_x"]),
                              [key(r) for r in self.main if key(r)[:2] == ("rotated", "UEA")])
        all_rows = self.main + repeat + diag["extra_x"]
        self.assertEqual(len({r["seed"] for r in all_rows}), len(all_rows))
        rows, _ = compare(diag["extra_x"] + [diag["pooled"]], self.refs)
        self.assertEqual(sum(r.get("outside") == 0 for r in rows), 68)
        self.assertEqual(next(r["errors"] for r in self.main if key(r) == key(diag["pooled"])), 20)


if __name__ == "__main__":
    unittest.main()
