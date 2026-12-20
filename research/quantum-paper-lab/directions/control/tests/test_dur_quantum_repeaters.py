import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dur_quantum_repeaters as dq


class DurQuantumRepeaters(unittest.TestCase):
    def test_fixed_points_and_swapping(self):
        fmin, fmax = dq.dur_fixed_points(0.97, 1.0)
        self.assertAlmostEqual(fmin + fmax, 1.5, places=12)
        self.assertAlmostEqual(dq.swapping_fidelity(1.0, 5), 1.0, places=14)
        self.assertAlmostEqual(dq.swapping_fidelity(0.75, 2), 7.0 / 12.0, places=12)
        self.assertAlmostEqual(dq.simulate_swapping(1.0, 2, eta=0.8), 0.8, places=12)

    def test_dejmps_ideal_bell_weights(self):
        # Ideal DEJMPS output numerators for A,B,C,D = 0.7,0.1,0.15,0.05.
        state, probability = dq.purify_step_exact(dq.bell_diag(0.7, 0.1, 0.15, 0.05), scheme="B")
        self.assertAlmostEqual(probability, 0.68, places=12)
        for weight, numerator in zip(dq.bell_weights(state), (0.5, 0.015, 0.025, 0.14)):
            self.assertAlmostEqual(weight, numerator / 0.68, places=12)

    def test_noisy_resource_uses_physical_success_probability(self):
        # With ideal readout, the maximally mixed gate-failure component passes half the time.
        resource, _ = dq.resources_scheme_ab(0.9, 1.0, 0.9, 0.99)
        self.assertIsNone(resource)
        resource, _ = dq.resources_scheme_ab(0.99, 1.0, 0.9, 0.915)
        success = 0.99**2 * (0.9**2 + 2 * 0.9 * (0.1 / 3) + 5 * (0.1 / 3)**2)
        success += (1 - 0.99**2) / 2
        self.assertAlmostEqual(resource, 2 / success, places=12)

    def test_every_table_cell_uses_its_protocol_tolerance(self):
        for scheme in "ABC":
            for segments in (128, 1024):
                for prefix, tolerance in (("R", 0.02), ("t", 0.15)):
                    key = f"{prefix}_{segments}"
                    for relative, expected in ((tolerance - 0.001, True), (tolerance + 0.001, False)):
                        with self.subTest(scheme=scheme, key=key, relative=relative):
                            values = {scheme: {key: 100 * (1 + relative)}}
                            checks = dq.table_checks(values, values, {scheme: {key: 100}})
                            self.assertEqual(checks[scheme][key]["passed"], expected)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "metrics.json"
            res = dq.run(output)
            self.assertFalse(json.loads(output.read_text())["paper_reproduced"])
            self.assertLess(res["scheme_A_eq9_vs_exact_max_diff"], 1e-12)
            self.assertAlmostEqual(res["purification_gate_threshold_p2"], math.sqrt(0.9), places=12)
            self.assertTrue(all(res["local_checks"].values()))
            table = res["nested_repeater_F0_096_p_0995"]
            self.assertFalse(table["all_cells_within_tolerance"])
            for scheme in "ABC":
                self.assertEqual(set(table["checks"][scheme]), {"R_128", "R_1024", "t_128", "t_1024"})
            for segments, reference in ((128, 329), (1024, 4118)):
                cell = table["checks"]["B"][f"R_{segments}"]
                self.assertEqual(cell["paper"], reference)
                self.assertLess(cell["computed"] / reference, 3)
                self.assertFalse(cell["passed"])
                self.assertIsNone(table["computed_times"]["C"][f"t_{segments}"])
                self.assertFalse(table["checks"]["C"][f"t_{segments}"]["passed"])


if __name__ == "__main__":
    unittest.main()
