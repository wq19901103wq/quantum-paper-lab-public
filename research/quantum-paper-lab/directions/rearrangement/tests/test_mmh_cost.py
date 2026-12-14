import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from mmh_cost import allowed_edges, certify, solve


class CostTests(unittest.TestCase):
    def test_exhaustive_independent(self):
        rng = random.Random(20261215)
        for n in range(1, 6):
            for m in range(1, n+1):
                for _ in range(20):
                    adj = [[(j, rng.randrange(9)) for j in range(n)
                            if rng.random() < .65] for i in range(m)]
                    costs = list(map(dict, adj))
                    values = [sum(costs[i][j] for i, j in enumerate(p))
                              for p in itertools.permutations(range(n), m)
                              if all(j in costs[i] for i, j in enumerate(p))]
                    if values:
                        total, chosen, u, v = solve(adj, n)
                        self.assertEqual(total, min(values))
                        self.assertEqual(certify(adj, n, chosen, u, v), total)
                    else:
                        with self.assertRaises(ValueError):
                            solve(adj, n)

    def test_edges_against_all_pairs(self):
        atoms = [(i, j) for i in range(4) for j in range(5) if (i+j) % 3]
        targets = [(0, 0), (1, 2), (3, 4)]
        for q in range(12):
            expected = [[(j, (x-a)**2+(y-b)**2)
                         for j, (a, b) in enumerate(atoms)
                         if (x-a)**2+(y-b)**2 <= q] for x, y in targets]
            self.assertEqual(list(map(sorted, allowed_edges(atoms, targets, q))), expected)

    def test_zero_edges_and_certificate_rejection(self):
        adj = [[(0, 0), (1, 2)], [(0, 0), (1, 1), (2, 3)]]
        cost, chosen, u, v = solve(adj, 4)
        self.assertEqual(cost, 1)
        bad = v[:]
        bad[3] = -1
        with self.assertRaises(ValueError):
            certify(adj, 4, chosen, u, bad)
        bad = u[:]
        bad[0] += 1
        with self.assertRaises(ValueError):
            certify(adj, 4, chosen, bad, v)
        with self.assertRaises(ValueError):
            certify(adj, 4, [0, 0], u, v)
        self.assertEqual(solve([], 3)[0], 0)


if __name__ == '__main__':
    unittest.main()
