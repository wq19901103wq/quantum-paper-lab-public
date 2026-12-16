import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fern_bounds as fb
import fern_whaley as fw


def independent_channel_probabilities(channel, p):
    """Literal channel definitions, independent of fern_whaley.channel_probs."""
    if channel == 0:
        return (1 - 3 * p, p, p, p)
    if channel == 1:
        return ((1 - p) ** 2, p * (1 - p), p * p, p * (1 - p))
    if channel == 2:
        return (1 - 2 * p, p, 0.0, p)
    raise ValueError(channel)


def independent_entropy(channel, p):
    return -sum(x * math.log2(x) for x in
                independent_channel_probabilities(channel, p) if x > 0)


class FernBoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fb.calculate()

    def test_entropy_against_literal_channel_definitions(self):
        for channel in range(3):
            for p in (0.0, 0.01, 0.063, 0.11, 0.2):
                self.assertAlmostEqual(fb.physical_shannon_entropy(channel, p),
                                       independent_entropy(channel, p), places=14)
        self.assertEqual(fb.physical_shannon_entropy(0, 0.0), 0.0)
        self.assertAlmostEqual(fb.physical_shannon_entropy(2, 0.5), 1.0)

    def test_selected_lengths_unrounded_values_and_scopes(self):
        actual = {(s["method"], s["channel"]): s for s in self.result["selected"]}
        expected = {
            ("Hashing", "depolarizing"): ("n=1", 6.3096541638410555),
            ("Hashing", "independent"): ("n=1", 11.002786443835957),
            ("Hashing", "two_pauli"): ("n=1", 11.35460976096741),
            ("Bit flip", "depolarizing"): ("n=5", 6.3452029348763315),
            ("Bit flip", "independent"): ("n=7", 11.210741017381547),
            ("Bit flip", "two_pauli"): ("n=5", 11.33392680392768),
            ("Bit/phase", "depolarizing"): ("n1=5,n2=51", 6.3733827300486325),
            ("Bit/phase", "independent"): ("n1=5,n2=77", 11.274584341976052),
            ("Bit/phase", "two_pauli"): ("n1=5,n2=74", 11.394252141218232),
        }
        self.assertEqual(set(actual), set(expected))
        for cell, (code, threshold) in expected.items():
            self.assertEqual(actual[cell]["code"], code)
            self.assertEqual(actual[cell]["threshold_percent"], threshold)
            self.assertTrue((QEC / actual[cell]["source_run"]).is_file())
        self.assertIn("n=2..9", actual["Bit flip", "depolarizing"]["selection_scope"])
        self.assertIn("n1=1..8", actual["Bit/phase", "independent"]["selection_scope"])
        self.assertIn("n2=1..256", actual["Bit/phase", "independent"]["selection_scope"])
        self.assertIn("n2=51..100", actual["Bit/phase", "two_pauli"]["selection_scope"])

    def test_single_layer_maxima_from_archived_csv(self):
        with (QEC / "results/fern-whaley-20261217/comparison.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        for column, winner in zip((r[0] for r in fw.COLUMNS), (5, 7, 5)):
            candidates = [r for r in rows if r["column"] == column and
                          r["n"].isdigit() and 2 <= int(r["n"]) <= 9]
            self.assertEqual(int(max(candidates,
                                     key=lambda r: float(r["calculated"]))["n"]), winner)

    def test_table_vii_all_failures_retained(self):
        rows = [r for r in self.result["comparisons"] if r["table"] == "VII"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(self.result["table_VII_passed"], 7)
        failed = {(r["method"], r["channel"]) for r in rows if not r["passed"]}
        self.assertEqual(failed, {("Hashing", "depolarizing"),
                                  ("Bit flip", "depolarizing")})
        for row in rows:
            self.assertEqual(row["delta"], row["calculated"] - row["paper"])
            self.assertEqual(row["passed"], abs(row["delta"]) <= 5e-9)
        self.assertFalse(self.result["table_VII_reproduced"])

    def test_table_viii_uses_selected_not_printed_threshold(self):
        rows = [r for r in self.result["comparisons"] if r["table"] == "VIII"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(self.result["table_VIII_passed"], 8)
        failed = {(r["method"], r["channel"]) for r in rows if not r["passed"]}
        self.assertEqual(failed, {("Bit/phase", "independent")})
        for row in rows:
            channel = fb.CHANNELS.index(row["channel"])
            p = row["threshold_percent"] / 100
            self.assertAlmostEqual(row["calculated"], independent_entropy(channel, p),
                                   places=14)
            printed_p = fb.TABLE_VII[fb.METHODS.index(row["method"])][channel] / 100
            self.assertAlmostEqual(row["printed_threshold_entropy"],
                                   independent_entropy(channel, printed_p), places=14)
            self.assertTrue(row["printed_value_is_diagnostic_only"])
            tolerance = 1e-12 if row["method"] == "Hashing" else 5e-9
            self.assertEqual(row["passed"], abs(row["delta"]) <= tolerance)
        self.assertFalse(self.result["table_VIII_reproduced"])

    def test_hashing_is_theoretical_unit_entropy(self):
        rows = [r for r in self.result["comparisons"] if r["table"] == "VIII"
                and r["method"] == "Hashing"]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(row["paper"], 1.0)
            self.assertLessEqual(abs(row["calculated"] - 1.0), 1e-12)
            self.assertEqual(row["tolerance"], 1e-12)

    def test_table_iii_and_vii_last_digit_comparison(self):
        rows = self.result["single_layer_table_III_VII"]
        self.assertEqual(len(rows), 6)
        for row in rows:
            expected = (1e-8 if row["method"] == "Bit flip" and
                        row["channel"] == "depolarizing" else 0.0)
            self.assertAlmostEqual(row["table_vii_minus_table_iii"], expected,
                                   delta=1e-16)
        depol = next(r for r in rows if r["method"] == "Bit flip" and
                     r["channel"] == "depolarizing")
        self.assertLessEqual(abs(depol["local_minus_table_iii"]), 5e-9)
        self.assertGreater(abs(depol["local_minus_table_vii"]), 5e-9)

    def test_no_old_root_or_experiment_is_called(self):
        with mock.patch.object(fw, "finite_threshold", side_effect=AssertionError), \
             mock.patch.object(fw, "prop3_threshold", side_effect=AssertionError):
            repeated = fb.calculate()
        self.assertEqual(repeated["comparisons"], self.result["comparisons"])
        self.assertEqual(repeated["new_root_calculations"], 0)
        self.assertEqual(repeated["old_experiments_rerun"], 0)
        self.assertFalse(repeated["paper_reproduced"])

    def test_cli_writes_json_and_matching_csv(self):
        with tempfile.TemporaryDirectory(prefix="fern-bounds-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "fern_bounds.py"),
                 "--output", str(output)], cwd=QEC, check=True,
                capture_output=True, text=True)
            summary = json.loads(completed.stdout)
            self.assertEqual(summary["table_VII_passed"], 7)
            self.assertEqual(summary["table_VIII_passed"], 8)
            self.assertFalse(summary["paper_reproduced"])
            result = json.loads(output.read_text())
            self.assertEqual(len(result["comparisons"]), 18)
            self.assertFalse(result["lower_upper_included"])
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 18)
            for saved, row in zip(result["comparisons"], rows):
                self.assertEqual(saved["table"], row["table"])
                self.assertEqual(saved["method"], row["method"])
                self.assertEqual(saved["channel"], row["channel"])
                self.assertEqual(saved["paper"], float(row["paper"]))
                self.assertEqual(saved["calculated"], float(row["calculated"]))
                self.assertEqual(saved["delta"], float(row["delta"]))
                self.assertEqual(saved["passed"], row["passed"] == "True")
                self.assertTrue(row["source_run"])


class RoundingIntervals(unittest.TestCase):
    """Check the printed p and H independently of the simulated thresholds."""

    def test_compatible_printed_pairs(self):
        from decimal import Decimal as D, localcontext

        def entropy(col, percent):
            p = percent / 100
            def term(q):
                return -q * q.ln() / D(2).ln()
            if col == 0:
                return term(1 - 3*p) + 3*term(p)
            if col == 1:
                return 2 * (term(p) + term(1-p))
            return term(1 - 2*p) + 2*term(p)

        # Table VII in percentage points and Table VIII in bits. Each entropy
        # increases throughout the corresponding low-noise interval.
        with localcontext() as ctx:
            ctx.prec = 65
            gap = {}
            for i, (pr, hr) in enumerate(zip(fb.TABLE_VII, fb.TABLE_VIII)):
                tol = D("5e-9") if i else D("1e-12")
                for j, (p, h) in enumerate(zip(pr, hr)):
                    p, h = D(str(p)), D(str(h))
                    lo = entropy(j, p - D("5e-9"))
                    hi = entropy(j, p + D("5e-9"))
                    separation = max(lo - h - tol, h - tol - hi)
                    if separation > 0:
                        gap[i, j] = separation
            self.assertEqual(set(gap), {(0, 0), (2, 1)})
            self.assertAlmostEqual(float(gap[2, 1]), 9.30973589e-10, delta=1e-18)


if __name__ == "__main__":
    unittest.main()
