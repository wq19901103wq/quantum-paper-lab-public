"""用小预算验证公共优化目标，避免把库初始化调用排除在预算之外。"""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from optimization import BudgetExhausted, Objective, run


class OptimizationTests(unittest.TestCase):
    def test_known_minima_and_budget_exhaustion(self):
        rosen = Objective('rosenbrock', budget=2, dimension=3)
        self.assertEqual(rosen(np.ones(3)), 0.)
        rosen(np.zeros(3))
        with self.assertRaises(BudgetExhausted):
            rosen(np.ones(3))
        self.assertEqual(len(rosen.trace), 2)
        self.assertEqual(rosen.trace[-1]['best'], 0.)
        self.assertEqual(Objective('rastrigin', dimension=3)(np.zeros(3)), 0.)

    def test_small_adapters_respect_budget_and_repeat(self):
        for method in ('random', 'simplex'):
            a = Objective('rosenbrock', budget=16, dimension=3)
            b = Objective('rosenbrock', budget=16, dimension=3)
            run(method, a, 501)
            run(method, b, 501)
            self.assertEqual(a.trace, b.trace)
            self.assertEqual(len(a.trace), 16)
            self.assertEqual([t['call'] for t in a.trace], list(range(1, 17)))
            self.assertTrue(np.all(np.diff([t['best'] for t in a.trace]) <= 0))


if __name__ == '__main__':
    unittest.main()
