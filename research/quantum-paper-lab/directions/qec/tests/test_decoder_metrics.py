"""多逻辑位按 shot 计块错误，置信区间保留零错误时的不确定性。"""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from decoder_metrics import logical_error_counts, wilson


class DecoderMetricsTests(unittest.TestCase):
    def test_multiple_bad_bits_count_as_one_shot(self):
        self.assertEqual(logical_error_counts([[0, 0], [0, 1], [1, 0]],
                                             [[1, 1], [0, 1], [0, 0]]),
                         dict(shots=3, errors=2, uncorrected=2))

    def test_wilson_endpoints_and_known_middle(self):
        low, high = wilson(0, 100)
        self.assertAlmostEqual(low, 0.)
        self.assertAlmostEqual(high, .03699349820698568)
        full = wilson(100, 100)
        np.testing.assert_allclose(full, [1-high, 1.])
        np.testing.assert_allclose(wilson(50, 100), [.4038315303659956, .5961684696340044])


if __name__ == '__main__':
    unittest.main()
