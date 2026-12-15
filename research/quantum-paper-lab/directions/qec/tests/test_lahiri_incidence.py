"""Independent small-graph oracle and fixed-basis gross-code regression."""
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lahiri_incidence as incidence


class IncidenceTests(unittest.TestCase):
    def test_small_graph_exhaustive_oracle(self):
        # Includes disconnected checks, duplicate supports, and asymmetric CSS colors.
        fixtures = [
            (4, [3, 6, 12, 9], [5, 10]),
            (5, [3, 6, 12, 24, 17], [7, 14, 28, 25, 19]),
            (4, [3, 3, 12], [5, 10]),
            (4, [15], [15]),
        ]
        for n, xs, zs in fixtures:
            with self.subTest(n=n, xs=xs):
                oracle = {p for p in itertools.permutations(range(n))
                          if p[0] == 0 and
                          incidence.row_sets_preserved(p, xs, zs)}
                actual, search = incidence.stabilizer(n, xs, zs)
                self.assertTrue(search["complete"])
                self.assertEqual(set(actual), oracle)
                self.assertEqual(len(actual), len(set(actual)))

    def test_budget_exhaustion_is_not_complete(self):
        found, search = incidence.stabilizer(5, [31], [31], budget=1)
        self.assertEqual(found, [])
        self.assertFalse(search["complete"])
        self.assertEqual(search["nodes"], 1)
        self.assertGreater(search["cutoffs"], 0)
        with self.assertRaises(ValueError):
            incidence.stabilizer(5, [31], [31], budget=0)

    def test_css_type_and_row_space_are_distinct(self):
        # Swap q0/q1 preserves span{01,10}, but not listed rows{01,11}.
        self.assertFalse(incidence.row_sets_preserved((1, 0), [1, 3], []))
        # This swap exchanges X/Z rows and must also be rejected.
        self.assertFalse(incidence.row_sets_preserved((1, 0), [1], [2]))

    def test_gross_full_and_output_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "metrics.json"
            incidence.main(["--output", str(output)])
            payload = output.read_bytes()
            result = json.loads(payload)
            self.assertNotIn(directory.encode(), payload)
            self.assertNotIn(b"elapsed", payload)
            csv = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv)
            self.assertTrue(csv.endswith(b"\n"))
            self.assertTrue(result["search"]["complete"])
            self.assertEqual(result["search"]["nodes"], 1)
            self.assertEqual(result["stabilizer_found"], 1)
            self.assertEqual(result["group_order"], 144)
            self.assertEqual(result["source"], "010010000011")
            self.assertEqual(result["source_orbit_size"], 36)
            self.assertEqual(result["target_orbit_size"], 9)
            self.assertEqual(result["minimum_hamming"], 3)
            self.assertEqual(result["exact_matches"], 0)
            self.assertFalse(result["target_reachable"])
            self.assertEqual({r["count"] for r in result["readouts"]}, {4})
            self.assertEqual(sum(r["count"] for r in result["readouts"]), 144)
            self.assertTrue(set(result["target_readouts"]).isdisjoint(
                r["bitstring"] for r in result["readouts"]))


if __name__ == "__main__":
    unittest.main()
