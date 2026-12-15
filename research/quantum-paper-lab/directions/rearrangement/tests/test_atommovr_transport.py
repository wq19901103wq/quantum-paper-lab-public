"""Small exhaustive oracle for the injective bottleneck."""
import importlib.util
import itertools
from pathlib import Path
import random
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import atommovr_transport as transport


def oracle(sources, targets):
    if not targets:
        return 0
    if len(sources) < len(targets):
        return None
    return min(max(abs(a[0]-b[0])+abs(a[1]-b[1])
                   for a, b in zip(targets, assignment))
               for assignment in itertools.permutations(sources, len(targets)))


class TransportTests(unittest.TestCase):
    def test_hall_obstruction(self):
        result = transport.transport([(0, 0), (0, 4)], [(0, 0), (0, 1)])
        self.assertEqual(result, dict(nearest=1, bottleneck=3, feasible=True))

    def test_augment_reassigns(self):
        self.assertEqual(transport.transport([(0, 0), (0, 2)],
                                            [(0, 1), (0, 0)])["bottleneck"], 1)

    def test_infeasible(self):
        self.assertEqual(transport.transport([], [(0, 0)]),
                         dict(nearest=None, bottleneck=None, feasible=False))
        self.assertEqual(transport.transport([(0, 0)], [(0, 0), (1, 0)]),
                         dict(nearest=1, bottleneck=None, feasible=False))
        self.assertEqual(transport.transport([], [])["bottleneck"], 0)

    def test_exhaustive_assignment_oracle(self):
        rng = random.Random(219)
        grid = list(itertools.product(range(4), repeat=2))
        for _ in range(100):
            sources = rng.sample(grid, rng.randrange(1, 6))
            targets = rng.sample(grid, rng.randrange(1, 5))
            result = transport.transport(sources, targets)
            self.assertEqual(result["bottleneck"], oracle(sources, targets))
            if result["feasible"]:
                self.assertLessEqual(result["nearest"], result["bottleneck"])

    def test_target_geometry(self):
        for side in (2, 4, 6, 8, 10, 12):
            sets = [set(transport.targets(side, k)) for k in range(2)]
            self.assertEqual(len(sets[0]), side*side//2)
            self.assertFalse(sets[0] & sets[1])
            self.assertTrue(all(c >= 10 for r, c in sets[0]))
            self.assertTrue(all(c < 10 for r, c in sets[1]))

    def test_threshold_counterexample(self):
        records = [dict(n_targets=4, shot=0, success=True, bottleneck=2),
                   dict(n_targets=4, shot=1, success=False, bottleneck=2)]
        result = transport.threshold_check(records, "bottleneck")
        self.assertFalse(result["threshold_possible"])
        self.assertEqual(result["equal_distance_counterexample"]["distance"], 2)
        records[1]["bottleneck"] = 3
        self.assertTrue(transport.threshold_check(records, "bottleneck")["threshold_possible"])


if __name__ == "__main__":
    unittest.main()
