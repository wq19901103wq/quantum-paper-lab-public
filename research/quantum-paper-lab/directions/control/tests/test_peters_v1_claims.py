"""Recompute the v1 Fig. 4 comparisons from the two archived simulation sets."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_v1 as p


class PetersV1Claims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        series = []
        for name in ("reference", "local"):
            with np.load(p.ROOT / f"{name}.npz") as data:
                series.append(p.points(data))
        # Table I uses all fits, whereas Fig. 4 applies additional display cuts.
        cls.tables = np.stack([p.score(s)[0] for s in series])
        cls.fig = np.stack([p.displayed(s)[..., 0] for s in series])

    def common_gaps(self, model, metric, axis):
        """Network minus differentiator at settings visible in both data sets."""
        gap = self.fig[:, :, model, metric] - self.fig[:, :, 2, metric]
        common = np.isfinite(gap).all(axis=0) & [a == axis for a, _ in p.GRID]
        return np.array([x for _, x in p.GRID])[common], gap[:, common]

    def test_common_points(self):
        for axis, metric, count, averages in (
            ("detuning", 1, 11, [-492.68, -466.08]),
            ("photon_number", 1, 19, [-371.78, -373.74]),
            ("detuning", 2, 18, [-107.18, -104.18]),
            ("photon_number", 2, 20, [-85.05, -86.20]),
        ):
            _, gaps = self.common_gaps(0, metric, axis)
            self.assertEqual(gaps.shape, (2, count))
            self.assertTrue((gaps < 0).all())
            np.testing.assert_allclose(gaps.mean(axis=1), averages, atol=0.005, rtol=0)

    def test_experimentally_trained_policy(self):
        for axis, count, exceptions in (("detuning", 11, [65]), ("photon_number", 20, [])):
            x, gaps = self.common_gaps(1, 1, axis)
            self.assertEqual(len(x), count)
            self.assertTrue((gaps[0] < 0).all())
            self.assertEqual(x[gaps[1] >= 0].tolist(), exceptions)

    def test_retention_and_rank(self):
        for axis, size, averages in (("detuning", 22, [4.800, 4.548]),
                                     ("photon_number", 21, [-1.311, -0.907])):
            # Use raw probabilities at every setting, independent of fit success.
            x, raw = self.common_gaps(0, 0, axis)
            self.assertEqual(len(x), size)
            gaps = 100 * raw
            np.testing.assert_allclose(gaps.mean(axis=1), averages, atol=0.0005)
            if axis == "photon_number":
                np.testing.assert_array_equal((gaps < 0).sum(axis=1), [17, 16])
                np.testing.assert_array_equal(x[gaps.argmin(axis=1)], [73, 73])
                np.testing.assert_allclose(gaps.min(axis=1), [-4.175, -3.750])
        self.assertTrue(np.all(np.diff(self.tables[..., 3], axis=-1) < 0))
