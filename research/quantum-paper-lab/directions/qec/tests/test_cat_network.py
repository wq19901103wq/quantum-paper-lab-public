"""Physical amplitude and distribution tests for the Fig.7 single-layer circuit."""
import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import cat_network as network


class CatNetworkTests(unittest.TestCase):
    def test_encoding_and_inverse(self):
        a = 1/math.sqrt(2)
        for p in range(1, 6):
            encoded = network.network(network.initial(p), p)
            self.assertEqual(set(encoded), {0, (1 << (p+1))-1})
            self.assertAlmostEqual(encoded[0].real, a)
            self.assertEqual(network.network(encoded, p), network.initial(p))

    def test_y_is_actual_matrix_with_relative_phase(self):
        # Include complex superposition; a probability-only Y cannot pass.
        state = {0: .6+0j, 2: .8j}
        result = network.pauli(state, 1, "Y")
        self.assertEqual(result, {2: .6j, 0: .8+0j})
        self.assertEqual(network.pauli(result, 1, "Y"), state)
        for position in range(1, 6):
            error = ["I"]*5
            error[position-1] = "Y"
            projections = network.project(network.evolve(error), 5)
            s, bell = network.predicted(error)
            self.assertAlmostEqual(projections[s, bell].imag, 1)
            self.assertEqual(bell, 3 if position == 1 else 1)
            self.assertEqual(s, (1, 1, 1, 1) if position == 1 else
                             tuple(int(j == position) for j in range(2, 6)))

    def test_known_outputs_and_bell_sign(self):
        cases = {"IIIII": ((0, 0, 0, 0), 0),
                 "XIIII": ((1, 1, 1, 1), 2),
                 "ZIIII": ((0, 0, 0, 0), 1),
                 "IXIII": ((1, 0, 0, 0), 0),
                 "XXXXX": ((0, 0, 0, 0), 2),
                 "YYYYY": ((0, 0, 0, 0), 3)}
        for error, expected in cases.items():
            amplitudes = network.project(network.evolve(error), 5)
            self.assertAlmostEqual(abs(amplitudes[expected])**2, 1)
            self.assertEqual(max(amplitudes, key=lambda k: abs(amplitudes[k])), expected)

    def test_every_error_and_weight_budget(self):
        for p in range(1, 6):
            counts, records, checks = network.profile(p)
            self.assertEqual(len(records), 4**p)
            self.assertEqual(checks["label_mismatches"], 0)
            for key in ("phase_error", "normalization_error", "bell_leakage"):
                self.assertLess(checks[key], 1e-12)
            for w in range(p+1):
                actual = math.fsum(bell[w] for values in counts.values() for bell in values)
                self.assertAlmostEqual(actual, math.comb(p, w)*3**w, places=9)

    def test_joint_equations_all_syndromes(self):
        counts, _, _ = network.profile(5)
        for f in network.GRID:
            joint = network.distribution(counts, f)
            analytic = network.equations(5, f)
            self.assertEqual(len(joint), 16)
            self.assertAlmostEqual(math.fsum(map(math.fsum, joint.values())), 1)
            for s in joint:
                for actual, expected in zip(joint[s], analytic[s]):
                    self.assertAlmostEqual(actual, expected, places=12)
        perfect = network.distribution(counts, 1)
        self.assertAlmostEqual(perfect[(0, 0, 0, 0)][0], 1)
        self.assertAlmostEqual(network.qss(perfect), 0)

    def test_independent_qss_and_threshold(self):
        counts, _, _ = network.profile(1)
        for f in (.75, .81, .9):
            q = (1-f)/3
            self.assertAlmostEqual(network.rate(counts, f),
                                   1-network.entropy([f, q, q, q]), places=12)
        counts, _, _ = network.profile(5)
        threshold = network.root(lambda f: network.rate(counts, f))
        self.assertLessEqual(abs(threshold-.80964), .000005)
        self.assertAlmostEqual(threshold, .809643911954, places=11)
        self.assertLess(network.rate(counts, threshold-1e-7), 0)
        self.assertGreater(network.rate(counts, threshold+1e-7), 0)
        self.assertAlmostEqual(network.rate(counts, .81), .00015546902, places=11)

    def test_invalid_input(self):
        for p in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                network.profile(p)
        with self.assertRaises(ValueError):
            network.distribution(network.profile(1)[0], 1.1)


if __name__ == "__main__":
    unittest.main()
