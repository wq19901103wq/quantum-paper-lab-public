import csv
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

QEC_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC_DIR / "scripts"))
import shor_smolin as legacy
import shor_tail as tail


class ShorTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = tail.calculate()
        cls.baseline_high = Fraction(cls.result["tail_evaluation_f"])

    def test_entropy_decomposition_encloses_legacy_full_syndrome(self):
        for k in range(1, 13):
            for value in ("0.75", "0.8107103750847682", "0.9"):
                f = Fraction(value)
                low, high = tail.conditional_entropy_bits_bounds(k, f)
                self.assertLessEqual(low, high)
                self.assertLess((high - low) / tail.SCALE, 1e-60)
                expected = legacy.conditional_entropy(k, float(f))
                self.assertLessEqual(low / tail.SCALE, expected + 2e-13)
                self.assertGreaterEqual(high / tail.SCALE, expected - 2e-13)
                proposed = tail.entropy_proposal(k, float(f))
                self.assertLessEqual(low / tail.SCALE, proposed + 2e-13)
                self.assertGreaterEqual(high / tail.SCALE, proposed - 2e-13)

    def test_phase_upper_and_central_lower_bounds(self):
        f = self.baseline_high
        for k in range(15, 61):
            d_low, d_high = tail.phase_deficit_bits_bounds(k, f)
            upper = tail.phase_upper_bound(k, f)
            lower = tail.central_lower_bound(k, f)
            self.assertGreaterEqual(d_low, 0)
            self.assertLessEqual(d_high, upper)
            self.assertGreater(lower, 0)
        self.assertTrue(tail.central_certificate(31, f)["strictly_positive"])
        self.assertFalse(tail.central_certificate(32, f)["strictly_positive"])
        self.assertTrue(tail.central_certificate(49, f)["strictly_positive"])
        self.assertTrue(tail.central_certificate(50, f)["strictly_positive"])

    def test_central_mass_matches_separate_readout_weights(self):
        f = self.baseline_high
        a, b, _ = tail._abc(f)
        for k in (1, 2, 3, 15, 30, 49, 50):
            lo, hi = 0, 0
            for w in range(k):
                if abs(2*w-k) > 1:
                    continue
                l, h = tail.binary_entropy_bits_bounds(a**(k-w)*b**w, b**(k-w)*a**w)
                lo += math.comb(k-1, w)*l
                hi += math.comb(k-1, w)*h
            central = tail.central_lower_bound(k, f)
            self.assertLessEqual(central, hi)
            self.assertGreaterEqual(central, lo-4)

    def test_saved_endpoints_preserve_rational_signs(self):
        for k, br in [(1, self.result["baseline"]["bracket"])] + [
                (r["k"], r["root_sign_certificate"]) for r in self.result["comparisons"]]:
            for side in ("lower", "upper"):
                actual = tail._sign_interval(k, Fraction(br[side]))
                self.assertEqual(list(map(str, actual)), br["s_minus_1_at_"+side+"_scaled"])

    def test_parity_ratio_recurrences(self):
        f = self.baseline_high
        a, b, c = tail._abc(f)
        for k in (49, 50, 51, 52, 80, 81):
            m = k // 2
            direct = a*b*math.comb(k+2, m+1)/math.comb(k, m)
            self.assertEqual(tail.lower_ratio(k, f), direct)

            def exact_mass(n):
                return c**(2*n)*a**n/(a**(2*n)-c**(2*n))

            expected = exact_mass(k+2)/exact_mass(k)
            self.assertEqual(tail.upper_ratio(k, f), expected)
            self.assertLess(tail.upper_ratio(k, f), tail.upper_ratio_limit(f))
        for k in range(49, 100):
            self.assertGreaterEqual(tail.lower_ratio(k, f), tail.upper_ratio_limit(f))
            self.assertGreater(tail.lower_ratio(k + 2, f), tail.lower_ratio(k, f))

    def test_baseline_strict_bracket_and_unrounded_value(self):
        baseline = self.result["baseline"]
        bracket = baseline["bracket"]
        self.assertAlmostEqual(baseline["root"], 0.8107103750847682, delta=2e-12)
        self.assertLess(bracket["width"], 2e-12)
        self.assertGreater(bracket["s_minus_1_at_lower"][0], 0)
        self.assertLess(bracket["s_minus_1_at_upper"][1], 0)
        self.assertNotEqual(bracket["s_minus_1_at_lower"][0], 0.0)
        self.assertNotEqual(bracket["s_minus_1_at_upper"][1], 0.0)
        low = Fraction(bracket["lower"])
        high = Fraction(bracket["upper"])
        old = Fraction(baseline["legacy_root"])
        self.assertLessEqual(low, old + Fraction(1, 10 ** 16))
        self.assertGreaterEqual(high, old - Fraction(1, 10 ** 16))

    def test_listed_roots_deltas_and_legacy_crosscheck(self):
        rows = self.result["comparisons"]
        self.assertEqual([row["k"] for row in rows], list(range(15, 31)))
        for row in rows:
            self.assertTrue(row["strictly_above_baseline"])
            self.assertGreater(row["delta"], 0)
            self.assertGreater(Fraction(row["delta_lower"]), 0)
            self.assertEqual(Fraction(row["root_lower"])-self.baseline_high,
                             Fraction(row["delta_lower"]))
            self.assertGreater(Fraction(row["delta_upper"]), Fraction(row["delta_lower"]))
            self.assertLessEqual(row["root_bracket_width"], 2e-14)
            signs = row["root_sign_certificate"]
            self.assertGreater(signs["s_minus_1_at_lower"][0], 0)
            self.assertLess(signs["s_minus_1_at_upper"][1], 0)
            self.assertGreater(row["s_minus_1_at_baseline_upper"][0], 0)
            self.assertLess(abs(row["legacy_minus_root"]), 3e-12)
            self.assertLess(abs(row["legacy_minus_proposal"]), 3e-12)
            self.assertAlmostEqual(row["legacy_delta"],
                                   row["legacy_root"] - legacy.threshold(1),
                                   places=15)
        self.assertAlmostEqual(rows[0]["root"], 0.8109186414214, places=11)
        self.assertAlmostEqual(rows[0]["delta"], 0.0002082663361, delta=3e-12)
        self.assertAlmostEqual(rows[-1]["root"], 0.8126690457120, places=11)
        self.assertAlmostEqual(rows[-1]["delta"], 0.0019586706259, delta=3e-12)
        self.assertTrue(all(row["delta"] < following["delta"]
                            for row, following in zip(rows, rows[1:])))

    def test_finite_segments_and_infinite_tail(self):
        finite = self.result["finite_tail_checks"]
        self.assertEqual([row["k"] for row in finite], list(range(31, 49)))
        self.assertTrue(all(row["strictly_positive"] for row in finite))
        self.assertTrue(all(row["s_minus_1_interval"][0] > 0 for row in finite))
        self.assertEqual([row["k"] for row in finite
                          if not row["central_bound_sufficient"]],
                         [32, 34, 36, 38, 40, 42, 44, 46, 48])
        certificates = self.result["tail_certificates"]
        self.assertEqual([(row["parity"], row["first_k"]) for row in certificates],
                         [("even", 50), ("odd", 49)])
        for row in certificates:
            self.assertTrue(row["first"]["strictly_positive"])
            self.assertGreater(row["lower_step_ratio_approx"],
                               row["upper_step_ratio_approx"])
            self.assertTrue(row["all_later_k"])
        self.assertTrue(self.result["all_omitted_k_strictly_above_baseline"])
        self.assertTrue(self.result["table_note_threshold_claim_verified"])
        self.assertEqual(self.result["counterexamples"], [])
        self.assertEqual(self.result["unresolved"], [])

    def test_scope_and_previous_table_ii_failures_remain(self):
        result = self.result
        self.assertEqual(result["paper_version"], "arXiv:quant-ph/9604006v2")
        self.assertIn("no full yield-curve", result["scope"])
        self.assertIn("no Fig. 3", result["scope"])
        self.assertEqual(result["training_steps"], 0)
        self.assertIn("none", result["sampling"])
        self.assertEqual(result["previous_table_ii"]["passed"], 9)
        self.assertEqual(result["previous_table_ii"]["failed_k"], [6, 8, 9, 11, 13])
        self.assertFalse(result["paper_reproduced"])
        self.assertTrue(result["numerical_method"]["zero_rounding_is_not_a_pass"])

    def test_output_files_schema_and_relative_artifacts(self):
        with tempfile.TemporaryDirectory(prefix="shor-tail-test-") as directory:
            output = Path(directory) / "nested" / "metrics.json"
            tail.write_results(output, self.result)
            text = output.read_text()
            loaded = json.loads(text)
            self.assertTrue(loaded["table_note_threshold_claim_verified"])
            self.assertEqual(loaded["artifacts"],
                             {"metrics": "metrics.json", "comparison": "comparison.csv"})
            self.assertNotIn(directory, text)
            with output.with_name("comparison.csv").open(newline="") as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, [
                    "condition", "k", "root", "root_lower", "root_upper",
                    "root_bracket_width", "delta", "delta_lower", "delta_upper",
                    "strictly_above_baseline", "legacy_root", "legacy_delta",
                    "legacy_minus_root", "legacy_minus_proposal",
                ])
                rows = list(reader)
            self.assertEqual(len(rows), 16)
            self.assertTrue(all(row["strictly_above_baseline"] == "True" for row in rows))
            self.assertTrue(all(float(row["delta_lower"]) > 0 for row in rows))

    def test_cli_writes_metrics_and_comparison(self):
        with tempfile.TemporaryDirectory(prefix="shor-tail-cli-") as directory:
            output = Path(directory) / "case" / "metrics.json"
            proc = subprocess.run(
                [sys.executable, "-B", str(QEC_DIR / "scripts" / "shor_tail.py"),
                 "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(output.exists())
            self.assertTrue(output.with_name("comparison.csv").exists())
            loaded = json.loads(output.read_text())
            self.assertEqual(loaded["listed_range"], [15, 30])
            self.assertEqual(loaded["finite_tail_range"], [31, 48])
            self.assertTrue(loaded["all_omitted_k_strictly_above_baseline"])

    def test_input_validation(self):
        for k in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                tail.conditional_entropy_bits_bounds(k, Fraction("0.81"))
        for f in (0, 1, -1, 2, 0.81):
            with self.assertRaises(ValueError):
                tail.conditional_entropy_bits_bounds(2, f)
        with self.assertRaises(ValueError):
            tail.log_bounds(Fraction(0))
        with self.assertRaises(ValueError):
            tail.phase_upper_bound(2, Fraction("0.2"))


if __name__ == "__main__":
    unittest.main()
