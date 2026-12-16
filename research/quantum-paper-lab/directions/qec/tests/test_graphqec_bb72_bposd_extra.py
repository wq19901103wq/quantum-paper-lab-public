"""Stdlib tests for graphqec_bb72_bposd_extra aggregation."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from graphqec_bb72_bposd_extra import combine


class GraphQECBB72ExtraTests(unittest.TestCase):
    def test_locked_ranks_and_synthetic_extension(self):
        old = json.loads((ROOT / "results/graphqec-band-20261215/locked/metrics.json").read_text())["records"][0]
        # Reproduce the archived 80k result when no extra ranks are added.
        base = combine(old["ranks"], [])
        self.assertAlmostEqual(base["local_per_round"], 0.007096571, places=8)
        self.assertEqual(base["verdict_vs_author"], "outside")

        # Add 32 synthetic ranks where every shot has exactly 6 wrong bits.
        synthetic = [
            dict(seed=424250 + i, shots=10_000, wrong_bits_histogram=[0] * 6 + [10_000] + [0] * 6)
            for i in range(32)
        ]
        full = combine(old["ranks"], synthetic)
        self.assertEqual(full["shots"], 400_000)
        self.assertEqual(full["wrong_bits"], old["failed_qubits"] + 320_000 * 6)
        self.assertEqual(full["failed_blocks"], old["failed_shots"] + 320_000)

    def test_archived_run_consistency(self):
        out = ROOT / "results/graphqec-bb72-bposd-400k-20261216/metrics.json"
        if not out.exists():
            self.skipTest("400k run not archived yet")
        data = json.loads(out.read_text())
        self.assertEqual(len(data["ranks"]), 32)
        self.assertEqual([r["seed"] for r in data["ranks"]], list(range(424250, 424282)))
        self.assertEqual(data["comparison"]["shots"], 400_000)


if __name__ == "__main__":
    unittest.main()
