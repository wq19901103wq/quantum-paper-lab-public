import csv
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_versions as sim
import read_smith_versions as source


class SmithEditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = sim.calculate()
        cls.groups = cls.metrics["groups"]
        cls.ref = json.loads((sim.DATA / "reference.json").read_text())

    def check_points(self, name, n):
        group = self.groups[name]
        self.assertEqual((group["total"], group["passed"]), (n, n))

    def test_source_identity_and_different_rate_figures(self):
        a, b = self.ref["hashes"].values()
        self.assertEqual(a[source.CAT], b[source.CAT])
        self.assertNotEqual(a[source.RATES], b[source.RATES])
        self.assertEqual(self.ref["pdf_sha256"], source.PRL)
        self.assertEqual(self.ref["v1"]["text"], [.18929, .19036, .19056, .19086, .19088])

    def test_v1_original_budget_and_curves(self):
        for name in ("v1_hash", "v1_red_m2_40", "v1_top"):
            self.check_points(name, 1260)
        roots = self.metrics["figure1"]["v1"]["roots"]
        self.assertEqual(len(roots), 40)
        self.assertEqual(roots[:33], self.metrics["figure1"]["body"]["roots"])
        self.assertGreater(roots[32], max(roots[33:]))
        self.assertLess(abs(roots[39] - .295), .0005)

    def test_revised_figure_and_thresholds(self):
        for version, solid, dashed in [("v2", 766, 766), ("prl", 447, 670)]:
            self.check_points(version+"_hash", solid)
            self.check_points(version+"_"+sim.BODY, dashed)
        for key in ("prl_hash", "prl_"+sim.BODY):
            self.assertEqual(self.groups[key]["within_v2_half"], self.groups[key]["total"])
        for edition in ("v1", "body"):
            result = self.metrics["figure1"][edition]
            self.assertEqual(result["m"], 33)
            self.assertLess(result["hashing"], .274)
            self.assertLess(abs(result["p"]-.295), .0005)
            for m, p in enumerate(result["roots"], 1):
                self.assertLess(abs(sim.rates.repetition_rate(m, p, sim.BODY)), 1e-12)

    def test_literal_caption_is_retained(self):
        result = self.metrics["figure1"]["caption"]
        self.assertEqual(result["m"], 1)
        self.assertGreater(abs(result["p"] - .295), .0005)
        self.assertAlmostEqual(result["hashing"], self.metrics["figure1"]["body"]["hashing"])
        self.assertEqual(self.groups["v2_"+sim.CAPTION]["passed"], 348)
        self.assertEqual(self.groups["prl_"+sim.CAPTION]["passed"], 261)

    def test_roots_against_independent_110_digit_scan(self):
        archive = sim.DATA.parent / "smith-lengths-20261218/comparison.csv"
        with archive.open(newline="") as f:
            roots = {(r["ratio_interpretation"], int(r["m"])): float(r["threshold"])
                     for r in csv.DictReader(f)}
        for key, bias in (("v1", sim.BODY), ("caption", sim.CAPTION)):
            for m, p in enumerate(self.metrics["figure1"][key]["roots"], 1):
                self.assertLess(abs(p - roots[bias, m]), 1e-13)
                self.assertGreater(sim.rate(m, p - 1e-12, bias), 0)
                self.assertLess(sim.rate(m, p + 1e-12, bias), 0)

    def test_scans_keep_all_lengths(self):
        for n, last, winner in [(3, 28, 19), (5, 16, 16)]:
            family = self.metrics["figure2"][f"{n}_in_m"]
            self.assertEqual(family["scanned_outer"], list(range(1, last+1)))
            self.assertEqual(family["best_outer"], winner)
        for edition in ("prl", "arxiv"):
            self.check_points(edition+"_vertices", 44)
        self.check_points("text", 5)

    def test_five_decimal_markers_and_physical_roots_are_distinct(self):
        for edition in ("prl", "arxiv"):
            self.check_points(edition+"_line_5dp", 3)
            raw = [r for r in self.rows if r["group"] == edition+"_line_exact"]
            displayed = [r for r in self.rows if r["group"] == edition+"_line_5dp"]
            self.assertEqual([r["x"] for r in raw if not r["passed"]], ["single_5"])
            for root, marker in zip(raw, displayed, strict=True):
                self.assertEqual(root["tolerance"], 2e-6)
                self.assertEqual(root["paper"], marker["paper"])
                self.assertEqual(round(root["calculated"], 5), marker["calculated"])
            vertex = next(r for r in self.rows if r["group"] == edition+"_vertices"
                          and r["x"] == 5 and r["m"] == 1)
            self.assertAlmostEqual(vertex["calculated"], raw[1]["calculated"], places=11)
            self.assertGreater(abs(vertex["paper"]-raw[1]["paper"]), 2*sim.cats.FIGURE_TOLERANCE)

    def test_modifying_printed_targets_cannot_change_calculation(self):
        ref = json.loads((sim.DATA / "reference.json").read_text())
        ref["v1"]["text"] = [0.] * 5
        rows = []
        sim.second_figure(ref, rows)
        old = [r for r in self.rows if r["group"] == "text" or "_line_" in r["group"]]
        new = [r for r in rows if r["group"] == "text" or "_line_" in r["group"]]
        self.assertEqual([r["calculated"] for r in old], [r["calculated"] for r in new])
        self.assertFalse(any(r["passed"] for r in new if r["group"] == "text"))


if __name__ == "__main__":
    unittest.main()
