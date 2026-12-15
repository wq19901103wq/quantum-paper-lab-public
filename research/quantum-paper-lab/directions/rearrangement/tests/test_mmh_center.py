import importlib.util
import itertools
import random
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    'mmh_center', Path(__file__).resolve().parents[1]/'scripts/mmh_center.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class CenterTests(unittest.TestCase):
    def test_geometry(self):
        s, t = m.geometry(20, (2, 17, 2, 17), 'center')
        self.assertEqual((s, t[0], t[-1]), (2, (5, 5), (33, 33)))
        s, t = m.geometry(40, (4, 36, 4, 36), 'center')
        self.assertEqual((s, t[0], t[-1]), (2, (8, 8), (70, 70)))
        s, t = m.geometry(20, (2, 17, 2, 17), 'full_width')
        self.assertEqual((s, t[0], t[-1]), (14, (0, 0), (266, 266)))
        self.assertEqual(t[15][0]-t[0][0], 19)

    def test_sparse_edges_against_dense(self):
        atoms = [(0, 0), (1, 2), (3, 1)]
        for s in (1, 2, 7):
            targets = [(0, 0), (s+1, 2*s-1), (-1, s)]
            for q in range(45):
                expected = [[i for i, (a, b) in enumerate(atoms)
                             if (a*s-x)**2+(b*s-y)**2 <= q] for x, y in targets]
                self.assertEqual(m.adjacency(atoms, targets, s, q), expected)

    def test_exhaustive_injections(self):
        rng = random.Random(20261215)
        pool = list(itertools.product(range(3), repeat=2))
        for _ in range(60):
            atoms = rng.sample(pool, 4)
            scale = rng.choice((1, 2, 3, 7))
            targets = [(rng.randrange(2*scale+1), rng.randrange(2*scale+1))
                       for _ in range(3)]
            q, chosen = m.bottleneck(atoms, targets, scale)
            brute = min(max((atoms[v][0]*scale-x)**2+
                            (atoms[v][1]*scale-y)**2
                            for v, (x, y) in zip(p, targets))
                        for p in itertools.permutations(range(4), 3))
            self.assertEqual(q, brute)
            self.assertEqual(len(set(chosen)), 3)
        self.assertEqual(m.bottleneck([], [], 1), (0, []))
        with self.assertRaises(ValueError):
            m.bottleneck([], [(0, 0)], 1)

    def test_exact_frames(self):
        self.assertEqual([m.frames(q, 1) for q in (0, 1, 2, 4, 17)],
                         [0, 8, 12, 16, 33])
        self.assertEqual(m.frames(2, 2), 6)
        for s in (1, 2, 14, 31, 44):
            for q in range(200):
                t = m.frames(q, s)
                self.assertGreaterEqual(t*t*s*s, 64*q)
                if t:
                    self.assertLess((t-1)**2*s*s, 64*q)


if __name__ == '__main__':
    unittest.main()
