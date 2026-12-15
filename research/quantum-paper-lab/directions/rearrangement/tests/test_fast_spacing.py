import importlib.util
import itertools
import math
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "fast_spacing.py"
SPEC = importlib.util.spec_from_file_location("fast_spacing", PATH)
f = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(f)


class SpacingTests(unittest.TestCase):
    def test_layers_against_all_occupancies(self):
        distances = [0.2, 0.2, 1.3, 2.1]
        for p in (0., 0.3, 0.8, 1.):
            for k in range(1, 5):
                expected = 0.
                for bits in itertools.product((0, 1), repeat=4):
                    mass = p**sum(bits) * (1-p)**(4-sum(bits))
                    nearest = min([d for d, bit in zip(distances, bits) if bit]
                                  + [distances[k-1]])
                    expected += mass * nearest
                self.assertAlmostEqual(f.layer_expectation(distances, p, k),
                                       expected, places=13)

    def test_patch_really_contains_nearest_32(self):
        for x, y in ((0., 0.), (63., 63.), (62.9, 60.2),
                     (0.49, 0.49), (30.6, 62.7)):
            local = sorted(f.local_distances(x, y))[:32]
            full = sorted(math.hypot(a-x, b-y)
                          for a in range(-63, 64)
                          for b in range(-63, 64))[:32]
            self.assertEqual(local, full)

    def test_potential_for_every_small_injective_assignment(self):
        sources = [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)]
        targets = [(-0.7, 0), (0.7, 0)]
        h = lambda x: max(0., 1.2-max(abs(v) for v in x))
        for occupancy in itertools.product((0, 1), repeat=len(sources)):
            atoms = [s for s, b in zip(sources, occupancy) if b]
            if len(atoms) < len(targets):
                continue
            lower = sum(map(h, targets))-sum(map(h, atoms))
            for chosen in itertools.permutations(atoms, len(targets)):
                cost = sum(math.dist(s, t) for s, t in zip(chosen, targets))
                self.assertGreaterEqual(cost+1e-12, lower)

    def test_same_spacing_and_symmetry(self):
        self.assertEqual(sum(w for _, _, w in f.POINTS), f.M)
        self.assertAlmostEqual(f.potential(1., 51),
                               .2*176851/10201, places=12)
        self.assertAlmostEqual(50*1.26, 63.)

    def test_lipschitz_and_certificates(self):
        rows = []
        for s in (1., 1.01, 1.26):
            nn = f.nearest_bound(s)
            pot, _ = f.potential_bound(s)
            rows.append(dict(spacing=s, lower_bound=max(nn, pot)))
        for a, b in zip(rows, rows[1:]):
            self.assertLessEqual(abs(a["lower_bound"]-b["lower_bound"]),
                                 f.LIPSCHITZ*(b["spacing"]-a["spacing"])+1e-12)
        intervals = f.excluded_intervals(rows, .51125)
        self.assertTrue(intervals)
        self.assertEqual(intervals[0][0], 1.)

    def test_tail_budget(self):
        self.assertLess(f.DIAMETER*(1-f.P)**f.K, 1e-19)
        self.assertLess(f.FAILURE_LOG, math.log(1e-300))


if __name__ == "__main__":
    unittest.main()
