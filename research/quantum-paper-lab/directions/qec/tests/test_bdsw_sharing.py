"""Exact, deterministic checks for BDSW sharing."""
import importlib.util
import itertools
from fractions import Fraction as Q
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "sharing", Path(__file__).resolve().parents[1]/"scripts/bdsw_sharing.py")
s = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(s)


class SharingTests(unittest.TestCase):
    def test_density_and_partial_trace(self):
        for label, partner, vacant in (("B", 1, 2), ("C", 2, 1)):
            rho = s.branch(label)
            self.assertEqual(sum(rho[i][i] for i in range(8)), 1)
            self.assertEqual(rho, [list(x) for x in zip(*rho)])
            self.assertEqual(s.trace_out(rho, [0, partner], 3), s.singlet())
            self.assertEqual(s.trace_out(rho, [0, vacant], 3), s.eye(4))
            self.assertEqual(s.trace_out(rho, [0], 3), s.eye(2))
        rho = s.mix(s.branch("B"), s.branch("C"), Q(1, 2))
        for axes in ([0, 1], [0, 2]):
            self.assertEqual(s.trace_out(rho, axes, 3), s.werner(Q(5, 8)))
        swap = [((i >> 2) << 2) | ((i & 1) << 1) | ((i >> 1) & 1)
                for i in range(8)]
        self.assertEqual(rho, [[rho[swap[i]][swap[j]] for j in range(8)]
                               for i in range(8)])

    def test_joint_distribution_independent_reference(self):
        for n in (2, 4):
            fixed, iid = (s.bell_distribution(n, flag) for flag in (True, False))
            self.assertEqual(sum(fixed.values()), 1)
            self.assertEqual(sum(iid.values()), 1)
            self.assertTrue(all(p >= 0 for p in fixed.values()))
            for outcomes in itertools.product(range(4), repeat=n):
                expected = Q(1)
                for outcome in outcomes:
                    expected *= Q(5, 8) if outcome == 0 else Q(1, 8)
                self.assertEqual(iid["".join(map(str, outcomes))], expected)
            for position in range(n):
                self.assertEqual(sum(p for event, p in fixed.items()
                                     if event[position] == "0"), Q(5, 8))
            self.assertEqual(fixed["0"*n], Q(1, 4)**(n//2))
            self.assertNotEqual(fixed, iid)
            self.assertEqual(s.multicopy(n)["alice_max_error"], 0)
            for labels in s.label_sequences(n, True):
                self.assertEqual(labels.count("B"), n//2)
        self.assertEqual(s.multicopy(2)["total_variation"], Q(9, 32))
        with self.assertRaises(ValueError):
            s.label_sequences(3, True)

    def test_lost_labels_and_mixing(self):
        result = s.metrics()
        for row in result["comparison"]:
            self.assertEqual(row["delta"], 0)
        for row in result["local_mixing"]:
            self.assertEqual(row["AB_error"], 0)
            self.assertEqual(row["AC_error"], 0)
            self.assertTrue(0 <= row["mix_weight"] <= 1)
        self.assertEqual(s.trace_out(s.symmetric_separable(), [0, 1], 3), s.werner(Q(0)))
        self.assertGreater(result["D2_reused"]["margin"], 0)
        self.assertFalse(result["D2_reused"]["recomputed"])
        self.assertEqual(result["D2_reused"]["rounds"], 4)


if __name__ == "__main__":
    unittest.main()
