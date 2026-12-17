import importlib.util
import itertools
import math
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "fern_css_channel.py"
spec = importlib.util.spec_from_file_location("fern_css_channel", SCRIPT)
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)


class FullChannelTests(unittest.TestCase):
    def test_small_code_against_exhaustive_pauli_strings(self):
        q = [[0.61, 0.11], [0.19, 0.09]]
        for a, b in ((1, 1), (1, 3), (3, 1), (3, 3)):
            expected = [[[], []], [[], []]]
            for labels in itertools.product(range(4), repeat=a * b):
                weight = 1.0
                outer_u = 0
                outer_v = 0
                for j in range(b):
                    majority_u = 0
                    parity_v = 0
                    for i in range(a):
                        label = labels[j * a + i]
                        u, v = label >> 1, label & 1
                        weight *= q[u][v]
                        majority_u += u
                        parity_v ^= v
                    outer_u ^= int(majority_u > a // 2)
                    outer_v += parity_v
                expected[outer_u][int(outer_v > b // 2)].append(weight)
            actual = fc.block(a, b, q)
            for u in range(2):
                for v in range(2):
                    self.assertAlmostEqual(actual[u][v], math.fsum(expected[u][v]), places=13)

    def test_independent_pauli_input_recovers_vb_axis_maps(self):
        for a, b in ((3, 5), (5, 5)):
            px, pz = 0.13, 0.21
            q = [[(1 - px) * (1 - pz), (1 - px) * pz], [px * (1 - pz), px * pz]]
            result = fc.block(a, b, q)
            lx, lz = fc.marginals(result)
            expected_x = (1 - fc.axis_map(a, 1 - 2 * px) ** b) / 2
            expected_z = (1 - fc.axis_map(b, (1 - 2 * pz) ** a)) / 2
            self.assertAlmostEqual(lx, expected_x, places=13)
            self.assertAlmostEqual(lz, expected_z, places=13)

    def test_same_marginals_can_change_joint_output(self):
        q0 = fc.channel(0.12, 0.18, 0)
        q1 = fc.channel(0.12, 0.18, 0.12)
        self.assertEqual(fc.marginals(q0), fc.marginals(q1))
        self.assertNotEqual(fc.block(3, 5, q0), fc.block(3, 5, q1))

    def test_output_is_normalized_and_fidelity_is_identity_overlap(self):
        out = fc.block(3, 5, fc.channel(0.1, 0.1, 0.05))
        self.assertAlmostEqual(sum(map(sum, out)), 1, places=13)
        for row in fc.calculate()[1]:
            self.assertAlmostEqual(
                row["F_identity"],
                1 - sum(row[k] for k in ["P_X", "P_Y", "P_Z"]),
                places=12,
            )

    def test_single_flip_corrected_on_bit_axis(self):
        result = fc.block(3, 1, fc.channel(0.1, 0, 0))
        self.assertAlmostEqual(result[1][0], 0.028)
        self.assertAlmostEqual(fc.block(3, 1, fc.channel(0, 0.1, 0))[0][1], 0.244)
        with self.assertRaises(ValueError):
            fc.block(2, 1, fc.channel(0.1, 0, 0))


if __name__ == "__main__":
    unittest.main()
