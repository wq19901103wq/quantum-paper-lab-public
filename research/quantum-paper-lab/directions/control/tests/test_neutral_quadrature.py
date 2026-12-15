"""Small independent checks of quadrature weights and bright-state dynamics."""
import itertools
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import neutral_quadrature as q
import neutral_motion_grid as grid


class QuadratureTests(unittest.TestCase):
    def test_multinomial_matches_ordered_product(self):
        for k in (2, 4, 6):
            for m in range(1, 6):
                rows = list(q.multisets(k, m))
                self.assertEqual(sum(w for _, w in rows), k**m)
                self.assertEqual(len(rows), math.comb(k+m-1, m))
        # Independent full product, with a nonconstant symmetric integrand.
        k, m = 4, 3
        full = sum((sum(t)+1)**2 for t in itertools.product(range(k), repeat=m))
        reduced = sum(w*(sum(i*r for i, r in c)+1)**2
                      for c, w in q.multisets(k, m))
        self.assertEqual(full, reduced)

    def test_binomial_mixture(self):
        means = {m: m*m/100 for m in range(6)}
        for n in range(2, 6):
            direct = sum(means[s.bit_count()] for s in range(2**n))/2**n
            self.assertAlmostEqual(q.mix(means, n), direct, places=15)

    def test_repeated_phase_bright_reduction(self):
        for a in (1., .5):
            got, balance = q.integrate(a, ((1, 5),), q.stages(4, .1))
            ref, _ = grid.bright_run(a, .05, 5, math.pi/2)
            self.assertLess(abs(got-ref), 1e-6)
            self.assertLess(abs(balance), 1e-6)

    def test_distinct_groups_against_full_atoms(self):
        # The old full-atom RK4 is independent of this grouped implementation.
        phases = [0., 0., math.pi/2, math.pi/2, math.pi/2]
        for a in (1., .5):
            got, balance = q.integrate(a, ((0, 2), (1, 3)), q.stages(4, .1))
            row = grid.branch_system(a, .05, phases, 32)[31]
            self.assertLess(abs(got-row[6]), 1e-6)
            self.assertLess(abs(balance), 1e-6)

    def test_validation_and_reference(self):
        for dt in (0., -1., float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                q.stages(4, dt)
        refs, tol = grid.load_references()
        self.assertEqual(set(refs["moving"]), {2, 3, 4, 5})
        self.assertEqual(tol, 0.00022184300341296929)
        self.assertEqual(set(grid.cited_motion_mean()), {"printed", "half"})

    def test_conditional_averages(self):
        with patch.object(q, "integrate",
                          side_effect=lambda a, c, p: (sum(i*r for i, r in c), 0.)):
            result = q.quadrature(1., 4, None)
        for m in range(1, 6):
            self.assertEqual(result["active_mean"][m], 1.5*m)
        self.assertEqual(result["integrations"], 125)


if __name__ == "__main__":
    unittest.main()
