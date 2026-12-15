"""Tests use only Python standard library; temporary writes stay in $TMPDIR."""
import copy
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "scripts"))
import tetris_paired as paired


class PairedTests(unittest.TestCase):
    def test_weighted_distribution_against_exhaustive_trials(self):
        specs = [(2, .25, 1), (2, .5, 2)]
        expected = [0.0] * 7
        for bits in itertools.product((0, 1), repeat=4):
            probability = 1.0
            total = 0
            for bit, p, weight in zip(bits, [.25, .25, .5, .5], [1, 1, 2, 2]):
                probability *= p if bit else 1 - p
                total += weight * bit
            expected[total] += probability
        actual = paired.weighted_logpmf(specs, 6)
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(math.exp(a), b, delta=1e-12)
        self.assertEqual(paired.weighted_logpmf(specs, 3), actual[:4])
        decimals = paired.decimal_events([(2, 1, 4, 1), (2, 1, 2, 2)], {"middle": (2, 4)})
        self.assertAlmostEqual(decimals["middle"], math.log10(sum(expected[2:5])), delta=1e-12)

    def test_double_count_is_not_two_independent_batches(self):
        shared = paired.weighted_logpmf([(1, .5, 2)], 2)
        independent = paired.weighted_logpmf([(2, .5, 1)], 2)
        self.assertEqual(shared[1], -math.inf)
        self.assertAlmostEqual(math.exp(shared[0]), .5)
        self.assertAlmostEqual(math.exp(independent[0]), .25)

    def test_deterministic_and_impossible_counts(self):
        self.assertEqual(paired.weighted_logpmf([(5, 0, 2)], 2), [0, -math.inf, -math.inf])
        self.assertEqual(paired.weighted_logpmf([(1, 1, 2)], 2), [-math.inf, -math.inf, 0])
        self.assertEqual(paired.weighted_logpmf([(2, 1, 2)], 2), [-math.inf] * 3)
        with self.assertRaises(ValueError):
            paired.weighted_logpmf([(1, .5, 0)], 2)

    def test_rounding_integer_endpoints(self):
        self.assertEqual(paired.event_bounds(280000),
                         {"le_0_18_percent": (0, 504), "rounds_to_0_18_percent": (490, 517)})
        self.assertEqual(paired.event_bounds(270000),
                         {"le_0_18_percent": (0, 486), "rounds_to_0_18_percent": (473, 499)})

    def test_all_overlaps_and_archived_counts(self):
        rows = json.loads((BASE / paired.ARCHIVE).read_text())["rows"]
        items = paired.batches(rows)
        self.assertEqual(len(items), 27)
        shared = [b for b in items if len(b["groups"]) > 1]
        self.assertEqual([(b["stream"], b["groups"], b["side"], b["N"], b["observed"])
                          for b in shared],
                         [([20261211, 0, 10], ["compact", "sequential"], 16, 100, 2)])
        self.assertEqual(sum(b["observed"] for b in items), 3819)
        self.assertEqual(sum(b["observed"] * len(b["groups"]) for b in items), 3821)
        changed = copy.deepcopy(rows)
        next(r for r in changed if r["group"] == "sequential" and r["L"] == 10)["insufficient"] += 1
        with self.assertRaisesRegex(AssertionError, "shared stream"):
            paired.batches(changed)
        changed = copy.deepcopy(rows)
        changed[0]["reservoir_side"] += 1
        with self.assertRaises(AssertionError):
            paired.batches(changed)

    def test_generator_audit_rejects_changed_stream_or_threshold(self):
        source = (BASE / "scripts/tetris_fig3.py").read_text()
        paired.audit_source(source)
        for old, new in [("int(staggered), size", "int(staggered), size + 1"),
                         ("rng.random((side, side)) < .5", "rng.random((side, side)) < .6"),
                         ("len(measured) if success_budget else draws", "len(measured)")]:
            with self.subTest(new=new), self.assertRaises(AssertionError):
                paired.audit_source(source.replace(old, new))

    def test_cli_arbitrary_directory_and_committed_outputs(self):
        # Run from a different cwd; compare both actual outputs, not a hand-built fixture.
        with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
            output = Path(tmp) / "nested" / "output"
            subprocess.run([sys.executable, "-B", str(BASE / "scripts/tetris_paired.py"),
                            "--outdir", str(output)], cwd=tmp, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            archived = BASE / "results/tetris-paired-20261215"
            for name in ("metrics.json", "comparison.csv"):
                self.assertEqual((output / name).read_bytes(), (archived / name).read_bytes())
            result = json.loads((output / "metrics.json").read_text())
            old, corrected = (result["modes"][m] for m in ("independent_28", "paired_28"))
            self.assertEqual(old["expected"], corrected["expected"])
            delta = corrected["variance"] - old["variance"]
            self.assertAlmostEqual(delta, result["previous_comparison"]["expected_covariance_increment"],
                                   delta=1e-9)
            for stats in result["modes"].values():
                for event in stats["events"].values():
                    self.assertLessEqual(event["abs_log10_difference"], 1e-7)
                    self.assertTrue(math.isfinite(event["log10_probability"]))
            self.assertFalse(result["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
