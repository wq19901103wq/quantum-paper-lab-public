import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import broadband_journal as journal


class JournalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strokes = journal.archived()
        cls.results = journal.compare(cls.strokes)

    def test_pair_endpoints_and_row_union(self):
        self.assertEqual(journal.spans([1, 1, 0, 1, 0, 1]), [(0, 1), (3, 3), (5, 5)])
        band = journal.width_band(dict(xmin=0, xmax=120, left_min=9, left_max=11,
                                      right_min=109, right_max=111))
        self.assertEqual(band, (12*97/121, 10, 12*103/119))
        self.assertFalse(journal.intersects([(1, 2, 3), (4, 5, 6)], 3.5))

    def test_visibility(self):
        self.assertEqual(len(self.results), 30)
        hidden = [r for r in self.results if r["status"] != "visible"]
        self.assertEqual(sum(r["status"] == "off_frame" for r in hidden), 4)
        self.assertEqual([r["epsilon"] for r in hidden if r["continuous"] is None], [.1])
        self.assertTrue(all(r["root_in_ink"] is None for r in hidden))
        self.assertEqual(sum(r["root_in_ink"] is True for r in self.results), 25)
        self.assertEqual(sum(r["printed_in_ink"] is True for r in self.results), 7)

    def test_common_axes_are_constrained(self):
        for fig in (5, 6, 7):
            check = journal.common_axes(self.strokes, self.results, fig)
            self.assertTrue(check["feasible"])
            t = check["best"]["ticks"]
            for r in self.strokes:
                if r["figure"] != fig or check["best"]["rows"][r["level"]] != r["row"]:
                    continue
                self.assertTrue(all(abs(r[key]-v) <= .50000001 for key, v in t.items()))
                y = t["y50"] + (t["y60"]-t["y50"])*(r["level"]-50)/10
                self.assertLessEqual(abs(y-r["row"]), .50000001)
                row, = [v for v in self.results if (fig, r["level"], r["epsilon"]) ==
                        (v["figure"], round(100*v["F"]), v["epsilon"])]
                for width in (row["printed"], row["continuous"]):
                    if width is None:
                        continue
                    for side, sign in (("left", -1), ("right", 1)):
                        x = t["xmin"] + (.5+sign*width/24)*(t["xmax"]-t["xmin"])
                        self.assertTrue(r[side+"_min"]-.5 <= x <= r[side+"_max"]+.5)
        shifted = [dict(r, printed=5.8) if r["figure"] == 6 and r["epsilon"] == .1
                   and r["F"] == .51 else r for r in self.results]
        self.assertFalse(journal.common_axes(self.strokes, shifted, 6)["feasible"])

    def test_no_rounding_at_threshold(self):
        f = journal.exact_fidelity(5, 1, '9.9')
        self.assertEqual(Fraction(51, 100)-f, Fraction(1, 1000100))
        self.assertLess(f, .51)
        self.assertEqual(round(float(f), 5), .51)
        for fig in (5, 6):
            for e in journal.PUMPS:
                for w in (0., 1., 3.7):
                    self.assertAlmostEqual(float(journal.exact_fidelity(fig, e, w)),
                                           journal.model.simulate(fig, e, w)[0], places=12)

    def test_different_bandwidth_definitions(self):
        edges = journal.edges()
        self.assertEqual(sum(r["strict"] for r in edges), 1)
        self.assertEqual(sum(r["certified"] for r in edges), 10)
        self.assertTrue(all(r["half_truncated"] == r["printed"] for r in edges))
        for a, b in zip(edges[:5], edges[5:]):
            self.assertLess(b["calculated"], a["calculated"])

    def test_old_checks_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"metrics.json"
            data = journal.evaluate(self.strokes, path)
            self.assertTrue(path.with_suffix(".json").is_file())
            self.assertTrue(data["grid"]["unique_if_exact"])
            self.assertEqual(data["original"]["text_passed"], 14)
            self.assertFalse(data["original"]["checks"]["omega"])
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(sum(group["passed"] for group in data["original"]["figures"].values()), 1049)
            self.assertAlmostEqual(data["apparatus"]["omega"], 396/790)


if __name__ == "__main__":
    unittest.main()
