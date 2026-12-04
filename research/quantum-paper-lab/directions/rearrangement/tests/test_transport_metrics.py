"""三个数学用例：同时刻几何、损耗公式及边界；不增加清单校验。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from transport_metrics import linear_transport_metrics, minimum_clearance_squared


class TransportTests(unittest.TestCase):
    def test_crossings_at_same_and_different_times(self):
        """相交换位在中点相撞；几何相交但时刻不同的轨迹最小距离平方为 1/5。"""
        metrics, atoms = linear_transport_metrics([[-1, 0], [1, 0]], [[1, 0], [-1, 0]])
        self.assertEqual(metrics['zero_clearance_atoms'], 2)
        np.testing.assert_array_equal(atoms['predicted_survival'], [0, 0])
        np.testing.assert_allclose(minimum_clearance_squared(
            [[-1, 0], [0, -3]], [[1, 0], [0, 1]]), [.2, .2])

    def test_parallel_motion_formula_and_units(self):
        """相距 1 μm、各移动 2 μm：T=4，Ptotal=2 exp(-.0076)*(1-exp(-5))。"""
        source, target = np.array([[0., 0.], [0., 1.]]), np.array([[2., 0.], [2., 1.]])
        metrics, _ = linear_transport_metrics(source, target)
        self.assertEqual(metrics['geometric_steps'], 4)
        self.assertEqual(metrics['mean_minimum_clearance_um'], 1.)
        expected = 2 * np.exp(-.0076) * (1 - np.exp(-5))
        self.assertAlmostEqual(metrics['expected_survivors'], expected)
        # 长度、晶格与每步位移一起换单位，不应改变无量纲预测。
        scaled, _ = linear_transport_metrics(source * 10, target * 10, 40., 5.)
        self.assertAlmostEqual(scaled['expected_survivors'], expected)

    def test_empty_and_single_stationary_atom(self):
        """单原子无碰撞对象；零位移不凭空增加一步，空输入没有百分比分母。"""
        single, _ = linear_transport_metrics([[0, 0]], [[0, 0]])
        self.assertEqual((single['geometric_steps'], single['expected_survivors']), (0, 1.))
        self.assertIsNone(single['mean_minimum_clearance_um'])
        empty, _ = linear_transport_metrics(np.empty((0, 2)), np.empty((0, 2)))
        self.assertEqual(empty['expected_survivors'], 0.)
        self.assertIsNone(empty['predicted_survival_percent'])


if __name__ == '__main__':
    unittest.main()
