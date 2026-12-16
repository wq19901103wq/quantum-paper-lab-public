import csv
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

QEC_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC_DIR / "scripts"))
import shor_smolin as shor


Q = lambda f: (1.0 - f) / 3.0
LABELS = ((0, 0), (0, 1), (1, 0), (1, 1))


def brute_force_entropy(k, f):
    """Independent exhaustive calculation for small k.

    Enumerates all 4**k initial Bell-label assignments, applies the Table I
    transfer directly, groups the resulting 4-state source distribution by the
    full same/different readout vector, and averages conditional entropies.
    """
    q = Q(f)
    prior = {label: (f if label == (0, 0) else q) for label in LABELS}
    branches = {}
    for initial in itertools.product(LABELS, repeat=k):
        weight = math.prod(prior[label] for label in initial)
        x_s, z_s = initial[0]
        readout = []
        for x_t, z_t in initial[1:]:
            z_s ^= z_t
            readout.append(x_t ^ x_s)
        key = tuple(readout)
        branch = branches.setdefault(key, [0.0, 0.0, 0.0, 0.0])
        branch[2 * x_s + z_s] += weight
    total = 0.0
    for branch in branches.values():
        probability = math.fsum(branch)
        if probability <= 0.0:
            continue
        conditional = [value / probability for value in branch]
        entropy = -math.fsum(v * math.log2(v) for v in conditional if v > 0.0)
        total += probability * entropy
    return total


def brute_force_yield(k, f):
    return (1.0 - brute_force_entropy(k, f)) / k


def hashing_entropy(f):
    q = Q(f)
    return shor.entropy((f, q, q, q))


class ShorSmolinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = shor.calculate()

    def test_table_i_bilateral_xor_truth_table(self):
        # Expected rows from the Table I transfer:
        #   x_s' = x_s, z_s' = z_s XOR z_t,
        #   x_t' = x_t XOR x_s, z_t' = z_t.
        outputs = set()
        for xs, zs in LABELS:
            for xt, zt in LABELS:
                new_source, new_target = shor.bilateral_xor((xs, zs), (xt, zt))
                self.assertEqual(new_source, (xs, zs ^ zt))
                self.assertEqual(new_target, (xt ^ xs, zt))
                self.assertEqual(new_target[0], xt ^ xs)  # same/different readout
                outputs.add((new_source, new_target))
        self.assertEqual(len(outputs), 16)
        # Spot checks of all four combinations for the source phase and
        # target amplitude.
        self.assertEqual(shor.bilateral_xor((0, 1), (1, 0)), ((0, 1), (1, 0)))
        self.assertEqual(shor.bilateral_xor((1, 0), (0, 1)), ((1, 1), (1, 1)))
        self.assertEqual(shor.bilateral_xor((1, 1), (1, 1)), ((1, 0), (0, 1)))

    def test_werner_input_and_k1_hashing_baseline(self):
        for f in (0.0, 0.3, 0.8107, 1.0):
            q = Q(f)
            probs = shor.werner_probabilities(f)
            self.assertEqual(probs, (f, q, q, q))
            self.assertAlmostEqual(math.fsum(probs), 1.0, places=15)
            self.assertAlmostEqual(shor.conditional_entropy(1, f),
                                   hashing_entropy(f), places=15)
            self.assertAlmostEqual(shor.yield_rate(1, f),
                                   1.0 - hashing_entropy(f), places=15)
        self.assertAlmostEqual(shor.threshold(1), 0.81071037508477, places=12)
        self.assertIs(shor.yield_k_f, shor.yield_rate)

    def test_branch_probabilities_are_normalized_and_nonnegative(self):
        for k in range(2, 15):
            for f in (0.0, 0.31, 0.8096, 0.95, 1.0):
                weights = []
                for w in range(k):
                    probability, conditional = (
                        shor.branch_probability_and_source_distribution(k, f, w)
                    )
                    weights.append(probability)
                    self.assertGreaterEqual(probability, 0.0)
                    self.assertGreaterEqual(min(conditional), 0.0)
                    if probability > 0.0:
                        self.assertAlmostEqual(math.fsum(conditional), 1.0, places=14)
                self.assertAlmostEqual(math.fsum(weights), 1.0, places=13)

    def test_small_blocks_against_full_bell_label_enumeration(self):
        # k <= 5 keeps the exhaustive 4**k enumeration small and independent
        # of the closed-form branch compression.
        for k in range(1, 6):
            for f in (0.0, 0.27, 0.8107, 0.94, 1.0):
                expected = brute_force_entropy(k, f)
                got = shor.conditional_entropy(k, f)
                self.assertAlmostEqual(got, expected, places=13,
                                       msg=f"k={k}, f={f}")
                self.assertAlmostEqual(shor.yield_rate(k, f),
                                       brute_force_yield(k, f), places=13,
                                       msg=f"k={k}, f={f}")

    def test_yield_function_and_root(self):
        for k in (1, 2, 5, 14):
            root = shor.threshold(k)
            self.assertAlmostEqual(shor.conditional_entropy(k, root), 1.0, places=12)
            self.assertAlmostEqual(shor.yield_rate(k, root), 0.0, places=12)
            self.assertAlmostEqual(shor.yield_rate(k, 1.0), 1.0 / k, places=15)
            self.assertGreater(shor.conditional_entropy(k, 0.5), 1.0)
            self.assertLess(shor.conditional_entropy(k, 1.0), 1.0)

    def test_table_ii_comparisons_and_reported_failures(self):
        result = self.result
        self.assertEqual(result["table_ii_count"], 14)
        self.assertEqual(len(result["comparisons"]), 14)
        self.assertEqual(result["tolerance"], 5e-5)
        self.assertEqual(result["training_steps"], 0)
        self.assertIn("none", result["sampling"])
        self.assertEqual(result["table_ii_passed"], 9)
        self.assertEqual(result["table_ii_failed"], 5)
        self.assertFalse(result["table_ii_reproduced"])
        self.assertFalse(result["paper_reproduced"])
        self.assertEqual(result["failed_conditions"],
                         ["k=6", "k=8", "k=9", "k=11", "k=13"])
        self.assertEqual([row["condition"] for row in result["comparisons"]],
                         [f"k={k}" for k in range(1, 15)])
        for row in result["comparisons"]:
            self.assertEqual(row["tolerance"], 5e-5)
            self.assertAlmostEqual(row["delta"],
                                   row["calculated"] - row["paper"], places=15)
            self.assertEqual(row["passed"], abs(row["delta"]) <= row["tolerance"])
            self.assertLess(abs(shor.conditional_entropy(row["k"], row["calculated"]) - 1.0),
                            1e-11)
        self.assertEqual(result["comparisons"][0]["role"], "direct_hashing_baseline")
        self.assertTrue(result["comparisons"][0]["passed"])

    def test_minimum_is_only_over_tested_table_ii_rows(self):
        result = self.result
        rows = result["comparisons"]
        best = min(rows, key=lambda row: row["calculated"])
        baseline = rows[0]
        self.assertEqual(best["k"], result["best_tested_k"])
        self.assertEqual(best["k"], 5)
        self.assertEqual(best["calculated"], result["best_tested_threshold"])
        self.assertAlmostEqual(result["best_minus_baseline"],
                               best["calculated"] - baseline["calculated"],
                               places=15)
        self.assertLess(best["calculated"], baseline["calculated"])
        self.assertEqual(result["paper_minimum_k"], 5)
        self.assertEqual(result["paper_minimum_threshold"], 0.8096)
        self.assertAlmostEqual(result["best_minus_paper_minimum"],
                               best["calculated"] - 0.8096, places=15)
        self.assertIn("no claim of global optimality", result["minimum_scope"])

    def test_grid_counterexamples(self):
        self.assertEqual(self.result["upper_grid_counterexamples"], [1, 4, 5, 14])
        for row in self.result["comparisons"]:
            if not row["passed"]:
                k, f = row["k"], row["paper"]
                self.assertLess(shor.yield_rate(k, f-.0001), 0)
                self.assertGreater(shor.yield_rate(k, f), 0)

    def test_input_validation(self):
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                shor.conditional_entropy(bad, 0.8)
        for bad in (-0.01, 1.01, math.nan):
            with self.assertRaises(ValueError):
                shor.conditional_entropy(2, bad)
        with self.assertRaises(ValueError):
            shor.bilateral_xor((0, 2), (0, 0))
        with self.assertRaises(ValueError):
            shor.branch_probability_and_source_distribution(2, 0.8, 2)

    def test_output_files_csv_schema_and_no_absolute_paths(self):
        with tempfile.TemporaryDirectory(prefix="shor-smolin-test-") as directory:
            output = Path(directory) / "nested" / "metrics.json"
            shor.write_results(output, self.result)
            metrics_text = output.read_text()
            loaded = json.loads(metrics_text)
            self.assertEqual(loaded["table_ii_count"], 14)
            self.assertEqual(loaded["table_ii_passed"], 9)
            self.assertEqual(loaded["artifacts"],
                             {"metrics": "metrics.json",
                              "comparison": "comparison.csv"})
            self.assertNotIn(directory, metrics_text)
            self.assertNotIn(str(Path.cwd()), metrics_text)

            csv_path = output.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            with csv_path.open(newline="") as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames,
                                 ["condition", "paper", "calculated", "delta",
                                  "tolerance", "passed"])
                rows = list(reader)
            self.assertEqual(len(rows), 14)
            self.assertEqual(sum(row["passed"] == "True" for row in rows), 9)
            self.assertEqual([row["condition"] for row in rows if row["passed"] == "False"],
                             ["k=6", "k=8", "k=9", "k=11", "k=13"])
            self.assertEqual(float(rows[0]["tolerance"]), 5e-5)
            self.assertAlmostEqual(float(rows[0]["delta"]),
                                   float(rows[0]["calculated"]) - float(rows[0]["paper"]),
                                   places=15)

    def test_cli_writes_both_artifacts(self):
        with tempfile.TemporaryDirectory(prefix="shor-smolin-cli-") as directory:
            output = Path(directory) / "run" / "metrics.json"
            script = QEC_DIR / "scripts" / "shor_smolin.py"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(output.exists())
            self.assertTrue(output.with_name("comparison.csv").exists())
            loaded = json.loads(output.read_text())
            self.assertEqual(loaded["table_ii_passed"], 9)
            self.assertEqual(loaded["failed_conditions"],
                             ["k=6", "k=8", "k=9", "k=11", "k=13"])


if __name__ == "__main__":
    unittest.main()
