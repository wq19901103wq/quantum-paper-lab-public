"""Fixed-6-BXOR random-search checks, independent of the archived optimum."""
import csv
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_random as r


def relabel(gates, perm):
    out = []
    for g in gates:
        out.append((g[0], perm[g[1] - 1], *(perm[t - 1] for t in g[2:])))
    return tuple(out)


class ReadoutAndSearchTests(unittest.TestCase):
    def test_exact_reference_is_correctable(self):
        record = r.replay(r.EXACT_REFERENCE)
        self.assertTrue(record["eq74"])
        self.assertTrue(record["eq75"])
        self.assertEqual((record["operations"], record["bxor"], record["split"]),
                         (9, 6, 11))
        self.assertTrue(r.is_correctable(r.EXACT_REFERENCE))
        self.assertFalse(r.is_correctable(()))

    def test_suffix_gates_realize_readout_combo(self):
        # Ry4, XRx3, XRx2 = combo (2, 2, 0, 1) on measured pairs 2..5.
        self.assertEqual(r.suffix_gates((2, 2, 0, 1)),
                         [("XRx", 2), ("XRx", 3), ("Ry", 4)])
        self.assertEqual(r.suffix_gates((1, 1, 1, 1)), [])
        self.assertEqual(r.suffix_gates((0, 2, 1, 1)), [("Ry", 2), ("XRx", 3)])

    def test_best_readout_finds_winner_completion(self):
        topo = r.EXACT_REFERENCE[:6]
        cols = r.topology_cols(topo)
        score, combo = r.best_readout(cols)
        self.assertEqual(score, 0)
        circuit = r.complete_and_prune(topo, combo)
        self.assertTrue(r.replay(circuit)["eq74"])
        self.assertEqual(len(circuit), 9)

    def test_random_topologies_rarely_complete(self):
        rng = random.Random(7)
        feasible = 0
        for _ in range(200):
            topo = r.random_topology(rng)
            score, _combo = r.best_readout(r.topology_cols(topo))
            if score == 0:
                feasible += 1
        self.assertLess(feasible, 40)  # completed by an end readout, not most

    def test_canonicalization_invariance(self):
        circuit = list(r.EXACT_REFERENCE)
        perm = (3, 5, 1, 4, 2)  # new index = perm[old-1]
        self.assertEqual(r.canon_circuit(circuit),
                         r.canon_circuit(relabel(circuit, perm)))
        topo = r.EXACT_REFERENCE[:6]
        self.assertEqual(r.canon_topology(topo),
                         r.canon_topology(relabel(topo, perm)))

    def test_deterministic_with_seed(self):
        a = r.evaluate(seed=20261215, greedy_trials=600, probe_trials=50)
        b = r.evaluate(seed=20261215, greedy_trials=600, probe_trials=50)
        self.assertEqual(a, b)

    def test_search_properties(self):
        result = r.evaluate(seed=20261215, greedy_trials=2500, probe_trials=100)
        greedy = result["greedy"]
        self.assertGreaterEqual(greedy["hit_count"], 1)
        self.assertIsNotNone(greedy["best"])
        best = greedy["best"]
        self.assertEqual(best["bxor"], 6)
        self.assertGreaterEqual(best["operations"], r.EXACT_MIN_OPS)
        self.assertLessEqual(best["operations"], 11)  # archived paper claim
        self.assertTrue(best["eq75"])
        for hit in greedy["hits"]:
            self.assertEqual(hit["bxor"], 6)
            self.assertGreaterEqual(hit["operations"], r.EXACT_MIN_OPS)
        self.assertFalse(greedy["matched_paper_claim"])
        self.assertTrue(greedy["split_matches_counts"])
        import bdsw_search
        checked = bdsw_search.state_check(best["gates"])
        self.assertEqual(checked["table1"], 16)
        labels = bdsw_search.replay(5, best["gates"])["rows"]
        self.assertEqual(labels, r.replay(best["gates"])["rows"])
        # Best found by this random search is not a relabeling of the exact one.
        self.assertFalse(greedy["best_vs_exact"]["same_canonical_under_s5"])
        # Uniform random probe at short lengths finds nothing here.
        self.assertTrue(all(item["hits"] == 0 for item in result["probe"]))

    def test_probe_structure(self):
        rng = random.Random(3)
        hits, examples = r.random_fixed_length(rng, 9, 40)
        self.assertIsInstance(hits, int)
        self.assertLessEqual(len(examples), 3)

    def test_run_writes_metrics_and_comparison_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            result = r.run(out, seed=20261215, greedy_trials=2500,
                           probe_trials=50)
            self.assertTrue(out.exists())
            csv_path = out.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            with csv_path.open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 32)  # 16 best + 16 exact reference
            self.assertEqual(set(rows[0]),
                             {"i", "implementation", "initial", "final",
                              "measurement", "required_xor", "syndrome_unique"})
            self.assertEqual(set(r2["implementation"] for r2 in rows),
                             {"random_best", "exact_reference"})
            self.assertEqual(len(result["replay"]["random_best"]), 16)
            self.assertTrue(all(r2["syndrome_unique"] == "True"
                                for r2 in rows
                                if r2["measurement"] != ""))


if __name__ == "__main__":
    unittest.main()
