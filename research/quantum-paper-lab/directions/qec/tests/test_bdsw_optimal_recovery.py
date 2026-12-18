import unittest
from fractions import Fraction as Q

from scripts import bdsw_five as five
from scripts import bdsw_optimal_recovery as opt


class RecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = opt.analyze()

    def test_against_gate_sequence_and_table3(self):
        table = {r["measurement"]: r["final"][:2] for r in five.references()}
        counts = {s: {p: [0] * 6 for p in "IXZY"} for s in table}
        for n in range(1024):
            out = five.string(five.circuit(n))
            w = sum(bool(n & (3 << i)) for i in range(0, 10, 2))
            counts[out[3::2]]["IXZY"[int(out[:2], 2)]][w] += 1
        rows = self.result["syndromes"]
        self.assertEqual([r["measurement"] for r in rows], sorted(table))
        for r in rows:
            s = r["measurement"]
            self.assertEqual(r["recovery_bits"], table[s])
            self.assertEqual(r["table1"], "IXZY"[int(table[s], 2)])
            self.assertEqual(r["eq73"], "IZXY"[int(table[s], 2)])
            for p in "IXZY":
                self.assertEqual(r[p], counts[s][p])

    def test_all_class_gaps(self):
        for r in self.result["syndromes"]:
            idle = r["measurement"] == "0001"
            self.assertEqual(r["ml"], r["table1"])
            self.assertEqual(r["ml_at_one"], "I" if idle else "IXZY")
            for p in "IXZY":
                if p != r["ml"]:
                    gap = [x - y for x, y in zip(r[r["ml"]], r[p])]
                    self.assertEqual(
                        opt.shifted(gap),
                        [0, 0, 0, 10, 5, 1] if idle else [0, 0, 0, 2, 1, 0],
                    )

    def test_exact_fidelities(self):
        counts = self.result["weight_counts"]
        self.assertEqual(counts["table1"], [1, 15, 0, 60, 135, 45])
        self.assertEqual(counts["eq73"], [1, 5, 20, 60, 115, 55])
        self.assertEqual(counts["ml"], counts["table1"])
        for f in (Q(1, 2), Q(3, 4), Q(9, 10), Q(1)):
            q = (1 - f) / 3

            def mass(c):
                return sum(n * f ** (5 - w) * q**w for w, n in enumerate(c))

            for key, nums in self.result["F_numerators_ascending"].items():
                self.assertEqual(
                    mass(counts[key]),
                    sum(n * f**k for k, n in enumerate(nums))
                    / self.result["denominator"],
                )
            rows = self.result["syndromes"]
            self.assertEqual(
                mass(counts["ml"]), sum(max(mass(r[p]) for p in "IXZY") for r in rows)
            )
            self.assertEqual(
                mass(counts["table1"]) - mass(counts["eq73"]),
                10 * q * (f - q) ** 3 * (f + q),
            )
