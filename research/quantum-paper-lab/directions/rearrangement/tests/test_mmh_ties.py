import itertools
import json
import tempfile
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from mmh_ties import tie_optimum, write_results
from mmh_lattice import bottleneck, frames


def exhaustive(atoms, targets):
    values = []
    for chosen in itertools.permutations(range(len(atoms)), len(targets)):
        edges = [(atoms[j][0]-targets[i][0])**2 +
                 (atoms[j][1]-targets[i][1])**2 for i, j in enumerate(chosen)]
        values.append((sum(edges), max(edges, default=0)))
    return values


class TiesTest(unittest.TestCase):
    def test_exhaustive_rectangular(self):
        rng = random.Random(20261215)
        grid = list(itertools.product(range(4), repeat=2))
        multiple = excess = 0
        for _ in range(150):
            n = rng.randrange(1, 6)
            m = rng.randrange(n+1)
            atoms, targets = rng.sample(grid, n), rng.sample(grid, m)
            values = exhaustive(atoms, targets)
            cost, q = min(values)
            opts = [b for a, b in values if a == cost]
            multiple += len(opts) > 1
            excess += n > m
            result = tie_optimum(atoms, targets, cost,
                                 bottleneck(atoms, targets)[0], max(opts))
            self.assertEqual((result['cost_lattice'], result['q']), (cost, q))
            self.assertTrue(result['previous_infeasible'] or
                            result['previous_cost_lattice'] > cost)
        self.assertGreater(multiple, 0)
        self.assertGreater(excess, 0)

    def test_assignment_export(self):
        result = dict(summary=[dict(samples=2)], records=[
            tie_optimum([(0, 0), (0, 1)], [(0, 0), (1, 0)], 2, 1, 2),
            tie_optimum([(1, 0)], [(1, 0)], 0, 0, 0)])
        with tempfile.TemporaryDirectory() as tmp:
            write_results(result, Path(tmp))
            self.assertEqual(result, json.loads((Path(tmp)/'metrics.json').read_text()))

    def test_tie_with_excess_source(self):
        # Same sum of squares, different longest edges; spare source is retained.
        atoms = [(0,0), (0,1), (0,2)]
        targets = [(0,0), (1,0)]
        values = exhaustive(atoms, targets)
        cost, q = min(values)
        self.assertEqual((cost, q), (2, 1))
        self.assertGreater(sum(c == cost for c, _ in values), 1)
        self.assertEqual({b for a, b in values if a == cost}, {1, 2})
        self.assertEqual(tie_optimum(atoms, targets, cost, 1, 2)['q'], 1)

    def test_cost_first_counterexample(self):
        atoms, targets = [(0,0), (1,0)], [(1,10), (10,0)]
        cost, q = min(exhaustive(atoms, targets))
        self.assertEqual((cost, q), (182,101))
        self.assertEqual(bottleneck(atoms, targets)[0], 100)
        self.assertEqual(tie_optimum(atoms, targets, cost, 100, 101)['q'], 101)

    def test_edges_and_invalid_archive(self):
        self.assertEqual(tie_optimum([], [], 0, 0, 0)['q'], 0)
        self.assertEqual(frames(0), 0)
        self.assertEqual(frames(1), 8)
        with self.assertRaises(ValueError):
            tie_optimum([(0,0)], [(1,0)], 0, 0, 1)
        with self.assertRaises(ValueError):
            tie_optimum([(0,0)], [(1,0)], 2, 0, 1)
        with self.assertRaises(ValueError):
            tie_optimum([], [(0,0)], 0, 0, 1)


if __name__ == '__main__':
    unittest.main()
