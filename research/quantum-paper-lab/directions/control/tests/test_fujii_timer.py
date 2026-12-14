"""Checks for scripts/fujii_timer.py.

The pure-standard-library helpers (timer layout, single-spike targets, squared
correlation, layered averaging, capacity, comparison limits and reading the
paper-reference CSV) always run with ``python3 -B`` in an isolated environment
that only provides the Python standard library.  The NumPy-dependent quantum
parts (Haar states, trajectory evolution, direct 64-dim verification,
column-wise correlations, matrix multi-target fitting) are skipped when NumPy is
absent and are exercised by the integration run.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fujii_narma as fn
import fujii_timer as ft


class LayoutTests(unittest.TestCase):
    def test_input_step_function(self):
        self.assertEqual(ft.timer_u(1), 0.0)
        self.assertEqual(ft.timer_u(499), 0.0)
        self.assertEqual(ft.timer_u(500), 1.0)
        self.assertEqual(ft.timer_u(800), 1.0)
        with self.assertRaises(ValueError):
            ft.timer_u(0)
        uu = ft.generate_uu(ft.STEP_TOTAL)
        self.assertEqual(len(uu), ft.STEP_TOTAL)
        self.assertEqual(uu[:499], [0.0] * 499)
        self.assertEqual(uu[499:], [1.0] * (ft.STEP_TOTAL - 499))
        self.assertTrue(ft.validate_layout())

    def test_spike_row_boundaries(self):
        # Kept window k = 401..800, so d=0 -> row 99, d=300 -> row 399.
        self.assertEqual(ft.spike_row(0), 99)
        self.assertEqual(ft.spike_row(300), 399)
        self.assertEqual(ft.target_row(0), 99)
        self.assertEqual(ft.target_row(300), 399)
        # An early-onset spike below the kept window and a spike past the end
        # of the trajectory both raise.
        with self.assertRaises(ValueError):
            ft.spike_row(-100)   # k = 400, one step before the kept window
        with self.assertRaises(ValueError):
            ft.spike_row(301)    # k = 801, past the last step

    def test_all_delays_inside_window(self):
        for d in ft.DELAYS:
            row = ft.spike_row(d)
            self.assertGreaterEqual(row, 0)
            self.assertLess(row, ft.N_KEPT)

    def test_single_spike_target(self):
        y = ft.single_spike_target(6, 2)
        self.assertEqual(y, [0.0, 0.0, 1.0, 0.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            ft.single_spike_target(6, 6)

    def test_substep_sampling_table(self):
        # Shared 10-substep grid sampled at segment ends (matches fujii_narma).
        self.assertEqual(fn.substep_indices(1), [9])
        self.assertEqual(fn.substep_indices(2), [4, 9])
        self.assertEqual(fn.substep_indices(5), [1, 3, 5, 7, 9])
        self.assertEqual(fn.substep_indices(10), list(range(10)))


class StatTests(unittest.TestCase):
    def test_mean_std(self):
        self.assertAlmostEqual(ft.mean([1.0, 2.0, 3.0]), 2.0, places=15)
        self.assertAlmostEqual(ft.population_std([2.0, 2.0, 2.0]), 0.0, places=15)
        self.assertAlmostEqual(
            ft.population_std([1.0, 2.0, 3.0]),
            (2.0 / 3.0) ** 0.5, places=15)
        with self.assertRaises(ValueError):
            ft.mean([])

    def test_corr_squared_perfect_and_anti(self):
        target = [0.0, 1.0, 0.0, 0.0]
        self.assertAlmostEqual(ft.corr_squared(list(target), target), 1.0,
                               places=15)
        self.assertAlmostEqual(ft.corr_squared([-t for t in target], target),
                               1.0, places=15)
        # Constant prediction has zero variance -> 0.
        self.assertEqual(ft.corr_squared([0.5, 0.5, 0.5, 0.5], target), 0.0)
        # Length mismatch raises.
        with self.assertRaises(ValueError):
            ft.corr_squared([0.0, 1.0], target)

    def test_corr_squared_independent_shift(self):
        # Adding a constant does not change the correlation (float tolerance).
        pred = [0.1, 0.4, 0.8, 0.2, 0.9, 0.3]
        target = [0.0, 1.0, 0.0, 0.0, 1.0, 0.0]
        self.assertAlmostEqual(
            ft.corr_squared(pred, target),
            ft.corr_squared([p + 5.0 for p in pred], target), places=10)

    def test_total_capacity(self):
        self.assertEqual(ft.total_capacity([0.1, 0.2, 0.3]), 0.6)
        self.assertAlmostEqual(ft.total_capacity([0.1] * 301), 30.1, places=15)

    def test_layered_averaging(self):
        # Two systems, each with two evaluation trials over three delays.
        systems = [
            ft.system_curve([[0.2, 0.4, 0.6], [0.4, 0.6, 0.8]], [0, 1, 2]),
            ft.system_curve([[0.0, 0.2, 0.4], [0.4, 0.4, 0.0]], [0, 1, 2]),
        ]
        self.assertEqual(len(systems), 2)
        mean_curve, std_curve = ft.aggregate_systems(systems, [0, 1, 2])
        for got, expected in zip(mean_curve, [0.25, 0.4, 0.45]):
            self.assertAlmostEqual(got, expected, places=15)
        self.assertAlmostEqual(std_curve[0],
                               abs(0.3 - 0.25), places=15)
        self.assertAlmostEqual(ft.mean(mean_curve), 11.0 / 30.0, places=15)


class ComparisonTests(unittest.TestCase):
    def test_compare_point(self):
        delta, within = ft.compare_point(0.501, 0.5, 0.02)
        self.assertAlmostEqual(delta, 0.001, places=15)
        self.assertTrue(within)
        delta, within = ft.compare_point(0.6, 0.5, 0.02)
        self.assertFalse(within)

    def test_parse_delay_and_ordering(self):
        self.assertEqual(ft.parse_delay("total"), "total")
        self.assertEqual(ft.parse_delay(" 5 "), 5)
        with self.assertRaises(ValueError):
            ft.parse_delay("abc")
        caps = {1: 1.0, 2: 3.0, 5: 2.0, 10: 4.0}
        self.assertEqual(ft.capacity_ordering(caps), [10, 2, 5, 1])

    def test_load_reference_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "reference.csv"
            path.write_text(
                "V,delay,paper\n"
                "1,0,0.2\n"
                "1,total,5.0\n"
                "10,100,0.4\n",
                encoding="utf-8")
            rows = ft.load_reference(path)
            self.assertEqual(rows, [(1, 0, 0.2), (1, "total", 5.0),
                                    (10, 100, 0.4)])
            # Missing file -> None.
            self.assertIsNone(ft.load_reference(Path(d) / "nope.csv"))

    def test_build_comparison_and_ordering(self):
        # Hand-built result covering all four V values used by the ordering
        # section (1, 2, 5, 10).
        def curve(vals, cap):
            return {
                "d": [0, 1, 2], "mean": vals, "std": [0.1, 0.1, 0.1],
                "total_capacity": cap, "std_of_instance_capacity": 0.3,
            }
        result = {"curves": {1: curve([0.2, 0.3, 0.4], 0.9),
                             2: curve([0.1, 0.2, 0.3], 0.6),
                             5: curve([0.0, 0.1, 0.2], 0.3),
                             10: curve([0.3, 0.4, 0.5], 1.2)}}
        ref = [(1, 0, 0.21), (1, "total", 1.0), (2, 0, 0.0),
               (2, "total", 0.5)]
        rows = ft.build_comparison_rows(result, ref)
        point = rows[0]
        self.assertEqual(point["kind"], "point")
        self.assertAlmostEqual(point["delta"], -0.01, places=15)
        self.assertTrue(point["within_limit"])
        self.assertEqual(rows[1]["kind"], "total")
        self.assertAlmostEqual(rows[1]["delta"], -0.1, places=15)
        self.assertTrue(rows[1]["within_limit"])
        # A per-point miss larger than 0.02 is reported outside.
        self.assertEqual(rows[2]["kind"], "point")
        self.assertAlmostEqual(rows[2]["delta"], 0.1, places=15)
        self.assertFalse(rows[2]["within_limit"])
        self.assertTrue(rows[3]["within_limit"])
        order = ft.ordering_section(result, ref)
        self.assertEqual(order["local_order"], [10, 1, 2, 5])
        # Paper totals only cover V1 and V2, so no full paper order.
        self.assertIsNone(order["paper_order"])
        self.assertIsNone(order["local_matches_paper_order"])


class NumpyVerificationTests(unittest.TestCase):
    """Quantum parts; skipped in the isolated stdlib-only environment."""

    @unittest.skipIf(ft.np is None, "NumPy not available")
    def test_haar_full_state(self):
        rng = ft.np.random.default_rng(ft.SEED)
        rho, sigma = ft.haar_full_state(rng)
        self.assertEqual(rho.shape, (64, 64))
        self.assertEqual(sigma.shape, (32, 32))
        self.assertLess(ft.np.max(ft.np.abs(sigma - sigma.conj().T)), 1e-12)
        self.assertAlmostEqual(float(ft.np.trace(sigma).real), 1.0, places=12)
        # The partial trace over qubit 1 is the residual that feeds the steps.
        block = rho.reshape(2, 32, 2, 32)
        manual = block[0, :, 0, :] + block[1, :, 1, :]
        self.assertLess(ft.np.max(ft.np.abs(sigma - manual)), 1e-12)

    @unittest.skipIf(ft.np is None, "NumPy not available")
    def test_columnwise_corr_matches_scalar(self):
        rng = ft.np.random.default_rng(11)
        P = rng.normal(size=(50, 5))
        Y = rng.integers(0, 2, size=(50, 5)).astype(float)
        fast = ft._columnwise_corr_squared(P, Y)
        for j in range(5):
            expected = ft.corr_squared(list(P[:, j]), list(Y[:, j]))
            self.assertAlmostEqual(fast[j], expected, places=12)

    @unittest.skipIf(ft.np is None, "NumPy not available")
    def test_matrix_multi_target_lstsq_equals_columns(self):
        rng = ft.np.random.default_rng(12)
        X = rng.normal(size=(20, 3))
        Y = rng.normal(size=(20, 4))
        design = ft.np.column_stack([ft.np.ones(20), X])
        W, _, _, _ = ft.np.linalg.lstsq(design, Y, rcond=ft.RCOND)
        for j in range(4):
            wj, _, _, _ = ft.np.linalg.lstsq(design, Y[:, j], rcond=ft.RCOND)
            self.assertLess(ft.np.max(ft.np.abs(W[:, j] - wj)), 1e-12)

    @unittest.skipIf(ft.np is None, "NumPy not available")
    def test_direct_64_dim_agreement_haar(self):
        rng = ft.np.random.default_rng(ft.SEED)
        matrix, _ = fn.hamiltonian(rng)
        blocks = fn.substep_propagators(matrix)
        rho_full, sigma0 = ft.haar_full_state(
            ft.np.random.default_rng(42))
        read_err, sigma_err = ft.direct_verify(
            matrix, blocks, rho_full, sigma0, ft.VERIFY_US)
        self.assertLess(read_err, 1e-9)
        self.assertLess(sigma_err, 1e-9)

    @unittest.skipIf(ft.np is None, "NumPy not available")
    def test_evolve_readouts_shape_and_trace(self):
        rng = ft.np.random.default_rng(1)
        matrix, _ = fn.hamiltonian(rng)
        blocks = fn.substep_propagators(matrix)
        _, sigma0 = ft.haar_full_state(ft.np.random.default_rng(2))
        grid, max_tr = ft.evolve_readouts(matrix, blocks, sigma0)
        self.assertEqual(grid.shape, (ft.N_KEPT, ft.SUBSTEPS, ft.N_QUBITS))
        self.assertLess(max_tr, 1e-9)
        self.assertTrue(ft.np.all(grid >= -1e-12))
        self.assertTrue(ft.np.all(grid <= 1.0 + 1e-12))



class TimerPathTests(unittest.TestCase):
    def test_delay_interpolation_and_grid(self):
        from read_fujii_timer import curve
        start, end = (42.302134, 25.185911), (282.349264, 145.203520)
        values = curve([start, end])
        self.assertEqual(len(values), 101)
        self.assertAlmostEqual(values[50], .5)
        for mid in (start, (43., 25.185911)):
            with self.assertRaises(ValueError):
                curve([start, mid, end])


if __name__ == "__main__":
    unittest.main()