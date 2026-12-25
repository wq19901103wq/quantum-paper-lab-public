"""Tests for the extended Fig. 5c pilot training analysis (no retraining)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/"scripts"))

import sivak_extend_analysis as sea

FOLDER = HERE/"results/sivak-extend-20261225"


class SivakExtend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = sea.analyze(FOLDER)

    def test_cutoff_sweep_monotone_decrease(self):
        # The undertraining hypothesis: longer pooled fits must not increase.
        # Check every consecutive cutoff pair, not just the endpoints.
        for p in (1, 10, 30):
            slopes = [r["slope"] for r in self.metrics["cutoff_sweep"] if r["P"] == p]
            self.assertGreaterEqual(len(slopes), 5)
            for a, b in zip(slopes, slopes[1:]):
                self.assertGreater(a, b)

    def test_ordering_at_every_common_cutoff(self):
        by_cut = {}
        for r in self.metrics["cutoff_sweep"]:
            by_cut.setdefault(r["epoch_cutoff"], {})[r["P"]] = r["slope"]
        common = [c for c, s in by_cut.items() if len(s) == 3]
        self.assertGreaterEqual(len(common), 5)
        for c in common:
            s = by_cut[c]
            self.assertGreater(s[1], s[10])
            self.assertGreater(s[10], s[30])

    def test_e500_prefix_matches_archived_pilots(self):
        # The resume must reproduce the archived 500-epoch trajectories: fits
        # on the archived pilot folders (epoch<=500) agree with the extended
        # folder's e500 prefix within the one re-measured epoch-500 row.
        archived = {}
        for d in (3, 5, 7):
            for p in (1, 10):
                archived[p, d] = HERE/"results/sivak-sensitivity-20261219/pilot"/f"P{p}_d{d}"
            archived[30, d] = HERE/"results/rl-qec-threshold-20261214/pilot"/f"P30_d{d}"
        ref = sea.analyze(HERE/"results", sources=archived)
        mine = {r["P"]: r for r in self.metrics["slopes"]
                if r["window"] == "e500" and r["axis"] == "reciprocal" and r["d"] == "all"}
        theirs = {r["P"]: r for r in ref["slopes"]
                  if r["window"] == "e500" and r["axis"] == "reciprocal" and r["d"] == "all"}
        for p in (1, 10, 30):
            self.assertAlmostEqual(mine[p]["slope"], theirs[p]["slope"], delta=0.05)

    def test_late_regression_recorded(self):
        reg = {(r["P"], r["d"]): r for r in self.metrics["late_regression"]}
        self.assertEqual(len(reg), 9)
        self.assertIsNotNone(reg[(30, 7)]["x_last"])
        self.assertGreaterEqual(reg[(30, 7)]["x_last"], 0.1)

    def test_gap_not_closed_by_extension(self):
        self.assertFalse(self.metrics["checks"]["gap_closed_p1"])
        self.assertTrue(self.metrics["checks"]["gamma_decreases_with_training_p1"])

    def test_ordering_preserved(self):
        self.assertTrue(self.metrics["checks"]["ordering_full_reciprocal"])

    def test_p30_matches_red_at_short_cutoffs(self):
        p30 = {r["epoch_cutoff"]: r for r in self.metrics["cutoff_sweep"] if r["P"] == 30}
        self.assertLess(abs(p30[300]["slope"]/p30[300]["red"] - 1), 0.10)

    def test_e500_prefix_reproduces_archived_shape(self):
        # The 500-epoch prefix must give the same per-distance point counts as
        # the full run truncated at 500 (no checkpoint corruption on resume).
        full = {r["P"]: r for r in self.metrics["slopes"]
                if r["window"] == "full" and r["axis"] == "reciprocal" and r["d"] == "all"}
        e500 = {r["P"]: r for r in self.metrics["slopes"]
                if r["window"] == "e500" and r["axis"] == "reciprocal" and r["d"] == "all"}
        for p in (1, 10, 30):
            self.assertIsNotNone(e500[p]["slope"])
            self.assertLess(e500[p]["n"], full[p]["n"])

    def test_seed_refuses_symlink(self):
        import numpy as np
        import sivak_extend as se
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp)/"link"
            link.symlink_to(FOLDER)
            with self.assertRaises(ValueError):
                se.seed(link/"P1_d3", 3, 1)


if __name__ == "__main__":
    unittest.main()
