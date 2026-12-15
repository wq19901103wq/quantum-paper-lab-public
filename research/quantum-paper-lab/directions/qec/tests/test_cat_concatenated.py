"""Independent sparse Bell-state circuit checks, including all physical singles."""

import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cat_concatenated as cat


def amplitude_outcome(inner, outer, errors):
    """Actual complex amplitudes, reference bit N; no Pauli column used."""
    n = inner * outer
    state = {0: 1 / math.sqrt(2), (1 << n) | 1: 1 / math.sqrt(2)}

    def apply_gate(g):
        nonlocal state
        op, c, t = g
        if op == "CX":
            state = {b ^ (((b >> c) & 1) << t): a for b, a in state.items()}
        else:
            out = {}
            for b, a in state.items():
                zero = b & ~(1 << c)
                out[zero] = out.get(zero, 0j) + a / math.sqrt(2)
                one = zero | (1 << c)
                out[one] = out.get(one, 0j) + (
                    -1 if b & (1 << c) else 1
                ) * a / math.sqrt(2)
            state = {b: a for b, a in out.items() if abs(a) > 1e-14}

    # Construct Fig.7 encoder independently, then its inverse.
    encoder = [("CX", 0, b * inner) for b in range(1, outer)]
    encoder += [("H", b * inner, b * inner) for b in reversed(range(outer))]
    for b in reversed(range(outer)):
        encoder += [("CX", b * inner, b * inner + j) for j in range(1, inner)]
    for g in encoder:
        apply_gate(g)
    for j, operator in enumerate(errors):
        out = {}
        for b, a in state.items():
            bit = (b >> j) & 1
            if operator == "Y":
                a *= -1j if bit else 1j
            elif operator == "Z":
                a *= -1 if bit else 1
            out[b ^ ((1 << j) if operator in ("X", "Y") else 0)] = a
        state = out
    for g in reversed(encoder):
        apply_gate(g)
    amplitudes = {}
    for b, a in state.items():
        r, logical = (b >> n) & 1, b & 1
        s = (b & ((1 << n) - 1)) >> 1
        for z in (0, 1):
            key = (s << 2) | ((logical ^ r) << 1) | z
            amplitudes[key] = amplitudes.get(key, 0j) + a * (
                -1 if z and r else 1
            ) / math.sqrt(2)
    probabilities = {k: abs(a) ** 2 for k, a in amplitudes.items()}
    key = max(probabilities, key=probabilities.get)
    if (
        abs(probabilities[key] - 1) > 1e-12
        or abs(sum(probabilities.values()) - 1) > 1e-12
    ):
        raise AssertionError(probabilities)
    return key


class ConcatenatedTests(unittest.TestCase):
    def test_gate_order_and_inversion(self):
        expected = [
            ("CX", 0, 2),
            ("CX", 0, 1),
            ("CX", 3, 5),
            ("CX", 3, 4),
            ("H", 0, 0),
            ("H", 3, 3),
            ("CX", 0, 3),
        ]
        self.assertEqual(cat.gates(3, 2), expected)
        for n, m in ((3, 5), (5, 3)):
            circuit = cat.gates(n, m)
            for j in range(n * m):
                for pair in ((1 << j, 0), (0, 1 << j)):
                    out = cat.propagate(*pair, circuit)
                    self.assertEqual(cat.propagate(*out, list(reversed(circuit))), pair)

    def test_all_physical_singles_and_no_error_amplitudes(self):
        for n, m in ((3, 5), (5, 3)):
            self.assertEqual(amplitude_outcome(n, m, "I" * (n * m)), 0)
            for j in range(n * m):
                for p in "XZY":
                    errors = ["I"] * (n * m)
                    errors[j] = p
                    x = (1 << j) if p in "XY" else 0
                    z = (1 << j) if p in "ZY" else 0
                    self.assertEqual(
                        amplitude_outcome(n, m, errors), cat.outcome(x, z, n, m)
                    )

    def test_small_exhaustive_amplitudes_and_probabilities(self):
        for n, m in ((2, 2), (3, 1), (1, 3)):
            model = cat.Physical(n, m)
            brute = [0] * model.size
            for errors in itertools.product("IXZY", repeat=n * m):
                key = amplitude_outcome(n, m, errors)
                x = sum((p in "XY") << j for j, p in enumerate(errors))
                z = sum((p in "ZY") << j for j, p in enumerate(errors))
                self.assertEqual(key, cat.outcome(x, z, n, m))
                # F=13/16 and common denominator 48.
                brute[key] += 39 ** errors.count("I") * 3 ** (n * m - errors.count("I"))
            values, total = model.joint(13, 16)
            self.assertEqual(values, brute)
            self.assertEqual(total, 48 ** (n * m))

    def test_exact_xor_convolution_15(self):
        for n, m in ((3, 5), (5, 3)):
            model = cat.Physical(n, m)
            direct = [0] * model.size
            direct[0] = 1
            for x, z in model.cols:
                direct = [
                    39 * v + 3 * (direct[i ^ x] + direct[i ^ z] + direct[i ^ x ^ z])
                    for i, v in enumerate(direct)
                ]
            values, total = model.joint(13, 16)
            self.assertEqual(values, direct)
            self.assertEqual(sum(values), total)
            self.assertGreater(min(values), 0)
            self.assertEqual(sum(model.weight_histogram), 65536)
            checks = cat.map_checks(model)
            self.assertEqual(checks["commutator_mismatches"], 0)
            self.assertEqual(checks["joint_map_rank"], 16)
            self.assertEqual(checks["syndrome_map_rank"], 14)

    def test_endpoints_uniform_and_rare_probabilities(self):
        for n, m in ((3, 5), (5, 3)):
            model = cat.Physical(n, m)
            values, total = model.joint(1, 1)
            self.assertEqual(values[0], total)
            self.assertEqual(sum(v > 0 for v in values), 1)
            self.assertEqual(cat.conditional_entropy(values, total), 0)
            values, total = model.joint(1, 4)
            self.assertEqual(len(set(values)), 1)
            self.assertAlmostEqual(cat.conditional_entropy(values, total), 2, places=14)
            values, total = model.joint((1 << 30) - 1, 1 << 30)
            self.assertGreater(min(values), 0)
            self.assertEqual(sum(values), total)
            self.assertLess(min(values) / total, 1e-40)

    def test_existing_ordered_joint(self):
        for n, m in ((3, 5), (5, 3)):
            result = cat.compare_existing(cat.Physical(n, m), 81, 100)
            self.assertLess(result["joint_max_abs_error"], 1e-12)
            self.assertLess(abs(result["entropy_difference"]), 1e-12)
            self.assertLess(abs(result["axes_entropy_difference"]), 1e-12)

    def test_published_threshold_signs(self):
        # Paper tolerance is not loosened: 3x5 is already positive at F-.000005.
        model = cat.Physical(3, 5)
        self.assertLess(model.entropy(811115, 1000000), 1)
        model = cat.Physical(5, 3)
        self.assertGreater(model.entropy(809515, 1000000), 1)
        self.assertLess(model.entropy(809525, 1000000), 1)

    def test_bad_inputs(self):
        for args in ((0, 3), (3, 0), (1.5, 3)):
            with self.assertRaises(ValueError):
                cat.Physical(*args)
        model = cat.Physical(1, 1)
        for args in ((-1, 3), (4, 3), (1, 0), (0.5, 1)):
            with self.assertRaises(ValueError):
                model.joint(*args)


if __name__ == "__main__":
    unittest.main()
