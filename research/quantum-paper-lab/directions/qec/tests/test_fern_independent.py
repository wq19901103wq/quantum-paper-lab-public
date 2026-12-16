import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fern_independent as fern
import fern_whaley as fw


SCRIPT = SCRIPTS / "fern_independent.py"


class FernIndependentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fern.calculate()

    def test_table_vi_and_direct_hashing(self):
        rows = self.result["comparisons"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(self.result["comparisons_passed"], 9)
        self.assertTrue(self.result["table_reproduced"])
        self.assertFalse(self.result["paper_reproduced"])
        self.assertEqual(rows[0]["method"], "direct_hashing")
        expected = (
            11.002786443835952, 11.210741017381547, 11.002786443835952,
            11.230972813246948, 11.161625395980638, 11.274584341976052,
            11.201183932979802, 11.274203603459847, 11.206755875928959,
        )
        for row, calculated in zip(rows, expected):
            self.assertAlmostEqual(row["calculated_percent"], calculated, places=10)
            self.assertLessEqual(abs(row["delta_percentage_points"]),
                                 fern.TABLE_TOLERANCE_PERCENT)
            self.assertEqual(row["conclusion"], "达标")
        self.assertEqual([(r["n1"], r["n2"]) for r in rows[1:]],
                         [(n1, n2) for n1, n2, _ in fern.TABLE])

    def test_all_256_integer_lengths_and_unrounded_winners(self):
        self.assertTrue(self.result["all_scan_best_match_table"])
        for scan, (n1, n2, _) in zip(self.result["outer_scans"], fern.TABLE):
            self.assertEqual(scan["n1"], n1)
            self.assertEqual(scan["scan_interval"], [1, 256])
            self.assertEqual(scan["lengths_evaluated"], 256)
            self.assertEqual([e["n2"] for e in scan["entries"]], list(range(1, 257)))
            self.assertEqual(scan["best_n2"], n2)
            self.assertEqual(scan["root_candidate_count"], 1)
            candidate = next(e for e in scan["entries"] if e["root_candidate"])
            self.assertEqual(candidate["n2"], n2)
            self.assertAlmostEqual(candidate["calculated_p"], scan["best_p"], places=16)
            self.assertLessEqual(abs(candidate["residual_at_root"]), 2e-13)
            # Every excluded length has a rigorous positive lower bound at p*,
            # hence its low-noise root is below the unrounded reference root.
            self.assertTrue(all(e["residual_lower_bound"] > 0
                                for e in scan["entries"] if not e["root_candidate"]))
            self.assertTrue(scan["local_interval_optimum_only"])

    def test_independent_finite_sums_and_single_layer_limit(self):
        check = self.result["small_scale_cross_check"]
        self.assertEqual(check["case_count"], 22)
        self.assertLess(check["max_absolute_difference"], 2e-14)
        for n in range(1, 10):
            for p in (0.1, 0.112, 0.2):
                self.assertAlmostEqual(fern.logical_conditional_entropy(1, n, p),
                                       fw.average_conditional_entropy(n, 1, p),
                                       places=12)
        for n1, n2, _ in fern.TABLE:
            p = fern.threshold(n1, n2)
            details = fern.logical_conditional_entropy(n1, n2, p, details=True)
            self.assertAlmostEqual(details["phase_flip_marginal"],
                                   (1 - (1 - 2 * p) ** n1) / 2, places=15)
            self.assertLessEqual(details["tail_bound"], fern.ENTROPY_TOLERANCE)

    def test_five_in_77_by_finite_multinomial_sum(self):
        # Inner syndrome distance is 0, 1 or 2. Sum their 3,081 multiplicities
        # explicitly at the optimum, without the parity series or its tail bound.
        p = fern.threshold(5, 77)
        masses, biases = [], []
        for i in range(3):
            a, b = (p**k * (1-p)**(5-k) for k in (i, 5-i))
            masses.append(math.comb(5, i)*(a+b))
            biases.append((a-b)/(a+b))
        hx = []
        for i in range(78):
            for j in range(78-i):
                counts = (i, j, 77-i-j)
                prob = math.comb(77, i)*math.comb(77-i, j)
                prob *= math.prod(a**n for a, n in zip(masses, counts))
                bias = math.prod(b**n for b, n in zip(biases, counts))
                hx.append(prob*fern.shannon_entropy([(1+bias)/2, (1-bias)/2]))
        q = sum(math.comb(5, k)*p**k*(1-p)**(5-k) for k in (1, 3, 5))
        hz = []
        for i in range(39):
            a, b = (q**k * (1-q)**(77-k) for k in (i, 77-i))
            hz.append(math.comb(77, i)*(a+b)*fern.shannon_entropy([a/(a+b), b/(a+b)]))
        self.assertAlmostEqual(math.fsum(hx + hz), 1., places=12)

    def test_long_code_residual_does_not_saturate(self):
        p = fern.threshold(1, 7)
        details = fern.logical_residual(1, 256, p, details=True)
        self.assertGreater(details["residual"], 0)
        self.assertEqual(details["entropy"], 1.0)
        self.assertEqual(details["residual"],
                         details["hz"] - details["parity_information"])
        self.assertGreater(fern.logical_residual(1, 256, p), 0)

    def test_no_sampling_and_input_validation(self):
        self.assertEqual(self.result["training_steps"], 0)
        self.assertEqual(self.result["sampling_shots"], 0)
        self.assertEqual(self.result["monte_carlo_rows"], 0)
        self.assertEqual(self.result["root_bracket"], [0.10, 0.12])
        for n1, n2, p in ((0, 1, 0.11), (1, 0, 0.11), (1, 1, 0.0),
                          (1, 1, 0.5), (1.5, 1, 0.11)):
            with self.assertRaises(ValueError):
                fern.logical_residual(n1, n2, p)

    def test_cli_nested_output_csv_and_determinism(self):
        with tempfile.TemporaryDirectory(prefix="fern-independent-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertIn('"comparisons_passed": 9', completed.stdout)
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
                self.assertEqual(csv_row["conclusion"], "达标")
            second = output.with_name("second.json")
            fern.write_results(second, loaded)
            self.assertEqual(second.read_bytes(), raw)
            self.assertEqual(second.with_name("comparison.csv").read_bytes(),
                             output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
