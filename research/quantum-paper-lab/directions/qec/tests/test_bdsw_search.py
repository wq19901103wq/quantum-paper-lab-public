"""Check the finite-block search independently of its archived optimum."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_five as five
import bdsw_search as search


class SearchTests(unittest.TestCase):
    def test_figure18_and_pauli_conventions(self):
        physical = search.replay(5, five.GATES, physical_z=True)
        literal = search.replay(5, five.GATES)
        offsets = set()
        recovery = search.state_check(five.GATES)
        for ref, row, other, state in zip(five.references(), physical["rows"],
                                          literal["rows"], recovery["rows"], strict=True):
            for k in ("initial", "final", "measurement"):
                self.assertEqual(ref[k], row[k])
            self.assertEqual(state["syndrome"], ref["measurement"])
            self.assertEqual(state["required_xor"], ref["final"][:2])
            offsets.add(int(row["final"], 2) ^ int(other["final"], 2))
        self.assertEqual(len(offsets), 1)
        self.assertNotIn(0, offsets)
        self.assertTrue(literal["eq74"] and literal["eq75"])
        self.assertEqual((recovery["table1"], recovery["eq73"]), (16, 6))

    def test_recovery_does_not_require_distinct_measurements(self):
        # With one extra untouched measured pair, Z6 and I are indistinguishable
        # but neither affects the first pair.
        result = search.replay(6, five.GATES)
        self.assertTrue(result["eq74"])
        self.assertFalse(result["eq75"])
        cols = search.differences(6)
        self.assertFalse(search.correctable(cols))
        for gate in five.GATES:
            search.apply(cols, gate, flip=0)
        self.assertTrue(search.correctable(cols))

    def test_exhaustion(self):
        for n, count in [(3, 315), (4, 11475)]:
            result = search.exact(n)
            self.assertEqual(result["covered"], count)
            self.assertIsNone(result["winner"])

    def test_both_lexicographic_objectives(self):
        for first in (True, False):
            result = search.exact(5, first)
            self.assertEqual(result["total_spaces"], 782595)
            winner = result["winner"]
            gates = winner["gates"]
            self.assertEqual(len(gates), 9)
            self.assertEqual(sum(g[0] == "BXOR" for g in gates), 6)
            self.assertTrue(winner["eq74"] and winner["eq75"])
            self.assertFalse(search.replay(5, gates[1:])["eq74"])
            check = search.state_check(gates)
            self.assertEqual(check["table1"], 16)
            self.assertEqual(len({r["syndrome"] for r in check["rows"]}), 16)
            self.assertTrue(check["conditions"]["eq89_passed"])
            self.assertTrue(check["conditions"]["eq90_passed"])

    def test_sampling_budget_first_hit_and_selection(self):
        run = search.monte_carlo(5, trials=16)
        self.assertEqual(run, search.monte_carlo(5, trials=16))
        hits = run["hit_counts"]
        self.assertEqual(len(hits), 5)
        self.assertEqual(run["misses"], 11)
        self.assertEqual(run["steps"], 11*256 + sum(h["operations"] for h in hits))
        for k, other in [("operations", "bxor"), ("bxor", "operations")]:
            best = min(hits, key=lambda h: (h[k], h[other], h["trial"]))
            self.assertEqual(run["selected"][k], best["trial"])
        for winner in run["winners"]:
            gates = winner["gates"]
            for i in range(len(gates)):
                self.assertFalse(search.replay(5, gates[:i])["eq74"])
            self.assertTrue(search.replay(5, gates)["eq74"])
            self.assertEqual(search.state_check(gates)["table1"], 16)


if __name__ == "__main__":
    unittest.main()
