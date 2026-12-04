"""校准与评分接口的手算样例，避免广播和测试集调阈值掩盖错误。"""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from detection_protocol import choose_threshold, classification_errors, fixtures


class DetectionProtocolTests(unittest.TestCase):
    def test_threshold_boundaries_and_ties(self):
        values = np.array([[1., 2., 3.]])
        self.assertEqual(choose_threshold(values, [[0, 0, 1]]), 2.5)
        self.assertEqual(choose_threshold(values, [[0, 0, 0]]), 3.)
        self.assertLess(choose_threshold(values, [[1, 1, 1]]), 1.)
        # Equal scores cannot separate labels; smallest threshold wins the tie.
        self.assertLess(choose_threshold([[2., 2.]], [[0, 1]]), 2.)

    def test_hand_counted_errors(self):
        counts = classification_errors([[1, 0, 1], [0, 1, 0]], [[0, 1, 1], [0, 0, 1]])
        self.assertEqual(counts, dict(false_positive=2, false_negative=2,
                                     empty_sites=3, occupied_sites=3, error_rate=4/6))

    def test_sorted_threshold_matches_exhaustive_search(self):
        rng = np.random.default_rng(53)
        for _ in range(40):
            values = rng.integers(-5, 8, size=(7, 9)).astype(float)
            labels = rng.integers(0, 2, size=values.shape)
            unique = np.unique(values)
            candidates = np.r_[np.nextafter(unique[0], -np.inf),
                               (unique[:-1] + unique[1:]) / 2, unique[-1]]
            expected = candidates[np.argmin([np.sum((values > t) != labels) for t in candidates])]
            self.assertEqual(choose_threshold(values, labels), expected)

    def test_fixture_repeatability_and_split(self):
        a, b = fixtures(110, 2), fixtures(110, 2)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)
        self.assertEqual(a[0].shape, (2, 40, 40))
        self.assertEqual(a[1].shape, (2, 16))
        self.assertFalse(np.array_equal(a[0], fixtures(220, 2)[0]))


if __name__ == '__main__':
    unittest.main()
