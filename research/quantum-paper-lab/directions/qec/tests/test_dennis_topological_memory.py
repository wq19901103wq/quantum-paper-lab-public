from collections import Counter, defaultdict
from itertools import combinations
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dennis_topological_memory as dm


def reference_classes():
    """Group chains by endpoints and winding relative to a shortest chain."""
    edges = []
    for dr, dc in ((0, 1), (1, 0)):
        for r in range(3):
            for c in range(3):
                end_r, end_c = (r + dr) % 3, (c + dc) % 3
                boundary = (1 << (3 * r + c)) ^ (1 << (3 * end_r + end_c))
                winding = int(c + dc == 3) | (int(r + dr == 3) << 1)
                edges.append((boundary, winding))

    references = {}
    classes = defaultdict(lambda: defaultdict(Counter))
    for weight in range(len(edges) + 1):
        for chain in combinations(edges, weight):
            boundary = winding = 0
            for endpoints, seam in chain:
                boundary ^= endpoints
                winding ^= seam
            reference = references.setdefault(boundary, winding)
            classes[boundary][winding ^ reference][weight] += 1
    return classes


class DennisTopologicalMemory(unittest.TestCase):
    def test_toric_code_checks_commute(self):
        _, stars, plaqs = dm.toric_code_data(3)
        for s in stars:
            for p in plaqs:
                self.assertEqual(bin(s & p).count("1") % 2, 0)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dm.run(Path(tmp) / "metrics.json")
        self.assertFalse(res["paper_reproduced"])
        p_hash = res["hashing_bound_perfect_syndrome"]
        self.assertAlmostEqual(p_hash**p_hash * (1 - p_hash)**(1 - p_hash),
                               2**-0.5, delta=1e-12)
        self.assertEqual(round(p_hash, 2), 0.11)

        checks = res["local_checks"]
        self.assertEqual(checks["error_patterns"], 2**18)
        self.assertEqual(checks["syndromes"], 2**8)
        self.assertLessEqual(checks["max_probability_mass_error"], 1e-12)
        first = res["L3_exact_thresholds"][0]
        self.assertEqual(first["p"], 0.02)
        self.assertGreaterEqual(first["min_weight_success"], 0.98**18 + 18 * 0.02 * 0.98**17)

        reference = reference_classes()
        for row in res["L3_exact_thresholds"]:
            p = row["p"]
            prob = [p**w * (1 - p)**(18 - w) for w in range(19)]
            optimal, minimum_weight = [], []
            for classes in reference.values():
                masses = {
                    winding: math.fsum(count * prob[w] for w, count in counts.items())
                    for winding, counts in classes.items()
                }
                shortest = min(classes[0])
                optimal.append(max(masses.values()))
                minimum_weight.append(max(masses[k] for k, counts in classes.items()
                                          if shortest in counts))
            self.assertAlmostEqual(row["optimal_success"], math.fsum(optimal), delta=1e-12)
            self.assertAlmostEqual(row["min_weight_success"], math.fsum(minimum_weight), delta=1e-12)


if __name__ == "__main__":
    unittest.main()
