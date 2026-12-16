#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standard-library tests for scripts/peters_operations.py."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import peters_operations as po  # noqa: E402


class TestStructureCounts(unittest.TestCase):
    def test_differentiator_affine_and_mlps(self):
        d = po.count_differentiator()
        self.assertEqual(
            (
                d.parts["lowpass_update"],
                d.parts["change"],
                d.parts["depth_input"],
                d.parts["depth_action"],
                d.total(),
            ),
            (3, 1, 2, 5, 11),
        )
        a = po.count_affine()
        self.assertEqual(
            (
                a.parts["linear_mul"],
                a.parts["linear_add"],
                a.parts["preprocessing"],
                a.total(),
            ),
            (28, 28, 9, 72),
        )
        small, large = po.count_mlp((16, 16)), po.count_mlp((64, 64))
        self.assertEqual(
            (
                small.parts["layer1_mul"],
                small.parts["layer2_mul"],
                small.parts["layer3_mul"],
                small.parts["layer2_bias"],
                small.parts["layer1_leaky_relu"],
                small.total(),
            ),
            (448, 256, 16, 16, 16, 1520),
        )
        self.assertEqual(
            (
                large.parts["layer2_mul"],
                large.parts["layer2_bias"],
                large.parts["layer2_leaky_relu"],
                large.total(),
            ),
            (4096, 64, 64, 12176),
        )
        self.assertEqual(
            sum(small.parts[k] for k in small.parts if k.endswith("_mul")), 720
        )
        self.assertEqual(
            sum(large.parts[k] for k in large.parts if k.endswith("_mul")), 5952
        )

    def test_kalman_and_particle_layers(self):
        self.assertEqual((po.mm(3, 3, 3), po.mm(3, 3, 1), po.mm(1, 3, 1)), (45, 15, 5))
        k = po.count_kalman()
        self.assertEqual(
            (
                k.parts["predict"],
                k.parts["update"],
                k.parts["control_readout"],
                k.parts["depth_action"],
                k.total(),
            ),
            (114, 186, 13, 5, 318),
        )
        p = po.count_particle()
        expected = {
            "prediction_rate_drift": 17969152,
            "prediction_rate_diffusion": 3526656,
            "forecast_rate_drift": 11395072,
            "prediction_substep_overhead": 4784128,
            "forecast_substep_overhead": 2048000,
            "gaussian_variates": 164352,
            "likelihood": 6144,
            "depth_action": 5,
        }
        self.assertEqual(p.parts, expected)
        self.assertEqual(p.total(), 39893509)
        self.assertEqual(p.total() - p.parts["depth_action"], 39893504)

    def test_source_update(self):
        d = po.source_update()
        self.assertEqual(d["kalman_with_noise_ops"], 336)
        self.assertEqual(d["actor_preprocessing"], 20)
        self.assertEqual(d["prediction_drift_calls"], 264)
        self.assertEqual(d["prediction_noise_calls"], 128)
        self.assertEqual(d["forecast_steps"], 50)
        self.assertEqual(d["forecast_drift_calls"], 208)
        self.assertEqual(d["gaussian_variates"], 164352)

    def test_all_computed_totals(self):
        totals = {name: c.total() for name, c in po.compute_counts().items()}
        self.assertEqual(
            totals,
            {
                "differentiator": 11,
                "affine": 72,
                "kalman": 318,
                "mlp": 1520,
                "mlp_large": 12176,
                "particle": 39893509,
            },
        )


class TestPareto(unittest.TestCase):
    def test_dominance_and_frontiers(self):
        r = {
            "a": {"ops": 10, "energy": 5.0, "retention": 90.0},
            "b": {"ops": 20, "energy": 4.0, "retention": 80.0},
            "c": {"ops": 10, "energy": 5.0, "retention": 90.0},
            "d": {"ops": 30, "energy": 6.0, "retention": 85.0},
        }
        three = (("ops", "min"), ("energy", "min"), ("retention", "max"))
        self.assertTrue(po.dominates(r["a"], r["d"], three))
        self.assertFalse(po.dominates(r["a"], r["c"], three))
        self.assertEqual(po.nondominated(r, three), ["a", "b", "c"])


class TestRealInputs(unittest.TestCase):
    @unittest.skipUnless(
        (ROOT / "results/cavity-full-20261102/AuthorFig4.json").exists(),
        "real archived inputs unavailable",
    )
    def test_metrics_deterministic_and_matching(self):
        first, second = po.build_metrics(ROOT), po.build_metrics(ROOT)
        self.assertEqual(first, second)
        self.assertEqual(first["figure4ab"]["fig4_vs_author_max_numeric_diff"], 0.0)
        self.assertEqual(
            (first["status_scope"], first["paper_reproduced"]), ("execution", False)
        )
        hot = first["figure4ab"]["scenarios"]["hot_delta12p5"]
        self.assertEqual(
            hot["three_objective_nondominated"],
            ["differentiator", "mlp", "mlp_large", "particle"],
        )
        self.assertEqual(
            hot["three_objective_dominated_by"]["affine"], ["differentiator"]
        )
        self.assertEqual(
            first["figure4ab"]["scenarios"]["nominal"]["three_objective_dominated_by"],
            {name: [] for name in po.CONTROLLERS},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
