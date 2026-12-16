import csv
from decimal import Decimal, localcontext
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fern_optimal as fern
import fern_whaley as fw


SCRIPT = SCRIPTS / "fern_optimal.py"


class FernOptimalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fern.calculate()

    def test_table_iv_and_separate_direct_hashing(self):
        rows = self.result["comparisons"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(self.result["table_cells_passed"], 8)
        self.assertEqual(self.result["comparisons_passed"], 8)
        self.assertTrue(self.result["table_reproduced"])
        self.assertFalse(self.result["baseline_passed"])
        self.assertFalse(self.result["paper_reproduced"])
        self.assertEqual(rows[0]["method"], "direct_hashing")
        expected = (
            6.309654163841056, 6.345202934876329, 6.284107242712198,
            6.361896924790147, 6.329834877189605, 6.373382730048613,
            6.341367781466947, 6.369070543072966, 6.341127483087799,
        )
        for row, calculated in zip(rows, expected):
            self.assertAlmostEqual(row["calculated_percent"], calculated, places=10)
            self.assertEqual(row["delta_percentage_points"],
                             row["calculated_percent"] - row["paper_percent"])
            self.assertEqual(row["tolerance_percentage_points"], 5e-9)
        self.assertLess(rows[0]["delta_percentage_points"], -1.9e-6)
        self.assertEqual(rows[0]["conclusion"], "超差")
        self.assertTrue(all(row["conclusion"] == "达标" for row in rows[1:]))
        self.assertEqual([(r["n1"], r["n2"]) for r in rows[1:]],
                         [(n1, n2) for n1, n2, _ in fern.TABLE])

    def test_all_160_lengths_and_unrounded_winners(self):
        self.assertTrue(self.result["all_scan_best_match_table"])
        for scan, (n1, n2, _) in zip(self.result["outer_scans"], fern.TABLE):
            self.assertEqual(scan["n1"], n1)
            self.assertEqual(scan["scan_interval"], [1, 160])
            self.assertEqual(scan["lengths_evaluated"], 160)
            self.assertEqual([e["n2"] for e in scan["entries"]], list(range(1, 161)))
            self.assertEqual(scan["best_n2"], n2)
            self.assertEqual(scan["root_candidate_count"], 1)
            candidate = next(e for e in scan["entries"] if e["root_candidate"])
            self.assertEqual(candidate["n2"], n2)
            self.assertAlmostEqual(candidate["calculated_p"], scan["best_p"], places=16)
            self.assertLessEqual(abs(candidate["residual_at_root"]), 2e-14)
            self.assertLessEqual(candidate["series_tail_bound"], fern.ENTROPY_TOLERANCE)
            # A rigorous positive lower bound at p* excludes every other root
            # from improving on the unrounded reference by monotonicity.
            self.assertTrue(all(e["residual_lower_bound"] > 0
                                for e in scan["entries"] if not e["root_candidate"]))
            self.assertTrue(scan["local_interval_optimum_only"])

    def test_independent_finite_sums_and_single_layer_limit(self):
        check = self.result["small_scale_cross_check"]
        self.assertEqual(check["case_count"], 20)
        self.assertLess(check["max_absolute_difference"], 2e-14)
        for n in range(1, 9):
            for p in (0.0637, 0.19):
                self.assertAlmostEqual(fern.logical_conditional_entropy(n, 1, p),
                                       fw.average_conditional_entropy(n, 0, p),
                                       places=12)
        # n1=8, n2=1 has a 0.99998 bias: direct enumeration avoids a very
        # long moment series and agrees with the independent finite sum.
        p = fern.threshold(8, 38)
        details = fern.logical_residual(8, 1, p, details=True)
        self.assertEqual(details["series_terms"], 0)
        self.assertEqual(details["tail_bound"], 0.0)
        self.assertAlmostEqual(details["entropy"], fern.finite_entropy(8, 1, p),
                               places=12)

    def test_printed_rounding_intervals_and_selected_points(self):
        self.assertTrue(self.result["all_rounding_intervals_bracket_root"])
        for check, (n1, n2, _) in zip(self.result["rounding_interval_checks"], fern.TABLE):
            self.assertEqual((check["n1"], check["n2"]), (n1, n2))
            self.assertLess(check["residual_lower"], 0)
            self.assertGreater(check["residual_upper"], 0)
        p5 = fern.threshold(5, 51)
        for n2 in (50, 52):
            details = fern.logical_residual(5, n2, p5, details=True,
                                             tolerance=fern.SCAN_ENTROPY_TOLERANCE)
            self.assertGreater(details["residual"] - details["tail_bound"], 0)
        self.assertEqual(self.result["outer_scans"][4]["best_n2"], 51)
        self.assertAlmostEqual(self.result["comparisons"][5]["calculated_p"],
                               0.06373382730048613, places=14)

    def test_prose_and_cited_threshold_are_separate(self):
        check = self.result["citation_check"]
        self.assertGreater(check["delta_pp"], 0.04)
        self.assertLess(abs(check["delta_total"]), 5e-6)
        for point in check["points"]:
            self.assertAlmostEqual(1-point["entropy"], point["block_information"], places=13)
            if point["p"] <= 0.0633:
                self.assertGreater(point["block_information"], 0.0018)
        self.assertIn("Table IV caption", self.result["comparisons"][0]["source"])

    def test_long_code_residual_does_not_saturate(self):
        # A fixed short inner code makes both small terms much less than an ulp.
        # Avoid relying on the sign of last-bit noise at a numerical root.
        p = fern.threshold(1, 5)
        details = fern.logical_residual(1, 160, p, details=True)
        self.assertGreater(details["residual"] - details["tail_bound"], 0)
        self.assertEqual(details["entropy"], 1.0)
        self.assertEqual(details["residual"],
                         details["hx"] - details["parity_information"])
        self.assertLessEqual(details["tail_bound"], fern.ENTROPY_TOLERANCE)
        # For an isotropic channel, 1 in 160 equals one 160-bit repetition code.
        # Sum its joint distribution at higher precision without the moment series.
        with localcontext() as ctx:
            ctx.prec = 65
            ln2 = Decimal(2).ln()
            h = Decimal(0)
            q = Decimal.from_float(p)
            for w in range(160):
                row = []
                for k in (w, 160-w):
                    prob = (1-2*q)**(160-k) * (2*q)**k
                    contrast = (1-4*q)**160 if k == 0 else 0
                    row.extend(((prob+contrast)/2, (prob-contrast)/2))
                mass = sum(row)
                h += comb(159, w) * sum(v*(mass/v).ln() for v in row if v) / ln2
            self.assertGreater(h, 1)
            self.assertAlmostEqual(float(h-1)/details["residual"], 1, places=10)

    def test_no_sampling_and_input_validation(self):
        self.assertEqual(self.result["training_steps"], 0)
        self.assertEqual(self.result["sampling_shots"], 0)
        self.assertEqual(self.result["monte_carlo_rows"], 0)
        self.assertEqual(self.result["root_bracket"], [0.06, 0.07])
        for n1, n2, p in ((0, 1, 0.063), (1, 0, 0.063), (1, 1, 0.0),
                          (1, 1, 1 / 3), (1.5, 1, 0.063)):
            with self.assertRaises(ValueError):
                fern.logical_residual(n1, n2, p)

    def test_cli_nested_output_csv_and_determinism(self):
        with tempfile.TemporaryDirectory(prefix="fern-optimal-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertIn('"table_cells_passed": 8', completed.stdout)
            self.assertIn('"all_scan_best_match_table": true', completed.stdout)
            raw = output.read_bytes()
            loaded = json.loads(raw)
            self.assertEqual(loaded, self.result)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 9)
            for csv_row, json_row in zip(rows, loaded["comparisons"]):
                self.assertEqual(float(csv_row["calculated_percent"]),
                                 json_row["calculated_percent"])
                self.assertEqual(float(csv_row["delta_percentage_points"]),
                                 json_row["delta_percentage_points"])
            second = output.with_name("second.json")
            fern.write_results(second, loaded)
            self.assertEqual(second.read_bytes(), raw)
            self.assertEqual(second.with_name("comparison.csv").read_bytes(),
                             output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
