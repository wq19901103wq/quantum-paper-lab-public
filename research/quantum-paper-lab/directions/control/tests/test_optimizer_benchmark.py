"""只保留三处易错语义：配对噪声、观测选择/真值评分、非整批预算。"""
from pathlib import Path
import sys
import unittest

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from optimization import BudgetExhausted
from optimizer_benchmark import AtomNumberObjective, score_trace
from run_optimizer_benchmark import METHODS, run_method


class OptimizerBenchmarkTests(unittest.TestCase):
    def test_paired_landscape_and_scaled_noise(self):
        """不同噪声档共享真值及标准噪声；最后一次以后不能继续消耗噪声。"""
        low = AtomNumberObjective(seed=3, dimension=4, budget=3, noise=0.02)
        high = AtomNumberObjective(seed=3, dimension=4, budget=3, noise=0.15)
        for x in (np.zeros(4), np.ones(4), -np.ones(4)):
            self.assertEqual(low.value(x), high.value(x))
            a, b = low(x), high(x)
            self.assertAlmostEqual((-a-low.value(x))/(low.noise*low.scale),
                                   (-b-high.value(x))/(high.noise*high.scale))
            self.assertLessEqual(low.value(x), low.upper_bound())
        with self.assertRaises(BudgetExhausted):
            low(np.zeros(4))

    def test_noisy_incumbent_can_have_worse_true_score(self):
        """真值更高不能偷换最佳观测点；噪声造成的虚高必须在评分中显现。"""
        objective = AtomNumberObjective(1, dimension=1, scale=1)
        objective.trace = [dict(x=[0], value=-1., noiseless_atoms=0.9),
                           dict(x=[1], value=-2., noiseless_atoms=0.3),
                           dict(x=[2], value=-1.5, noiseless_atoms=1.2)]
        result = score_trace(objective)
        self.assertEqual(result['recommendation'], [1])
        self.assertEqual(result['observed_curve'], [1., 2., 2.])
        self.assertEqual(result['recommendation_curve'], [0.9, 0.3, 0.3])

    def test_all_adapters_use_nonmultiple_budget(self):
        """17 次预算覆盖 CMA/PSO 未满一批与 GP 归一化的大尺度观测。"""
        with threadpool_limits(limits=1):
            for method in METHODS:
                with self.subTest(method=method):
                    objective = AtomNumberObjective(5, dimension=4, budget=17)
                    score = run_method(method, objective, seed=5)
                    self.assertEqual(len(objective.trace), 17)
                    self.assertTrue(np.isfinite(score['recommendation_score']))


if __name__ == '__main__':
    unittest.main()
