"""Checks of the pure-standard-library core of scripts/fujii_narma.py.

The quantum-propagation parts need NumPy and are skipped when NumPy is absent, so the
suite still runs with ``python3 -B`` in an isolated environment that only provides the
Python standard library.  The pure-stdlib checks cover the deterministic input signal,
the NARMA target recurrences and alignment, the pure-state input injection (coherence),
the two-significant-figure comparison limit and the NMSE definition.
"""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fujii_narma as fn


class SignalTests(unittest.TestCase):
    def test_range_and_bounds(self):
        values = [fn.signal_at(k) for k in range(1, 5001)]
        for v in values:
            self.assertTrue(0.0 <= v <= 0.2 + 1e-12, v)
        # Nontrivial excursion across the 5000 samples without reaching the exact
        # end points of [0, 0.2].
        self.assertGreater(min(values), 0.0)
        self.assertLess(max(values), 0.2 + 1e-12)
        self.assertGreater(max(values), 0.19)

    def test_known_points_recomputed(self):
        for k in (1, 2, 100, 5000):
            w = 2.0 * math.pi / 100.0
            expected = 0.1 * (1.0
                              + math.sin(w * 2.11 * k)
                              * math.sin(w * 3.73 * k)
                              * math.sin(w * 4.11 * k))
            self.assertAlmostEqual(fn.signal_at(k), expected, places=15)

    def test_definite_positive(self):
        self.assertGreater(fn.signal_at(1), 0.0)


class InputStateTests(unittest.TestCase):
    def test_amplitudes(self):
        for u in (0.0, 0.2, 0.5, 0.8, 1.0):
            a, b = fn.input_amplitudes(u)
            self.assertAlmostEqual(a * a + b * b, 1.0, places=15)
            self.assertAlmostEqual(b * b, u, places=15)
            self.assertAlmostEqual(a, math.sqrt(1.0 - u), places=15)

    def test_density_matrix_normalization(self):
        for u in (0.0, 0.2, 0.5, 0.8, 1.0):
            dm = fn.input_pure_density(u)
            self.assertAlmostEqual(dm[0][0] + dm[1][1], 1.0, places=15)

    def test_pure_state_coherence(self):
        # A classical mixture would have a zero off-diagonal element.
        for u in (0.2, 0.5, 0.8):
            dm = fn.input_pure_density(u)
            expected = math.sqrt(u * (1.0 - u))
            self.assertAlmostEqual(dm[0][1], expected, places=15)
            self.assertAlmostEqual(dm[1][0], expected, places=15)
            self.assertGreater(expected, 0.0)
            self.assertTrue(fn.has_expected_coherence(dm, u))

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            fn.input_amplitudes(-0.1)
        with self.assertRaises(ValueError):
            fn.input_amplitudes(1.1)


class NarmaTargetTests(unittest.TestCase):
    def test_n2_hand_recurrence(self):
        s = [0.2, 0.3, 0.1]
        y = fn.narma_targets(s, 2, 17)
        # y_0 = 0, s_0 = 0.
        self.assertEqual(y[0], 0.0)
        self.assertAlmostEqual(y[1], 0.1, places=15)           # y_1 = .1
        self.assertAlmostEqual(y[2],
                               0.4 * 0.1 + 0.4 * 0.1 * 0.0 + 0.6 * 0.2 ** 3 + 0.1,
                               places=15)                       # s_1 = 0.2
        self.assertAlmostEqual(y[3],
                               0.4 * y[2] + 0.4 * y[2] * y[1] + 0.6 * 0.3 ** 3 + 0.1,
                               places=15)

    def test_general_negative_time_zero(self):
        # For order 5 the very first targets see s_prev = 0, so only the +0.1 drift
        # and the 0.3 feedback contribute near the start.
        s = [0.2] * 5
        y = fn.narma_targets(s, 5, 18)
        self.assertEqual(y[0], 0.0)
        self.assertAlmostEqual(y[1], 0.1, places=15)            # no s_prev, no history
        self.assertAlmostEqual(y[2],
                               0.3 * y[1] + 0.05 * y[1] * y[1] + 0.1, places=15)
        # s_{k-order+1} for k=4, order=5 -> s_0 = 0, so still no product term.
        self.assertAlmostEqual(y[5],
                               0.3 * y[4] + 0.05 * y[4] * sum(y[4::-1]) + 0.1,
                               places=15)

    def test_general_product_appears_at_k_ge_order(self):
        # k = order sees s_{1} in the product (k-order+1 = 1), 1-indexed.
        order = 5
        s = [0.2] * (order + 2)
        y = fn.narma_targets(s, order, 18)
        y_order = fn.narma_targets(s, order, 18)
        total = math.fsum(y[order - j] for j in range(order))
        expected = 0.3 * y[order] + 0.05 * y[order] * total \
            + 1.5 * s[0] * s[order - 1] + 0.1
        self.assertAlmostEqual(y_order[order + 1], expected, places=15)

    def test_alignment_after_washout(self):
        s = [0.1] * 12
        y = fn.narma_targets(s, 2, 17)
        aligned = fn.aligned_targets(y, washout=6)
        # Rows kept for input steps 7..12 map to y_8..y_13.
        self.assertEqual(len(aligned), 6)
        self.assertEqual(aligned[0], y[8])
        self.assertEqual(aligned[-1], y[13])

    def test_nmse_definition(self):
        with self.assertRaises(ValueError):
            fn.nmse([], [1.0])
        r = fn.nmse([1.0, 0.0], [1.0, 1.0])
        self.assertAlmostEqual(r, 0.5, places=15)   # 1/2
        with self.assertRaises(ArithmeticError):
            fn.nmse([1.0], [0.0])


class ComparisonLimitTests(unittest.TestCase):
    def test_two_digit_half_limits(self):
        self.assertAlmostEqual(fn.two_digit_limit(1.7e-5), 5e-7, places=20)
        self.assertAlmostEqual(fn.two_digit_limit(1e-5), 5e-7, places=20)
        self.assertAlmostEqual(fn.two_digit_limit(3e-3), 5e-5, places=20)
        self.assertAlmostEqual(fn.two_digit_limit(4.9e-8), 5e-10, places=20)
        self.assertAlmostEqual(fn.two_digit_limit(4e-5), 5e-7, places=20)
        self.assertAlmostEqual(fn.two_digit_limit(2.6e-3), 5e-5, places=20)

    def test_paper_table_shape_and_limits(self):
        self.assertEqual(set(fn.PAPER_TABLE), set(fn.TASKS))
        for task in fn.TASKS:
            self.assertEqual(set(fn.PAPER_TABLE[task]), set(fn.READOUTS))
            # Paper ordering is strictly decreasing NMSE in LR, V1, V2, V5, V10.
            self.assertTrue(fn.monotone_decreasing(fn.PAPER_TABLE[task]))


class SubstepIndexTests(unittest.TestCase):
    def test_sampling_times(self):
        self.assertEqual(fn.substep_indices(1), [9])
        self.assertEqual(fn.substep_indices(2), [4, 9])
        self.assertEqual(fn.substep_indices(5), [1, 3, 5, 7, 9])
        self.assertEqual(fn.substep_indices(10), list(range(10)))

    def test_readout_v(self):
        self.assertEqual(fn.readout_V("LR"), 0)
        self.assertEqual(fn.readout_V("V10"), 10)


class NumpyVerificationTests(unittest.TestCase):
    """Short validation runs that need NumPy; skipped in the isolated snapshot."""

    @unittest.skipIf(fn.np is None, "NumPy not available")
    def test_linear_baseline_against_scalar_regression(self):
        # Separate scalar recurrence with a rolling history and centered covariance.
        x = [0.] + fn.generate_signal(fn.TOTAL)
        train = range(1001, 4001)
        test = range(4001, 5001)
        for n in (2, 5, 10, 15, 20):
            y = [0., .1]
            for k in range(1, 5001):
                prev = y[-1]
                if n == 2:
                    y.append(.4*prev*(1+y[-2]) + .6*x[k]**3 + .1)
                else:
                    y.append(prev*(.3+.05*sum(y[-n:])) + 1.5*x[max(0, k-n+1)]*x[k] + .1)
            a = sum(x[k] for k in train)/3000
            b = sum(y[k+1] for k in train)/3000
            w = (sum((x[k]-a)*(y[k+1]-b) for k in train) /
                 sum((x[k]-a)**2 for k in train))
            expected = (sum((b+w*(x[k]-a)-y[k+1])**2 for k in test) /
                        sum(y[k+1]**2 for k in test))
            target = fn.aligned_targets(fn.narma_targets(x[1:], n, 17 if n == 2 else 18))
            self.assertAlmostEqual(fn.fit_nmse(x[1001:], target), expected, places=14)

    @unittest.skipIf(fn.np is None, "NumPy not available")
    def test_hamiltonian_hermitian_and_size(self):
        rng = fn.np.random.default_rng(fn.SEED)
        matrix, couplings = fn.hamiltonian(rng)
        self.assertEqual(matrix.shape, (64, 64))
        self.assertEqual(len(couplings), 15)
        diff = fn.np.max(fn.np.abs(matrix - matrix.conj().T))
        self.assertLess(diff, 1e-12)
        # Diagonal field h/Delta=0.5 is diagonal.
        self.assertAlmostEqual(matrix[0, 0], 0.5 * 6, places=12)

    @unittest.skipIf(fn.np is None, "NumPy not available")
    def test_step_small_sequence(self):
        rng = fn.np.random.default_rng(7)
        matrix, _ = fn.hamiltonian(rng)
        blocks = fn.substep_propagators(matrix)
        sigma = fn.np.zeros((32, 32), complex)
        sigma[0, 0] = 1.0
        us = (0.2, 0.5, 0.9)
        max_tr = 0.0
        for u in us:
            readouts, sigma, tr_err = fn.step_features(blocks, sigma, u)
            max_tr = max(max_tr, tr_err)
            self.assertEqual(readouts.shape, (10, 6))
            self.assertTrue(fn.np.all(readouts >= -1e-12))
            self.assertTrue(fn.np.all(readouts <= 1.0 + 1e-12))
        self.assertLess(max_tr, 1e-9)

    @unittest.skipIf(fn.np is None, "NumPy not available")
    def test_direct_64_dim_agreement(self):
        rng = fn.np.random.default_rng(fn.SEED)
        matrix, _ = fn.hamiltonian(rng)
        blocks = fn.substep_propagators(matrix)
        us = [0.1, 0.4, 0.9, 0.25, 0.75]
        read_err, sigma_err = fn.direct_verify(matrix, blocks, us)
        self.assertLess(read_err, 1e-9)
        self.assertLess(sigma_err, 1e-9)


if __name__ == "__main__":
    unittest.main()
