from pathlib import Path
import json
import math
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import klz_networks as k


class KLZNetworks(unittest.TestCase):
    def test_count_locations(self):
        active = set()
        for layer in k.schedule():
            used = [j for _, *wires in layer for j in wires]
            self.assertEqual(len(used), len(set(used)))
            active.update(j for op, j, *_ in layer if op == "prep")
            self.assertEqual(active, set(used) & set(range(5)))
            active.difference_update(j for op, j, *_ in layer if op == "check")
        self.assertEqual(k.single_faults(), dict(weight_0=55, rejected=50, weight_1=90))

    def test_count_pairs(self):
        for w in (1, 2, 7, 121, 181):
            self.assertEqual(k.recovery(w), 5*w**2)
            self.assertEqual(k.propagated(w, 21, 2), math.comb(6*w+21, 2)-6*w**2)
        rows, totals, literal = k.counts(json.loads((k.BASE/"macros.json").read_text()))
        self.assertEqual(len(rows), 21)
        self.assertTrue(all(row["matches"] for row in rows))
        self.assertEqual(totals["mpittt"], 1166441)
        self.assertEqual(literal["memory_prep_comment"]-838831, 889)
        self.assertEqual(literal["memory_recovery_literal"]-163805, -32580)

    def test_recurrence(self):
        levels, costs = k.recurrence(dict(memory=743215))
        for row in levels:
            self.assertLess(abs(row["delta"]), 1e-18)
            if row["ratio"] != 1:
                self.assertEqual(row["bound"] < row["initial"], row["ratio"] < 1)
        self.assertTrue(all(row["delta"] == 0 and row["budget"] > row["continuous"] for row in costs))
        self.assertEqual(sum(row["previous_equal"] for row in costs), 25)
        self.assertEqual(k.old.min_levels(8, .5, .5), 3)

    def test_syndrome_and_propagation(self):
        checks = k.syndromes()
        self.assertEqual(checks["distinct"], 64)
        self.assertEqual(checks["transformed_matches"], 64)
        self.assertFalse(checks["identical_row_space"])
        self.assertTrue(checks["after_permutation"])
        self.assertEqual(checks["figure_to_text"], [4, 6, 7, 3, 5, 2, 1])
        table = {(r["gate"], r["error"]):r for r in k.conjugations()}
        self.assertEqual(len(table), 32)
        self.assertLess(max(row["residual"] for row in table.values()), k.LIMIT)
        self.assertEqual(table["CNOT", "I|S"]["image"], "S|S")
        self.assertEqual(table["Si", "N"]["image"], "NS")

    def test_controlled_phase(self):
        a = k.examples()
        self.assertEqual(a["matching_columns"], 8)
        self.assertAlmostEqual(a["toffoli"], 1)
        self.assertLess(max(a["injection"]), k.LIMIT)
        for label in ("ccns", "inverted_first_control", "conditional_phase_diagnostic",
                      "hadamard", "desired_state", "pi8_branch_correction", "corrected_si"):
            self.assertLess(a[label], k.LIMIT)
